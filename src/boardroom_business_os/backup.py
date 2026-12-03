"""Consistent local backups for the SQLite database and source-document vault."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, BadZipFile

from .database import database_path

MAX_BACKUP_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024


def default_vault_path(db_path: str | Path | None = None) -> Path:
    configured = os.getenv("BBOS_DOCUMENT_VAULT")
    if configured:
        return Path(configured).expanduser()
    return (Path(db_path) if db_path is not None else database_path()).parent / "document-vault"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_archive_name(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if path.is_absolute() or not path.parts or any(part in ("..", "") for part in path.parts):
        raise ValueError(f"Unsafe path inside backup archive: {name}")
    return path


def create_backup(
    backup_path: str | Path,
    *,
    db_path: str | Path | None = None,
    vault_path: str | Path | None = None,
) -> dict:
    """Create a consistent SQLite snapshot and include all regular source files from the vault."""
    source_db = Path(db_path) if db_path is not None else database_path()
    source_vault = Path(vault_path) if vault_path is not None else default_vault_path(source_db)
    target = Path(backup_path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    if not source_db.is_file():
        raise FileNotFoundError(f"Database file does not exist: {source_db}")

    with tempfile.TemporaryDirectory(prefix="bbos-backup-") as temporary:
        staging = Path(temporary)
        snapshot_db = staging / "database.sqlite3"
        with sqlite3.connect(str(source_db), timeout=30) as source:
            with sqlite3.connect(str(snapshot_db), timeout=30) as destination:
                source.backup(destination)
                check = destination.execute("PRAGMA integrity_check").fetchone()[0]
                if check != "ok":
                    raise RuntimeError(f"SQLite integrity check failed: {check}")
                user_version = destination.execute("PRAGMA user_version").fetchone()[0]

        vault_staging = staging / "document-vault"
        vault_staging.mkdir()
        if source_vault.exists():
            for item in source_vault.rglob("*"):
                if item.is_symlink():
                    raise ValueError(f"Symlinks are not allowed in the document vault: {item}")
                if item.is_file():
                    relative = item.relative_to(source_vault)
                    destination = vault_staging / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(item, destination)

        archived_files = [snapshot_db]
        archived_files.extend(sorted(p for p in vault_staging.rglob("*") if p.is_file()))
        manifest_files = []
        total_bytes = 0
        for file_path in archived_files:
            relative_name = file_path.relative_to(staging).as_posix()
            size = file_path.stat().st_size
            total_bytes += size
            manifest_files.append({
                "path": relative_name,
                "size": size,
                "sha256": _sha256(file_path),
            })
        manifest = {
            "format": "bbos-backup-v1",
            "application": "BoardRoom Business OS",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "database_user_version": user_version,
            "database_file": "database.sqlite3",
            "document_vault_directory": "document-vault",
            "total_uncompressed_bytes": total_bytes,
            "files": manifest_files,
            "restore_policy": "Restore into a new directory. Never overwrite the active database/vault without a separately verified cutover.",
        }
        (staging / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        temporary_target = target.with_suffix(target.suffix + ".tmp")
        temporary_target.unlink(missing_ok=True)
        try:
            with ZipFile(temporary_target, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
                archive.write(staging / "manifest.json", "manifest.json")
                for file_path in archived_files:
                    archive.write(file_path, file_path.relative_to(staging).as_posix())
            temporary_target.replace(target)
        except Exception:
            temporary_target.unlink(missing_ok=True)
            raise

    return {
        "backup_path": str(target),
        "file_count": len(manifest_files),
        "total_uncompressed_bytes": total_bytes,
        "manifest": manifest,
    }


def restore_backup(
    backup_path: str | Path,
    target_directory: str | Path,
) -> dict:
    """Verify archive paths, hashes and SQLite integrity, then restore to a new directory."""
    source = Path(backup_path).expanduser()
    target = Path(target_directory).expanduser()
    if not source.is_file():
        raise FileNotFoundError(f"Backup does not exist: {source}")
    if target.exists() and any(target.iterdir()):
        raise FileExistsError("Restore target must be a new or empty directory.")
    target.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="bbos-restore-", dir=target.parent) as temporary:
        staging = Path(temporary)
        try:
            with ZipFile(source, "r") as archive:
                infos = archive.infolist()
                total_size = sum(info.file_size for info in infos)
                if total_size > MAX_BACKUP_UNCOMPRESSED_BYTES:
                    raise ValueError("Backup exceeds the configured uncompressed restore limit.")
                names = set()
                for info in infos:
                    safe_name = _safe_archive_name(info.filename)
                    if info.filename in names:
                        raise ValueError(f"Duplicate archive entry: {info.filename}")
                    names.add(info.filename)
                    mode = (info.external_attr >> 16) & 0xFFFF
                    if stat.S_ISLNK(mode):
                        raise ValueError(f"Symlink entry is not allowed: {info.filename}")
                    destination = staging.joinpath(*safe_name.parts)
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(info, "r") as incoming, destination.open("wb") as outgoing:
                        shutil.copyfileobj(incoming, outgoing)

        except (BadZipFile, OSError) as exc:
            raise ValueError(f"Could not read backup archive: {exc}") from exc

        manifest_path = staging / "manifest.json"
        if not manifest_path.is_file():
            raise ValueError("Backup manifest is missing.")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("format") != "bbos-backup-v1":
            raise ValueError("Unsupported backup format.")
        expected = {item["path"]: item for item in manifest.get("files", [])}
        actual = {
            p.relative_to(staging).as_posix()
            for p in staging.rglob("*")
            if p.is_file() and p.name != "manifest.json"
        }
        if actual != set(expected):
            raise ValueError("Backup contents do not match the manifest file list.")

        for name, item in expected.items():
            safe_name = _safe_archive_name(name)
            file_path = staging.joinpath(*safe_name.parts)
            # Validate the digest before the size so any content tampering is
            # consistently reported as an integrity failure.
            if _sha256(file_path) != item["sha256"]:
                raise ValueError(f"SHA-256 mismatch for {name}.")
            if file_path.stat().st_size != int(item["size"]):
                raise ValueError(f"Size mismatch for {name}.")

        db_name = _safe_archive_name(str(manifest.get("database_file", "database.sqlite3")))
        restored_db = staging.joinpath(*db_name.parts)
        if not restored_db.is_file():
            raise ValueError("Database snapshot is missing.")
        with sqlite3.connect(str(restored_db)) as connection:
            check = connection.execute("PRAGMA integrity_check").fetchone()[0]
            if check != "ok":
                raise ValueError(f"Restored database integrity check failed: {check}")
            foreign_key_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
            if foreign_key_errors:
                raise ValueError("Restored database contains foreign-key violations.")

        if target.exists():
            target.rmdir()
        staging_contents = list(staging.iterdir())
        # Move the already-verified contents to the requested fresh target.
        target.mkdir(parents=True, exist_ok=False)
        for child in staging_contents:
            shutil.move(str(child), str(target / child.name))

    return {
        "restore_directory": str(target),
        "database_path": str(target / manifest["database_file"]),
        "document_vault_path": str(target / manifest.get("document_vault_directory", "document-vault")),
        "verified_files": len(manifest["files"]),
        "database_integrity": "ok",
        "message": "Backup restored to a separate directory; active application data was not overwritten.",
    }

import sqlite3
from pathlib import Path
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from boardroom_business_os.backup import create_backup, restore_backup
from boardroom_business_os.database import connect, initialize


def test_backup_restores_database_and_document_vault_to_new_directory(tmp_path):
    db_path = tmp_path / "source" / "boardroom.sqlite3"
    vault = tmp_path / "source" / "document-vault"
    initialize(db_path)
    vault.mkdir(parents=True)
    (vault / "supplier-invoice.xml").write_text("<Invoice>source document</Invoice>", encoding="utf-8")
    (vault / "subfolder").mkdir()
    (vault / "subfolder" / "contract.pdf").write_bytes(b"%PDF-1.4 synthetic")
    with connect(db_path) as connection:
        connection.execute(
            "INSERT INTO parties(id, kind, name, tax_id) VALUES (?, 'client', 'Cliente backup', '20123456789')",
            (str(uuid4()),),
        )

    archive = tmp_path / "backup" / "bbos-test.zip"
    created = create_backup(archive, db_path=db_path, vault_path=vault)
    assert created["file_count"] == 3
    assert archive.is_file()

    target = tmp_path / "restore" / "recovered"
    restored = restore_backup(archive, target)
    assert restored["database_integrity"] == "ok"
    assert (target / "database.sqlite3").is_file()
    assert (target / "document-vault" / "supplier-invoice.xml").read_text(encoding="utf-8") == "<Invoice>source document</Invoice>"
    assert (target / "document-vault" / "subfolder" / "contract.pdf").read_bytes() == b"%PDF-1.4 synthetic"
    with sqlite3.connect(target / "database.sqlite3") as connection:
        row = connection.execute("SELECT name FROM parties WHERE tax_id = '20123456789'").fetchone()
    assert row[0] == "Cliente backup"


def test_restore_rejects_tampered_archive_file_hash(tmp_path):
    db_path = tmp_path / "db.sqlite3"
    vault = tmp_path / "vault"
    initialize(db_path)
    vault.mkdir()
    (vault / "invoice.xml").write_text("<Invoice/>", encoding="utf-8")
    archive = tmp_path / "backup.zip"
    create_backup(archive, db_path=db_path, vault_path=vault)

    tampered = tmp_path / "tampered.zip"
    with ZipFile(archive, "r") as source, ZipFile(tampered, "w", ZIP_DEFLATED) as target:
        for item in source.infolist():
            content = source.read(item.filename)
            if item.filename == "document-vault/invoice.xml":
                content = b"<Invoice>TAMPERED</Invoice>"
            target.writestr(item.filename, content)

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        restore_backup(tampered, tmp_path / "restore-tampered")


def test_restore_rejects_archive_path_traversal(tmp_path):
    archive = tmp_path / "unsafe.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as target:
        target.writestr("../escaped.txt", "unsafe")
    with pytest.raises(ValueError, match="Unsafe path"):
        restore_backup(archive, tmp_path / "restore-unsafe")
    assert not (tmp_path / "escaped.txt").exists()

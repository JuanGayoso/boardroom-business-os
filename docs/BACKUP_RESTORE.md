# Backup and restore

## Backup contents

BBOS creates a ZIP backup that includes:
- a consistent SQLite snapshot made through SQLite's online backup API,
- the complete local document vault (original XML/PDF files),
- a JSON manifest with application/format version, timestamp, SQLite user_version, file paths, byte sizes and SHA-256 hashes.

The backup command is:

```bash
bbos backup ./backups/bbos-2026-12-02.zip
```

The default database path is read from `BBOS_DB_PATH`; the vault defaults to a `document-vault` folder beside that database or can be set with `BBOS_DOCUMENT_VAULT`.

## Restore into a separate directory

```bash
bbos restore ./backups/bbos-2026-12-02.zip --target-dir ./restore/bbos-2026-12-02
```

The restore process checks:
1. ZIP structure and safe relative paths (rejects path traversal and symlink entries).
2. Manifest file list, byte sizes and SHA-256 hashes.
3. SQLite integrity and foreign-key integrity.

It restores to a new/empty directory and never overwrites the active application database or vault. To start the application against the restored copy:

Windows PowerShell:
```powershell
$env:BBOS_DB_PATH = ".\restore\bbos-2026-12-02\database.sqlite3"
$env:BBOS_DOCUMENT_VAULT = ".\restore\bbos-2026-12-02\document-vault"
bbos serve
```

macOS/Linux:
```bash
export BBOS_DB_PATH="./restore/bbos-2026-12-02/database.sqlite3"
export BBOS_DOCUMENT_VAULT="./restore/bbos-2026-12-02/document-vault"
bbos serve
```

## Important operating rules

- A JSON export is not a full backup. It may not contain source-document bytes, runtime configuration or a consistent snapshot.
- Back up database and document vault together.
- Keep at least one encrypted backup copy off the workstation.
- Test a restore periodically and record the date, backup identifier and result.
- Do not use backup archives as a way to email real invoices or contracts; protect them as confidential company data.
- The current backup manifest is integrity evidence, not encryption or digital signature. Use encrypted storage/transport for backups containing real company data.

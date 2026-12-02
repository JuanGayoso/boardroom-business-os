# Installation

## Requirements

- Python 3.12 or newer.
- Git.
- Windows 11, macOS or Linux.
- A terminal (PowerShell on Windows; Terminal on macOS/Linux).

## Install from GitHub

```bash
git clone https://github.com/JuanGayoso/boardroom-business-os.git
cd boardroom-business-os
python -m venv .venv
```

Activate the environment:

Windows PowerShell:
```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install the application and developer/test dependencies:

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Initialize the local SQLite database and start the API:

```bash
bbos init-db
bbos serve
```

Open http://127.0.0.1:8000/docs for interactive API documentation. The default database is `data/boardroom.sqlite3`.

## Configure the database path

Set `BBOS_DB_PATH` before starting the application.

Windows PowerShell:
```powershell
$env:BBOS_DB_PATH = ".\data\iconica.sqlite3"
bbos init-db
bbos serve
```

macOS/Linux:
```bash
export BBOS_DB_PATH="./data/iconica.sqlite3"
bbos init-db
bbos serve
```

## Run tests

```bash
pytest -q
```

## Security defaults and current limitations

- The CLI refuses to bind to a non-loopback host.
- The current backend has no authenticated multi-user access control. Keep it on a trusted workstation and do not expose it to a LAN or the public internet.
- The current reviewer-name fields are workflow metadata, not verified digital signatures.
- Do not commit production databases, uploaded invoices, PDFs, credentials or environment files.
- Use OS-level permissions and full-disk encryption where appropriate.
- Back up the database and document vault together. The full backup/restore workflow is still on the roadmap.

## Upgrade procedure

1. Make and verify a backup using the procedure appropriate to the installed version.
2. Read release notes and migration notes.
3. Stop the application.
4. Install the release in a separate code directory.
5. Test schema changes against a copy of the database first.
6. Verify row counts, references and document checksums.
7. Start the new version and retain the prior backup until acceptance.

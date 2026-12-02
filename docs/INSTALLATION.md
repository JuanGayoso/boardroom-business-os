# Installation (planned MVP)

## Supported target

Initial target: Windows 11 and macOS workstation. Linux support is desirable. The application should run locally and bind to loopback by default.

## Prerequisites

- Python 3.12 or newer.
- Git.
- A terminal (PowerShell on Windows; Terminal on macOS/Linux).

## Developer setup

The following setup becomes executable when the application package and dependency manifest are added:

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

Install dependencies and initialize the database only after `pyproject.toml`, migration scripts and CLI entry points have landed. Do not run guessed commands; follow the final command reference in the README.

## Security defaults

- Bind local server to 127.0.0.1, not 0.0.0.0.
- Do not commit production databases, uploaded invoices, PDFs, credentials or .env files.
- Use a separate OS user account and disk encryption where appropriate.
- Back up the database and document vault together.
- Never expose the local API directly to the public internet.

## Upgrade procedure

1. Make and verify a backup.
2. Read release notes and migration notes.
3. Stop the application.
4. Install the release in a separate code directory.
5. Run database migrations against a copy first.
6. Verify row counts, references and document checksums.
7. Start the new version and retain the prior backup until acceptance.

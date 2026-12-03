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
git checkout feat/local-mvp-foundation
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

Open http://127.0.0.1:8000/ for the Spanish local management cockpit, and http://127.0.0.1:8000/docs for technical API documentation. The default database is `data/boardroom.sqlite3`.

## Configure local storage

Set `BBOS_DB_PATH` before starting the application. The document vault defaults to a `document-vault` directory beside the database. Set `BBOS_DOCUMENT_VAULT` to override it.

Windows PowerShell:
```powershell
$env:BBOS_DB_PATH = ".\data\iconica.sqlite3"
$env:BBOS_DOCUMENT_VAULT = ".\data\iconica-documents"
bbos init-db
bbos serve
```

macOS/Linux:
```bash
export BBOS_DB_PATH="./data/iconica.sqlite3"
export BBOS_DOCUMENT_VAULT="./data/iconica-documents"
bbos init-db
bbos serve
```

## Recommended AI runtime: Claude Project (no model API key)

For the intended Claude Desktop workflow, install the MCP extra:

```bash
pip install -e ".[claude]"
```

Start the local data/API service with `bbos serve`. Then configure the MCP server in Claude Desktop and create/open the **BoardRoom Business OS** Project. Follow the full [Claude Desktop guide](CLAUDE_DESKTOP.md) and copy `claude-project/PROJECT_INSTRUCTIONS.md` into the Project instructions.

Claude Desktop uses the user's signed-in Claude session. BBOS does not read Claude cookies, session tokens or credentials, and it does not call the Anthropic or OpenAI model APIs in this mode. The MCP process only exposes the local BBOS API as tools.

The browser cockpit is the ERP/data console; use Claude Project for executive analysis and specialist consultations. The browser's former in-process AI controls have been removed from the recommended path.

## Optional legacy runtime: configure an LLM API provider

The legacy in-process workflow endpoints can run with an OpenAI-compatible Chat Completions provider. This is optional and is not used by the Claude Project + MCP workflow.

Windows PowerShell:
```powershell
$env:BBOS_LLM_API_KEY = "YOUR_API_KEY"
$env:BBOS_LLM_MODEL = "YOUR_ENABLED_MODEL_ID"
# Optional for a compatible alternative endpoint:
# $env:BBOS_LLM_BASE_URL = "https://your-provider.example/v1"
bbos serve
```

macOS/Linux:
```bash
export BBOS_LLM_API_KEY="YOUR_API_KEY"
export BBOS_LLM_MODEL="YOUR_ENABLED_MODEL_ID"
# Optional:
# export BBOS_LLM_BASE_URL="https://your-provider.example/v1"
bbos serve
```

Never commit provider keys or put them in prompts, logs or screenshots. The workflow sends curated business summaries and approved company memory to the provider. Review the provider's privacy/data-retention terms before sending real company information.

After starting the API, inspect `GET /agents` and launch `POST /agent-workflows/weekly-company-review` from the local OpenAPI explorer. Without provider settings, the route returns HTTP 503 with the missing setting.

## Re-import reviewed tax baseline

After the accountant returns the reviewed CSV or JSON, keep the canonical baseline JSON available and run:

```bash
bbos import-accountant-review ./peru-tax-baseline-2026-reviewed.csv \
  --baseline ./config/peru-tax-baseline-2026-review.json \
  --imported-by "Juan Gayoso"
```

The import stores feedback only; it does not activate tax values.

## Run tests

```bash
pytest -q
```

## Security defaults and limitations

- The CLI refuses to bind to a non-loopback host.
- The API does not yet include authenticated multi-user access control. Keep it on a trusted workstation; do not expose it to a LAN or public internet.
- Reviewer/approver names are workflow metadata, not verified identities or digital signatures.
- Do not commit production databases, uploaded XML/PDF, credentials or environment files.
- Protect the database and document vault with OS permissions and full-disk encryption where appropriate.
- Back up the database and document vault together. Full automated backup/restore is not yet included.

## Upgrade procedure

1. Stop the application and make a verified database plus document-vault backup.
2. Read release and migration notes.
3. Install the release in a separate code directory.
4. Test schema changes against a copy of the database first.
5. Verify row counts, relationships and document checksums.
6. Start the new version and retain the prior backup until acceptance.

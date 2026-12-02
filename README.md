# BoardRoom Business OS

**An open, local-first operating system for service businesses, powered by governed AI agents.**

BoardRoom Business OS (BBOS) connects company strategy, commercial management, project delivery, finance, accounting support and operational intelligence. Its reference profile is a Peruvian professional-services company such as **Icónica Arquitectura Integral SAC**.

> **Current release:** 0.1.0 foundation. This is an early API/backend prototype, not a finished ERP or production accounting system. Implemented features and gaps are listed in [Implementation status](docs/IMPLEMENTATION_STATUS.md).

## Product direction

BBOS is broader than a boardroom that evaluates business ideas. It models an organization as coordinated responsibilities, workflows, business records and AI agents. Business records remain authoritative; agents assist and do not replace accountable human decisions.

The target system includes:
- Opportunities, proposals, weighted pipeline and sales follow-up.
- Clients, suppliers, contracts and professional-service projects.
- Project fees, milestones, deliverables, progress valuations and billing events.
- Accounts receivable/payable, partial collections/payments, cash and bank movements.
- Confirmed and forecast cash flow, keeping forecast confidence separate from booked amounts.
- PEN and USD records, explicit exchange rates and PEN accounting values.
- Peruvian tax/accounting support: IGV, domestic/export service assessment, detracciones/SPOT, fourth-category receipts and retentions, and configurable PCGE-aligned account mapping.
- SUNAT electronic-document XML ingestion; assisted PDF capture and manual-entry fallbacks.
- SQLite as local source of truth; JSON/CSV interchange and verified backups.

## Implemented in 0.1.0

- Local FastAPI application and SQLite schema.
- Parties, opportunities and weighted pipeline grouped by currency.
- Opportunity-to-contract/project conversion with an explicit lifecycle transition that removes the won opportunity from open pipeline.
- Manual document registration, duplicate-key protection and review status.
- Basic UBL invoice/credit-note/debit-note XML field extraction into a **review-required draft**.
- Effective-dated tax-rule records, inactive by default, with a human approval workflow marker.
- JSON snapshot export for supported tables.
- Automated tests and GitHub Actions CI configuration.

The current API does **not** yet implement PDF extraction, receivables/payables settlement, bank reconciliation, full PCGE posting, tax calculations, CSV/JSON import, desktop UI, multi-user authentication or AI agent execution. See the roadmap.

## Principles

1. **Human accountability:** tax classification, rule activation, journal approval, payment execution, filings and legal interpretations require authorized human review.
2. **Traceability:** preserve source documents, extraction results, revisions, approvals and audit events.
3. **Effective-dated rules:** tax rates, thresholds, categories and procedures have start/end dates and a source reference. Never silently rewrite historical transactions.
4. **No double counting:** opportunity forecasts, signed contracts, issued invoices and collected cash are separate lifecycle stages.
5. **Local-first:** the current backend runs on one workstation without a cloud account.
6. **Service-business native:** projects, milestones, professional hours, consultants and project profitability are first-class concepts in the target model.
7. **Least privilege:** future agents initially receive read-only access; financial mutations require approval.
8. **Small, testable modules:** avoid a monolith or claims of full ERP/accounting compliance.

## Quick start

Requires Python 3.12+ and Git.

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

Install and run:

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
bbos init-db
bbos serve
```

Open the interactive API documentation at http://127.0.0.1:8000/docs. The API binds to localhost by default.

To run tests:

```bash
pytest -q
```

Set `BBOS_DB_PATH` to change the SQLite file location, for example `BBOS_DB_PATH=./data/icónica.sqlite3` (PowerShell: `$env:BBOS_DB_PATH=".\data\iconica.sqlite3"`).

More details: [Installation](docs/INSTALLATION.md), [API reference](docs/API.md), [User manual](docs/USER_MANUAL.md).

## Repository map

- `docs/` — architecture, installation, user/admin manuals, data model, tax design, agent governance, backup and roadmap.
- `config/` — example configuration and effective-dated rule templates.
- `schemas/` — JSON interchange schemas.
- `src/` — application package and local API.
- `tests/` — automated tests and acceptance plan.
- `examples/` — synthetic demonstration data only.

## License

MIT. See [LICENSE](LICENSE).

## Important disclaimer

BBOS is not a SUNAT-certified system, tax filing platform, legal opinion or substitute for a Peruvian accountant. Regulatory settings must be verified against current official sources and approved by the organization's accountant before production use. No sample tax rate or threshold should be treated as current law without verification.

The current approval endpoints record a reviewer name but do not provide authenticated digital signatures or a full role/permission system. Do not rely on them as legally sufficient authorization controls or expose the API beyond localhost.

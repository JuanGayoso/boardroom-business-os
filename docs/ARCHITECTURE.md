# Architecture

## 1. Design

Start as a modular monolith with explicit boundaries. Do not introduce distributed services before the MVP demonstrates a need.

```text
Desktop / Local Web UI
        |
Application services / use cases
        |
Domain modules
  |-- Organization & access
  |-- CRM & proposals
  |-- Contracts & projects
  |-- Documents & extraction
  |-- Billing & treasury
  |-- Tax configuration
  |-- Accounting support
  |-- Management reporting
  |-- Agent governance
        |
Repositories / transaction boundary
        |
SQLite database + local document vault
        |
JSON / CSV interchange + backup archive
```

### Suggested implementation stack

Initial implementation recommendation:
- Python 3.12+
- FastAPI for a local API
- SQLAlchemy 2.x and Alembic migrations
- SQLite in WAL mode for local single-workstation use
- Pydantic for validation and JSON schemas
- Jinja/HTMX or a lightweight web frontend; keep UI choice replaceable
- pytest for automated tests

This is a proposal, not a claim that those dependencies or application modules are already implemented.

## 2. Persistence

SQLite stores structured records and metadata. Original XML/PDF files live in a managed local document directory; the database stores a relative path, SHA-256 checksum, MIME type, byte size and import metadata. Do not store only extracted text while discarding the source.

Use foreign keys, explicit transactions, UTC timestamps and stable UUID identifiers. Store monetary values as integer minor units or fixed-precision decimal strings; never use binary floating point for money. Store currency code on every monetary amount. Keep source currency amount and exchange-rate evidence alongside PEN accounting amount where relevant.

## 3. Module boundaries

Each module exposes application use cases and does not reach directly into another module's tables except through documented repository interfaces. The first iteration can share one SQLite database while preserving domain boundaries.

## 4. Document ingestion pipeline

```text
Upload / manual capture
        |
File validation + checksum
        |
Import queue (received)
        |
Parser selected by document profile
   | XML parser | PDF-assisted extraction | manual form
        |
Normalized draft + extraction evidence
        |
Validation (identity, totals, currency, references, duplicate check)
        |
Human review (approve / reject / correct)
        |
Posted business document
        |
Optional draft accounting proposal
        |
Human approval before journal posting
```

Import states: received, parsing, parsed, needs_review, approved, rejected, failed, duplicate. Retain original file and parser/version metadata. A PDF extraction is never considered approved merely because the OCR confidence is high.

## 5. Forecast lifecycle and double-count protection

An opportunity forecast, signed contract backlog, invoice receivable and cash receipt are different facts. Link them with lineage IDs and explicit conversion events. When an opportunity becomes won, remove it from open opportunity-weighted pipeline and create/activate contract backlog. When a billing milestone is invoiced, move the corresponding expected billing into receivables; when collected, move the balance into cash actuals. Reports may show each stage in separate columns but must not sum all stages as additive income.

## 6. Agent runtime boundary

Business domain services own validation and writes. Agents consume curated read models through role-scoped tools. In phase 1 all agents are read-only. Any future mutation requires:
- a typed command validated by domain services,
- user identity and authority,
- explicit approval for financial/tax/accounting impact,
- idempotency key,
- audit event and reversible correction path.

Agent outputs must identify their data cutoff, sources, assumptions, confidence and unresolved questions. Never put secrets, full bank credentials or unnecessary personal data into agent memory.

## 7. Backups and portability

A backup must include a consistent SQLite snapshot and document vault, plus a manifest containing app/schema version, creation time, file hashes and counts. Restore into a new directory first, verify integrity and only then replace the active data directory. JSON export is for interchange, not a substitute for a consistent full backup.

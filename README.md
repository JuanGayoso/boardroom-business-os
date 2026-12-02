# BoardRoom Business OS

**An open, local-first operating system for service businesses, powered by governed AI agents.**

BoardRoom Business OS (BBOS) is a modular business operating system that connects company strategy, commercial management, project delivery, finance, accounting support and operational intelligence. Its first reference implementation targets a Peruvian professional-services firm such as **Icónica Arquitectura Integral SAC**.

> **Status:** foundation / product specification. This repository is being built incrementally. Features documented as planned are not yet implemented merely because they appear in this README.

## Product direction

BBOS is broader than a boardroom that evaluates business ideas. It models an organization as a coordinated set of responsibilities, workflows, business records and AI agents. Agents operate over governed business data; they do not replace accountable human decisions.

The first MVP is a local-first CRM + lightweight ERP for professional-services firms:
- Opportunities, proposals, weighted pipeline and sales follow-up.
- Clients, suppliers, contracts and professional-service projects.
- Project fees, milestones, deliverables, progress valuations and billing events.
- Accounts receivable/payable, partial collections/payments, cash and bank movements.
- Confirmed and forecast cash flow, with forecast confidence kept separate from booked amounts.
- PEN and USD records, explicit exchange rates and PEN accounting values.
- Peruvian tax/accounting support: IGV, domestic/export service classification, detracciones/SPOT, fourth-category receipts and retentions, and a configurable PCGE-aligned chart of accounts.
- Import of SUNAT electronic-document XML where available; assisted PDF capture and manual entry as fallbacks.
- SQLite as the local source of truth; JSON/CSV for interchange and backups.

## Principles

1. **Human accountability:** tax classification, journal approval, payments, filings and legal interpretations require authorized human review.
2. **Traceability:** preserve source documents, extraction results, revisions, approvals and audit events.
3. **Effective-dated rules:** tax rates, thresholds, categories and procedures have start/end dates and a source reference. Never silently rewrite historical transactions.
4. **No double counting:** opportunity forecasts, signed contracts, issued invoices and collected cash are separate lifecycle stages.
5. **Local-first:** a user can run the MVP on one workstation without a cloud account.
6. **Service-business native:** projects, milestones, professional hours, subcontractors, consultant fees and project profitability are first-class concepts.
7. **Least privilege:** agents initially receive read-only access to business data and must request approval for mutations.
8. **Small, testable modules:** avoid building a monolith or claiming full ERP/accounting compliance in the MVP.

## Repository map

- `docs/` — architecture, installation, user/admin manuals, data model, tax design, agent governance, backup and roadmap.
- `config/` — example configuration and effective-dated rule templates.
- `schemas/` — JSON interchange schemas.
- `database/` — initial SQLite schema and migrations.
- `examples/` — synthetic demonstration data, clearly labeled.
- `tests/` — acceptance criteria and test plan.
- `src/` — application code (to be added in implementation increments).

## Quick start

The initial commit contains the product foundation and specifications. Application commands will be documented here once the runnable MVP is committed. Do not assume a working application exists until the implementation and tests are present.

## License

MIT. See [LICENSE](LICENSE).

## Important disclaimer

BBOS is business-management software, not a certified SUNAT system, tax filing platform, legal opinion or substitute for a Peruvian accountant. Regulatory settings must be verified against current official sources and approved by the organization's accountant before production use. No tax rate or threshold in sample data should be treated as current law without verification.

# Implementation status — foundation prototype

## A. Business data and CRM/ERP slice available

- FastAPI local API and SQLite schema.
- Parties and opportunities, weighted pipeline and conversion to contract/project.
- Manual document registration and duplicate protection.
- Basic UBL Invoice/CreditNote/DebitNote candidate extraction.
- Effective-dated tax-rule drafts and review markers.
- Manual tax-service classification, detraction record and receipt-for-fees breakdown.
- Receivables/payables with partial collections/payments.
- Project milestones, time entries and direct costs with approval markers.
- Preliminary cash forecast and project-cost indicator.
- JSON snapshot export and automated tests.

## B. Agent Operating System available

- Versioned agent registry for seven executive agents and the specialist catalogue.
- Configurable OpenAI-compatible model provider through environment variables.
- Weekly company review: CFO, CMO, PMO, COO, CLO and CTO analyze role-scoped snapshots in parallel; CEO synthesis follows only when all six succeed.
- Persisted agent runs and task-level outputs/errors.
- Approved company memory stored separately from pending memory and included in weekly executive context.
- Decision register and action register with review/status transitions.
- Workflow and governance specifications; deterministic mock-provider regression tests.

## C. Accountant review loop available

- 2026 Peru tax baseline in JSON and CSV with official-source references and per-item accountant review fields.
- JSON feedback importer at POST /tax-review/import.
- CLI helper bbos import-accountant-review and import-inspection endpoints.
- Original proposal and accountant comments/corrections stored separately; import does not activate rules.

## D. Important gaps

- Graphical executive cockpit, authenticated users and secure role-based permissions.
- Automatic scheduler/recurring execution; weekly review is user-triggered API.
- Specialist registry exists, but specialist consultation runtime and tool delegation are not yet complete.
- Evaluation suite beyond deterministic mock-provider tests; model cost/usage reporting and prompt-version management.
- Proposal versions, contact/activity timeline, contract changes and detailed fee schedules.
- Billing milestones to invoice conversion, AP/AR automatic creation, bank accounts and bank reconciliation.
- FX-rate source, rate types and PEN accounting conversion.
- Persistent evidence/file vault; full SUNAT XML profile validation; PDF extraction/OCR.
- Tax calculation engine and separate authenticated activation of accountant-approved rules.
- PCGE chart, configurable account mapping, journal posting, general ledger and trial balance.
- Forecast-to-cash lineage across opportunity, contract, invoice and receipt.
- JSON/CSV data import, verified full backup/restore and Odoo connectors.

## E. Not production-ready

This prototype is not a statutory accounting system, tax calculator or SUNAT filing platform. Current reviewer-name fields are metadata, not authenticated digital signatures. The local API does not yet include multi-user authentication. Do not expose it on a network or use it for unattended payment, tax or contract decisions.

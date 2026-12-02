# Implementation status — 0.1.0

## Available now

- Python package and local FastAPI service.
- SQLite schema created automatically at startup.
- Party master data and opportunity register.
- Weighted pipeline grouped by PEN/USD (or other supplied ISO currency codes).
- One-way opportunity conversion to a linked contract and project.
- Manual document register with duplicate protection and review status.
- Basic UBL Invoice/CreditNote/DebitNote extraction using a hardened XML parser; extraction remains review-required.
- Human review marker for documents.
- Effective-dated tax rule drafts and activation metadata.
- Manual service tax classification workflow (local taxable, export candidate, exempt, unaffected, pending).
- Manual detraction/SPOT record and deposit evidence fields.
- Manual gross/withholding/net capture for receipts for fees.
- Receivables and payables with partial receipts/payments and allocations.
- Project milestones, time entries and direct costs with approval status.
- Preliminary project cost indicator and cash forecast that keeps lifecycle stages separate.
- JSON snapshot export for implemented database tables.
- Automated test suite and CI workflow configuration.

## Not yet implemented

- Graphical user interface and dashboard.
- Full SUNAT XML schema/profile validation and digital-signature verification.
- Persisted file vault for uploaded XML/PDF and complete import queue.
- PDF extraction/OCR and assisted review interface.
- Full company setup and authenticated users/roles/permissions.
- Secure approval identity; current reviewer fields are free-text metadata.
- Automatic IGV, export-of-services, SPOT or fourth-category withholding determination.
- Verified official tax-rule catalogue and source register.
- Bank account ledger, bank statement import and reconciliation.
- Exchange-rate source integration and automatic PEN accounting conversion.
- Automated invoice-to-receivable/payable posting and credit/debit note reversal logic.
- PCGE chart of accounts, journal posting, general ledger and trial balance.
- Full budgeting, capacity planning, project billing/valuations and revenue recognition.
- JSON/CSV import; current JSON endpoint is export only.
- Full backup/restore including document file vault.
- AI agent runtime, tools, workflows, memory and evaluation harness.

## Production readiness

**Not production-ready for statutory accounting, tax calculation or payment execution.** This version is an internal prototype foundation. Before production use, implement authentication/authorization, protected approvals, source-document retention, tested migrations/backups, accountant-validated tax rules, financial reconciliation and broader automated tests.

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

- Product direction, executive charters, agent governance and workflow specifications are documented.
- The actual multi-agent execution runtime, model-provider adapter, shared company memory, decision/action UI, secure tool permissions and evaluation engine are not yet implemented.

## C. Important gaps

- Graphical executive cockpit, authenticated users and secure role-based permissions.
- Agent runtime and provider configuration; weekly company review orchestration; opportunity/project/process-improvement advisory workflows.
- Persistent evidence/file vault; full SUNAT XML profile validation; PDF extraction/OCR.
- Proposals, commercial activity timeline, contract changes and detailed fee schedules.
- Billing milestones to invoice conversion, AP/AR automatic creation, bank accounts and bank reconciliation.
- FX-rate source, rate types and PEN accounting conversion.
- Tax calculation engine, official source register and accountant review import.
- PCGE chart, configurable account mapping, journal posting, general ledger and trial balance.
- Forecast-to-cash lineage across opportunity, contract, invoice and receipt.
- JSON/CSV import, verified full backup/restore and Odoo connectors.

## D. Not production-ready

This prototype is not a statutory accounting system, tax calculator or SUNAT filing platform. Current reviewer-name fields are metadata, not authenticated digital signatures. The local API does not yet include multi-user authentication. Do not expose it on a network or use it for unattended payment, tax or contract decisions.

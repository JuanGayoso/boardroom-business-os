# Roadmap

## Phase 0 — repository foundation
- [x] Product scope and principles
- [x] Architecture and module boundaries
- [x] Peru tax/accounting design constraints
- [x] Agent governance and human approval gates
- [x] Installation/user/admin/backup documentation
- [x] Initial Python package, SQLite schema, local API and tests
- [x] GitHub Actions CI workflow definition

## Phase 1 — local CRM and project controls
- [x] Parties and opportunities
- [x] Weighted open pipeline grouped by currency
- [x] Opportunity-to-contract/project conversion without keeping the won amount in open pipeline
- [ ] Proposals and activity timeline
- [ ] Contract changes and fee schedules
- [ ] Milestones and deliverables
- [ ] Time entries, capacity and project cost rates
- [ ] Synthetic demo dataset and Spanish UI

## Phase 2 — documents and treasury
- [x] Manual document registration and duplicate key check
- [x] Basic UBL XML extraction into review-required draft
- [ ] Versioned SUNAT XML fixtures and profile validation
- [ ] Original XML/PDF vault, hashing and import queue persistence
- [ ] PDF-assisted capture and review UI
- [ ] Receivables/payables and partial payment allocations
- [ ] PEN/USD and exchange-rate audit trail
- [ ] Cash forecast with no-double-count lifecycle

## Phase 3 — tax and accounting support
- [x] Effective-dated tax-rule records, draft by default
- [x] Human-review marker before rule activation
- [ ] Official source register and rule verification workflow
- [ ] IGV/export-service determination workflow
- [ ] SPOT/detraction workflow
- [ ] Fourth-category receipt and withholding workflow
- [ ] PCGE chart and approved journal proposals
- [ ] Ledger and trial balance

## Phase 4 — governed agents
- [ ] Authenticated, role-scoped read-only tools
- [ ] CEO/CFO/COO/PMO/CLO/CMO/CTO agent definitions and skills
- [ ] Workflow orchestration, approvals and audit
- [ ] Evaluation suite and prompt/version governance

## Phase 5 — operations
- [ ] Secure multi-user access and permission model
- [ ] Full JSON/CSV import/export
- [ ] Verified backup/restore including document vault
- [ ] Optional Odoo integration/migration adapters
- [ ] Packaging, release process and upgrade tooling

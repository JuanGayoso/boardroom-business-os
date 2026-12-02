# Product roadmap — agent OS first, business tools second

## Sprint 0 — establish product direction and baseline audit
- [x] Clarify BBOS as multi-agent operating system, not ERP.
- [x] Define executive agents and specialist catalogue.
- [x] Define workflows, memory, decision rights and management cadence.
- [x] Audit initial CRM/ERP prototype and document gaps.

## Sprint 1 — virtual executive team foundation
- [x] Agent registry with executive roles and specialist catalogue.
- [x] Configurable LLM provider adapter.
- [x] Weekly review runner with parallel executive analysis and dependency-ordered CEO synthesis.
- [x] Persist agent runs, task outputs and errors.
- [x] On-demand specialist consultation endpoint with scoped read-only context.
- [x] Deterministic mock-provider tests, including failure paths.
- [ ] Automated scheduler, model cost telemetry and full agent evaluation suite.

## Sprint 2 — company memory, decisions and follow-through
- [x] Company memory with approval status and provenance fields.
- [x] Decision log and action register with review/status transitions.
- [x] Only approved company memory is retrieved for executive review.
- [ ] Project-scoped memory lifecycle and role-based access.
- [ ] Daily exception list and weekly review archive UI.
- [ ] Agent evaluation cases and prompt/version tracking.

## Sprint 3 — service-company CRM and project operating system
- [x] Versioned proposal records and commercial activity timeline.
- [x] Opportunity-to-contract/project conversion and pipeline de-duplication.
- [x] Contract change-order review/sign lifecycle.
- [x] Milestone acceptance and linked internal billing/receivable event.
- [x] Partial collection workflow and settlement status.
- [x] Professional time entries and direct project costs with approval.
- [ ] Capacity, disciplines, timesheets approval roles and consultant commitments.
- [ ] Project health dashboard, cost-to-complete and margin forecast.
- [ ] Full forecast lineage from contract to invoice to bank cash and reversals.

## Sprint 4 — working finance, documents and accounting support
- [x] Original XML/PDF local vault, SHA-256 and import queue.
- [x] Basic UBL extraction and embedded-text PDF extraction with assisted review.
- [x] FX-rate register, source/date/type and approval state.
- [x] PCGE-configurable chart, balanced journals, review/approval/post workflow, ledger, trial balance and reversal.
- [ ] Full SUNAT XML profile/schema/signature validation and scanned-PDF OCR.
- [x] Bank-account registry, CSV bank-statement import, match suggestions and manual reconciliation.
- [ ] Automatic invoice-to-AR/AP, credit/debit note settlement and live bank API connectivity.
- [ ] FX daily-source integration and automatic PEN valuations/differences.
- [ ] Automatic source-event accounting mappings and imported full PCGE chart.
- [ ] Full JSON/CSV business-data import and verified database+vault backup/restore.

## Sprint 5 — Peruvian legal baseline and accountant feedback loop
- [x] Sourced 2026 baseline JSON and CSV with stable parameter IDs and dates.
- [x] Per-parameter accountant decisions/comments/corrections and company-profile fields.
- [x] Re-import JSON and edited CSV into a stored review record.
- [x] Import never activates a legal rule automatically.
- [ ] Accountant feedback review UI and diff/approval dashboard.
- [ ] Separate authenticated activation workflow for each effective-dated rule.
- [ ] Revalidate annual and changing values at each tax-year release.

## Sprint 6 — management intelligence and continuous improvement
- [x] Initial Spanish local executive cockpit and weekly agent-review trigger.
- [ ] Executive KPI dictionary, trend charts, exception alerts and recurring scheduler.
- [ ] Market/account intelligence and proposal assistant with external research.
- [ ] Process improvement workflows and experiment tracking.
- [ ] Project recovery playbooks and lessons learned.
- [ ] Agent performance, usefulness and decision-outcome metrics.

## Sprint 7 — production hardening and integrations
- [ ] Authentication, role-based access and secure approvals.
- [ ] Full backup/restore, schema migrations and data portability.
- [ ] Odoo and productivity-suite integrations.
- [ ] Installer/packaging, releases, monitoring and operational support.

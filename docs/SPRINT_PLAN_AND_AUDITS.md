# Sprint plan and audit register

A sprint is complete only when its acceptance criteria, automated tests, security checks and manual audit have evidence. Green CI alone does not mean the product is complete or production-ready.

## Sprint 0 — product foundation (repository baseline)

**Objective:** create the repository and define the data-layer prototype.

Delivered: documentation, MIT license, local Python/FastAPI/SQLite application, parties, opportunities, opportunity conversion, document registration, basic UBL parsing, tax-rule drafts, basic project/treasury records, tests and CI.

**Audit findings**
- Product positioning was initially too ERP-centric. Corrected in this branch: the multi-agent operating system is the core product; ERP/CRM is its data and tools layer.
- API is a local prototype, not a secure multi-user application.
- Some finance/tax records are manually entered and not reconciled against a complete accounting model.
- UBL parser extracts a small set of fields; it is not full SUNAT schema/signature validation.
- No live agent runtime existed at the start of this audit.

**Exit state:** repository baseline available; Sprint 0 is not a completed product.

## Sprint 1 — virtual executive team foundation

**Delivered in this branch:** versioned registry for CEO/CFO/COO/CMO/PMO/CLO/CTO and specialist catalogue; environment-configured OpenAI-compatible provider; role-scoped company snapshot; parallel six-executive analysis; CEO synthesis dependency; persisted run/task outputs; failure-state handling; deterministic mock-provider tests.

**Audit result:** after the first failed run exposed a SQLite cross-thread connection error, connections were adjusted for request-scoped async access and regression tests were added for executive failure, CEO synthesis failure and approved-memory filtering. CI results are being tracked by the branch workflow. The run is user-triggered; no scheduler is implemented.

**Remaining:** prompt/version evaluation suite, usage/cost capture, autonomous recurring schedule and specialist consultation endpoint.

Audit gates: least-privilege context; CEO synthesis waits for required reports; failures visible; no financial write access; provider secrets never logged.

## Sprint 2 — company memory, decisions and follow-through

**Objective:** make advice durable and operational.

Deliverables: company profile, approved memory, project-scoped memory, source references, decision log, proposed/approved action register, owners, due dates, recurring review archive.

Audit gates: memory provenance and access scope; explicit expiry/review; decisions never inferred from free text; action changes audited.

## Sprint 3 — service-company CRM and delivery controls

**Objective:** complete the commercial-to-project lifecycle.

Deliverables: proposal versions, contact/activity timeline, win/loss reasons, contract changes, fee schedules, milestone billing, resource capacity, disciplines, consultants, deliverables, project health, cost-to-complete and margin forecast.

Audit gates: conversion idempotency; no duplicated forecast; contract history; approved cost/time; currencies kept separate.

## Sprint 4 — documents, treasury and accounting support

**Objective:** reliable document-to-cash workflows in PEN/USD.

Deliverables: XML/PDF vault, import queue, PDF assisted review, UBL fixtures, invoice-to-AR/AP, credit/debit note handling, FX rates and snapshots, bank accounts/reconciliation, PCGE chart/journal/ledger/trial balance, JSON/CSV import and tested backup/restore.

Audit gates: original file preservation; dedupe; no auto-approval; no mixed-currency addition; partial allocation cannot overpay; balanced journals; immutable postings.

## Sprint 5 — Peruvian legal baseline and accountant feedback loop

**Objective:** send a sourced 2026 baseline to the accountant and receive corrections.

Deliverables: effective-dated baseline, official source register, review CSV/JSON, feedback import, comparison report and separate activation approval.

Audit gates: every value has source/effective date; ambiguous categories flagged; comments/corrections preserved; import never activates rules; changes diffed before activation.

## Sprint 6 — management intelligence and continuous improvement

**Objective:** convert data and agent analysis into measurable company improvement.

Deliverables: executive cockpit, exception scan, recurring management reports, opportunity decision playbook, project recovery, Lean improvement experiments, KPI dictionary, outcome tracking and agent evaluations.

Audit gates: defined KPIs, visible data cutoff, recommendations with expected impact/confidence, action owners and outcome measures.

## Sprint 7 — hardening and integration

**Objective:** secure local deployment and interoperability.

Deliverables: authentication, role-based access, protected approvals, audit export, backup/restore, migration tests, Odoo/M365/email/calendar integrations, packaging and monitoring.

Audit gates: no unauthenticated network exposure; least privilege; restore test passes; no secrets in repository/logs; migrations recover safely.

## Audit cadence

1. Record scope and baseline commit.
2. Write tests with each increment.
3. Run unit/integration tests, lint/type and security checks.
4. Review data boundaries, financial correctness and approval gates.
5. Compare work against acceptance criteria.
6. Record defects, severity, owner and target sprint.
7. Update implementation status and this audit register.
8. Open a PR; require human review before merge.

Severity: **Blocker** (data loss, unauthorized financial/external action, material tax/accounting error, security exposure); **High** (core workflow broken); **Medium** (important gap or misleading report); **Low** (usability/documentation).

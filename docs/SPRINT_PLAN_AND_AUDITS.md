# Sprint plan and audit register

A sprint is complete only when its acceptance criteria, automated tests, security checks and manual audit have evidence. Green CI alone does not mean the product is complete or production-ready.

## Sprint 0 — product direction and initial baseline (completed)

**Objective:** create the repository and a minimal business-data prototype.

Delivered: MIT license, documentation, local Python/FastAPI/SQLite service, parties, opportunities, opportunity conversion, manual document register, basic UBL field extraction, initial tax review structure, tests and CI.

**Audit finding:** product positioning was initially too ERP-centric. Corrected: the multi-agent operating system is the product; ERP/CRM is its data and tools layer.

## Sprint 1 — virtual executive team (implemented, prototype)

**Delivered:** versioned registry for CEO/CFO/COO/CMO/PMO/CLO/CTO and specialists; configurable OpenAI-compatible provider; role-scoped company snapshot; parallel six-executive analysis; dependency-ordered CEO synthesis; persisted runs/tasks/errors; specialist consultation endpoint; deterministic mock-provider tests.

**Audit findings and fixes:** an early run exposed SQLite cross-thread connection use; connection setup was corrected and regression tests added. Failed executive reports now prevent false CEO synthesis. Only approved company memory enters agent prompts.

**Remaining:** scheduled execution, authentication/authorization, model cost/usage telemetry, agent evaluation suite, specialist-to-executive delegation and external research connector.

## Sprint 2 — memory, decisions and action follow-through (partially implemented)

**Delivered:** company/project memory records with status and source fields; pending vs approved memory; decision register; proposed/approved action register; audit events; workflow/task history.

**Remaining:** project-specific memory retrieval and ACLs; action reminders; due-date scheduler; UI for decisions and outcomes; authenticated identity and approval.

## Sprint 3 — CRM and service-project lifecycle (partially implemented)

**Delivered:** opportunities, weighted pipeline, proposal versions, CRM interactions, proposal award to contract/project, contract change requests, milestone states, milestone billing to internal receivable, partial payments, professional time and direct project costs.

**Remaining:** capacity calendars, disciplines/skills matrix, consultant commitments and procurement comparison; actual invoice issuance; contract document versions and acceptance evidence; project forecast/cost-to-complete and a full project portfolio dashboard.

**Audit checks:** award conversion is idempotency-protected; won opportunities leave open pipeline; contract value includes only signed changes; milestone cannot bill twice; partial settlements reduce balance; fully settled receivable marks the milestone as paid.

## Sprint 4 — documents, treasury and accounting support (partially implemented)

**Delivered:** XML/PDF original-file vault, SHA-256 deduplication, document import queue, basic UBL extraction, PDF embedded-text extraction (no OCR), manual correction and approval; receivables/payables with partial settlements; FX-rate records with source/date/type and approval; configurable accounts; balanced PEN journals; separate review, approval and posting identities; journal reversal; general ledger and trial balance.

**Delivered additionally:** verified database + document-vault backup and safe restore, with manifest, SHA-256, SQLite integrity and path traversal protections.

**Remaining:** full SUNAT UBL profile/XSD/signature validation, OCR for scanned PDF, bank accounts and statement reconciliation, official daily exchange-rate feed, automatic PEN conversion and exchange differences, full PCGE account catalogue and company mapping, automatic source-event journal postings, automatic invoice-to-AR/AP and credit/debit note settlement.

**Audit checks:** original bytes retained; duplicate files rejected; no parser auto-approval; journals must balance; approver differs from reviewer; poster differs from both; posted journals are immutable; corrections require a reversal entry; ledger/trial balance include the original and posted reversal pair.

## Sprint 5 — Peru tax baseline and accountant feedback loop (implemented, review pending)

**Delivered:** sourced 2026 JSON/CSV review baseline with stable IDs, applicability, legal references and effective dates; CSV suitable for Excel; per-item and company-level feedback; JSON/CSV re-import to a database review record; diff-preserving storage of proposed values and accountant comments/corrections; import never activates rules.

**Remaining:** accountant must review Icónica-specific facts/interpretations; authenticated approval and separate effective-dated rule activation workflow; UI for comparing changes and managing annual releases.

**Audit checks:** no deletion of original proposed values; unknown/duplicate/missing parameter IDs rejected; review dates and reviewer required; corrected value or applicability required for approved_with_changes; imports do not activate tax rules.

## Sprint 6 — management intelligence and continuous improvement (not implemented)

Deliverables: executive cockpit, recurring management review, KPI dictionary, proactive exceptions, opportunity/proposal playbook, project recovery playbooks, Lean experiments and outcome tracking.

## Sprint 7 — production hardening and integrations (not implemented)

Deliverables: authentication, permissioned multi-user access, secure approval, backup/restore, migrations, Odoo/M365/email/calendar connectors, packaging, monitoring and incident management.

## Audit cadence

1. Record sprint scope and baseline commit.
2. Write tests with each increment.
3. Run unit/integration tests, lint/type/security checks.
4. Review data boundaries, financial correctness and approval gates.
5. Compare work against acceptance criteria.
6. Record defects, severity, owner and target sprint.
7. Update implementation status and this audit register.
8. Open a PR; require human review before merge.

Severity: **Blocker** (data loss, unauthorized financial/external action, material tax/accounting error, security exposure); **High** (core workflow broken); **Medium** (important gap or misleading report); **Low** (usability/documentation).

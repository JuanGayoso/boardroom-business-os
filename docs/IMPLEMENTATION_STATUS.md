# Implementation status — foundation prototype

## A. Multi-agent operating system implemented

- Versioned agent registry for seven executive agents and a specialist catalogue.
- Optional legacy OpenAI-compatible model provider from environment variables; it is not required for Claude Project mode.
- Local MCP stdio bridge for Claude Desktop, exposing scoped business-data tools and safe draft creation without reading Claude session tokens.
- Claude Project instruction pack with the seven executive roles and workflow protocol.
- Cockpit leadership panel now points to Claude Project; browser actions no longer attempt AI calls that require a model API key.
- Weekly company review: CFO, CMO, PMO, COO, CLO and CTO analyze role-scoped company snapshots in parallel; CEO synthesis follows only when all required reviews succeed.
- Persisted agent runs and task-level outputs/errors.
- On-demand consultation for registered specialists with declared data scopes and read-only access.
- Approved company memory kept separately from pending memory and included in executive context.
- Decision register and action register with human review/status transitions.
- Workflow, charters, governance and recurring management-cycle specifications.
- Deterministic mock-provider regression tests for normal, failure and memory-scope paths.

## B. Service-company CRM and project controls implemented

- Parties, opportunities, gross/weighted pipeline grouped by currency and opportunity-to-contract/project conversion.
- Versioned proposals with scope, assumptions and exclusions; submitted/accepted/rejected states.
- CRM interaction timeline for calls, meetings, emails, site visits and follow-up actions.
- Contract change orders with propose → approve/reject → sign lifecycle; only signed changes affect contract value.
- Project milestones; accepted milestone can create a linked receivable and billing event.
- Partial collections/payments; a fully settled receivable marks its associated billing event/milestone as paid.
- Professional time entries and direct project costs with reviewer status.
- Preliminary project fee less approved direct costs indicator.

## C. Documents and Peru tax/accounting support implemented

- Persistent local XML/PDF import queue with SHA-256 deduplication and original-file vault.
- Basic UBL Invoice/CreditNote/DebitNote candidate extraction; PDF embedded-text extraction via pypdf (no OCR in this release).
- Human approval step to convert an import into a normalized document; originals retained.
- Manual tax-service classification, SPOT/detraction record and receipts-for-fees gross/withholding/net detail.
- Effective-dated tax-rule draft records.
- 2026 accountant review package in JSON + spreadsheet-friendly CSV with sources, proposed values, applicability and per-item comments/corrections.
- Feedback importer accepts JSON and edited CSV; stores original proposal and accountant feedback separately. It never activates tax rules.
- Dated, sourced, reviewed exchange-rate records (manual entry; no live FX feed).
- Configurable account catalogue, balanced PEN journals, three-person review/approval/posting workflow, ledger, trial balance and reversal entries.
- JSON snapshot export of implemented tables.

## D. Automated quality evidence

- GitHub Actions CI runs pytest on Python 3.12.
- Latest full audit before this integrity fix: 33 tests collected, 32 passed and 1 failed because restore checked file size before SHA-256. The fix validates the digest first so tampered content is consistently rejected as an integrity failure; the updated head must pass CI before this sprint is signed off.
- Regression tests cover CRM/proposal conversion, project milestone billing/cash settlement, agent workflows, tax feedback import, document preservation/deduplication and accounting journal balance/reversal.

## D.1 Local management cockpit added

- First Spanish browser cockpit served at `/` with no external JavaScript/CSS dependencies.
- Summary cards for commercial opportunities, projects, pending documents and actions.
- Executive panel to trigger the six functional-agent reviews and CEO synthesis, inspect prior runs, and query a registered specialist.
- CRM panel to register a client and opportunity; pipeline table and commercial activity.
- Project profitability view, cash view, open receivables/payables, cash transactions, document queue and file upload.
- Regression test for cockpit route and package data inclusion.

This is an initial internal cockpit, not a finished UX or secure multi-user system. The interaction layer calls the same local API and inherits its current permissions/security limitations.

## E. Important remaining gaps

- Full UX polish, role-aware navigation, multi-user workflows and integrated approval forms for the new local cockpit.
- Authentication, role-based permissions and cryptographically meaningful approvals. Current reviewer/approver fields are names supplied in requests; not secure identity.
- Automatic daily/weekly/monthly scheduler; workflows are user-triggered.
- Specialist hand-off chains to executive agents, richer workflow builder, agent prompt/version management, model usage/cost tracking and substantive evaluation suite.
- Capacity calendars, skills matrix, discipline allocation, consultant commitments, scope creep forecasting, cost-to-complete and detailed project health.
- Milestone billing does not yet create SUNAT electronic invoices; it creates an internal receivable/billing event.
- Persistent import queue exists, but full SUNAT XML/XSD/signature validation, multiple document profiles, OCR for scanned PDFs and advanced extraction/reconciliation remain outstanding.
- Tax rules are not automatically calculated or activated. Export/SPOT/withholding decisions remain human/accountant review.
- Full official PCGE account catalogue and Icónica account mapping must be reviewed/imported. Journal entry posting is manual; no automatic source-event posting.
- Foreign-currency journal lines require explicit PEN debit/credit and retain original amount/rate metadata; no automatic FX valuation/difference calculation.
- Bank-account registry and CSV statement import with original-file retention, deduplication, candidate matching and human-confirmed reconciliation.
- Automatic AP/AR generation from documents, credit/debit note settlement, live bank APIs and automatic bank fee/FX journal postings remain outstanding.
- Full JSON/CSV business-data import, GUI installer and Odoo/M365 connectors.

## F. Production readiness

**Not production-ready for statutory accounting, tax calculation, SUNAT filing, autonomous decisions or payment execution.** API has no authentication and must stay bound to localhost. Accountant-reviewed baseline feedback is stored but not yet activated. Do not expose real company data to an external model provider until its data controls and privacy terms have been assessed.


## G. Claude Desktop / Project integration (no model API key)

- `mcp_server.py` exposes BoardRoom data and safe draft tools through a local MCP stdio server. It calls only the loopback BBOS API.
- Claude Desktop is the model host and uses the user's signed-in Claude session. No Anthropic/OpenAI API key is needed for this route; no Claude session token/cookie is extracted or reused by BBOS.
- `claude-project/PROJECT_INSTRUCTIONS.md` defines the seven roles, review protocol, data rules and decision boundaries.
- `docs/CLAUDE_DESKTOP.md` documents local setup and Project configuration.
- The MCP server exposes read tools plus creation of proposed decision/action records. It does not approve records, post journals, execute payments or activate tax rules.
- The classic Claude Project is not itself a persistent independent-agent backend. Analyses stay in Claude conversations unless written back as explicit decision/action drafts. Do not claim seven separate parallel model executions unless the Claude host actually provides native subagent execution in that chat.
- The earlier `/agent-workflows/weekly-company-review` and `/agents/{id}/consult` routes remain tied to the legacy provider. The recommended Claude Project route does not use them.

# API reference (0.1.0)

Base URL: `http://127.0.0.1:8000`. Interactive OpenAPI documentation: `/docs`.

## Master data and CRM

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/parties` | Create client, supplier, professional or other party |
| GET | `/parties` | List active parties |
| POST | `/opportunities` | Create commercial opportunity |
| GET | `/opportunities` | List opportunities by status |
| GET | `/reports/pipeline` | Open weighted pipeline, grouped by currency |
| POST | `/opportunities/{id}/convert` | Convert open opportunity to contract and project |
| POST | `/opportunities/{id}/proposals` | Create a versioned fee/scope proposal |
| GET | `/proposals` | List proposals by opportunity/status |
| POST | `/proposals/{id}/status` | Submit/withdraw/reject a proposal |
| POST | `/proposals/{id}/accept-and-convert` | Award an issued proposal and create linked contract/project |
| POST/GET | `/crm/activities` | Record and query calls, meetings, emails and follow-ups |
| POST/GET | `/contracts/{id}/changes` | Create/list contract change requests |
| POST | `/contract-changes/{id}/review` | Approve/reject proposed change |
| POST | `/contract-changes/{id}/sign` | Record human signature/date after approval |
| GET | `/contracts/{id}/value` | Show original fee plus signed changes |

## Documents and tax review

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/documents/manual` | Register a document as needs_review |
| POST | `/documents/parse-xml` | Parse a supported basic UBL XML into a non-persisted review draft |
| GET | `/documents` | List documents |
| POST | `/documents/{id}/approve` | Mark document as reviewed (reviewer name is not authenticated) |
| POST | `/documents/{id}/service-tax-assessment` | Record local/export/exempt/inaffected classification for review |
| POST | `/service-tax-assessments/{id}/review` | Record reviewer decision |
| POST | `/documents/{id}/detraction` | Record manually reviewed SPOT/detracción assessment |
| POST | `/detractions/{id}/deposit` | Record BN deposit reference and amount |
| POST | `/documents/{id}/fee-receipt-details` | Record gross/withheld/net values for a receipt for fees |
| POST | `/tax/rules` | Create an inactive draft tax rule |
| POST | `/tax/rules/{id}/approve` | Activate after source/date/reviewer metadata is supplied |
| GET | `/tax/rules/active` | Retrieve approved rules effective on a date |
| POST | `/tax-review/import` | Import an accountant-reviewed 2026 package; records feedback only, no activation |
| GET | `/tax-review/imports` | List accountant feedback imports |
| GET | `/tax-review/imports/{id}` | Inspect comments, decisions, corrections and original values |

## Projects and treasury

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/projects/{id}/milestones` | Add project fee/delivery milestone |
| POST | `/projects/{id}/time-entries` | Register hours (pending approval) |
| POST | `/time-entries/{id}/approve` | Approve hours for internal cost reporting |
| POST | `/projects/{id}/costs` | Register direct project cost (pending approval) |
| POST | `/project-costs/{id}/approve` | Approve a project cost |
| POST | `/financial-items` | Create receivable or payable |
| GET | `/financial-items` | List receivables/payables |
| POST | `/cash-transactions` | Record receipt/payment and allocate partial settlements |
| GET | `/cash-transactions` | List recorded cash movements |
| GET | `/reports/cash-forecast` | Show open items, weighted pipeline and recorded cash separately |
| GET | `/reports/project-profitability` | Preliminary contract-fee-less-approved-direct-cost indicator |
| POST | `/milestones/{id}/status` | Move milestone through planned/in-progress/accepted |
| POST | `/projects/{id}/milestones/{milestone_id}/bill` | Convert accepted milestone into receivable and billing event |
| GET | `/billing-events` | List milestone billing events |
| POST | `/exchange-rates` | Record a dated, sourced FX rate (pending by default) |
| POST | `/exchange-rates/{id}/review` | Approve/reject FX rate for use |
| GET | `/exchange-rates` | Retrieve latest approved rate of a type on/before a date |
| GET | `/export/json` | Export implemented tables as an interchange snapshot |

## Example: create client and opportunity

```bash
curl -X POST http://127.0.0.1:8000/parties \
  -H "Content-Type: application/json" \
  -d '{"kind":"client","name":"Cliente de demostración","country_code":"PE"}'
```

Use the returned party `id`:

```bash
curl -X POST http://127.0.0.1:8000/opportunities \
  -H "Content-Type: application/json" \
  -d '{"party_id":"PASTE_PARTY_ID","name":"Diseño de edificio","fee_amount":"85000.00","currency":"PEN","probability":"0.35","service_line":"Arquitectura"}'
```


## Multi-agent operating system

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/agents` | List executive and specialist agent definitions |
| GET | `/agent-workflows` | List configured workflows |
| POST | `/agent-workflows/weekly-company-review` | Run six executive reviews followed by CEO synthesis |
| GET | `/agent-runs` | List workflow runs |
| GET | `/agent-runs/{id}` | Inspect task-level status, inputs, outputs and errors |
| POST | `/company-memory` | Propose company or project memory (starts pending) |
| GET | `/company-memory` | List memory by scope and status |
| POST | `/company-memory/{id}/review` | Approve/reject a memory proposal |
| POST | `/decisions` | Register a proposed decision |
| GET | `/decisions` | List decisions |
| POST | `/decisions/{id}/review` | Record owner decision |
| POST | `/action-items` | Register a proposed action |
| GET | `/action-items` | List action register |
| POST | `/action-items/{id}/approve` | Approve an action |
| POST | `/action-items/{id}/status` | Advance approved action status |

### Run the weekly executive review

Configure `BBOS_LLM_API_KEY` (or `OPENAI_API_KEY`) and `BBOS_LLM_MODEL` in the environment, then:

```bash
curl -X POST http://127.0.0.1:8000/agent-workflows/weekly-company-review \
  -H "Content-Type: application/json" \
  -d '{"question":"¿Qué debe priorizar la dirección esta semana?","data_cutoff":"2026-12-02"}'
```

The workflow builds one company snapshot, asks CFO, CMO, PMO, COO, CLO and CTO to analyse role-scoped information, then asks CEO to synthesize only if all six reports succeed. A failed task returns a `partial` status and prevents false final synthesis. Agent runs and task outputs are persisted.

### Import accountant feedback

```bash
bbos import-accountant-review ./peru-tax-baseline-2026-reviewed.json --imported-by "Juan Gayoso"
```

The import response includes an `import_id`. Inspect it at `GET /tax-review/imports/{import_id}`. Import does not activate tax rules.


## Proposal-to-cash flow

1. Create an opportunity.
2. Create one or more proposal versions; the version number is assigned automatically.
3. Mark the winning proposal as submitted.
4. Use `/proposals/{id}/accept-and-convert` to mark the selected proposal accepted and create the contract/project. Open weighted pipeline drops to avoid duplicate forecasting.
5. Create project milestones with fee amounts and currencies.
6. Move the milestone to `in_progress`, then `accepted`.
7. Bill the accepted milestone. BBOS creates a receivable and a billing event, and prevents billing the same milestone twice.
8. Record one or more partial receipts against the receivable. When the balance reaches zero, the billing event and milestone become paid.

Contract changes have their own proposed → approved → signed lifecycle. Only signed change orders are included in the contract value report. FX records are pending until reviewed and can be queried by date/type; the system does not automatically choose or fetch a rate.

## Important semantics

- Currency is mandatory on monetary records. Amounts are transmitted as decimal strings; do not send JavaScript floating-point calculations as the source of truth.
- Pipeline is only for open opportunities. Converting an opportunity to won removes it from the open pipeline and creates a contract/project.
- Open receivables/payables, probability-weighted pipeline and recorded cash are reported as separate lifecycle views; do not add them together as if they were the same income.
- Documents and XML parse results are review-required. XML parsing does not validate the complete SUNAT profile, digital signature or tax classification.
- Tax rule records are drafts by default. Service tax decisions, detracción amounts and fourth-category withholding values are manually recorded and need professional validation.
- Current API has no authentication, authorization or CSRF layer. Reviewer names are free-text metadata. Keep it bound to localhost and do not expose it to a network. Agent tools are read-only; the provider receives curated summaries and approved company memory.

# API reference (0.1.0)

Base URL: `http://127.0.0.1:8000`. Interactive API documentation: `/docs`.

## Master data and CRM

| Method | Endpoint | Purpose |
|---|---|---|
| POST/GET | `/parties` | Create/list client, supplier, professional or other party |
| POST/GET | `/opportunities` | Create/list commercial opportunities |
| GET | `/reports/pipeline` | Open weighted pipeline, grouped by currency |
| POST | `/opportunities/{id}/convert` | Convert an open opportunity to contract/project |
| POST | `/opportunities/{id}/proposals` | Create a versioned fee/scope proposal |
| GET | `/proposals` | List proposals by opportunity/status |
| POST | `/proposals/{id}/status` | Submit/withdraw/reject a proposal |
| POST | `/proposals/{id}/accept-and-convert` | Award a submitted proposal and create linked contract/project |
| POST/GET | `/crm/activities` | Record/query calls, meetings, emails and follow-ups |
| POST/GET | `/contracts/{id}/changes` | Create/list contract change requests |
| POST | `/contract-changes/{id}/review` | Approve/reject proposed change |
| POST | `/contract-changes/{id}/sign` | Record signature metadata after approval |
| GET | `/contracts/{id}/value` | Original fee plus signed changes |

## Projects and treasury

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/projects/{id}/milestones` | Add project fee/delivery milestone |
| POST | `/milestones/{id}/status` | Move milestone through planned/in-progress/accepted |
| POST | `/projects/{id}/milestones/{milestone_id}/bill` | Convert accepted milestone into internal receivable/billing event |
| GET | `/billing-events` | List milestone billing events |
| POST | `/projects/{id}/time-entries` | Register professional hours (pending approval) |
| POST | `/time-entries/{id}/approve` | Approve hours for internal cost reporting |
| POST | `/projects/{id}/costs` | Register direct project cost (pending approval) |
| POST | `/project-costs/{id}/approve` | Approve a project cost |
| POST/GET | `/financial-items` | Create/list receivables or payables |
| POST/GET | `/cash-transactions` | Record/list receipts/payments and allocate partial settlements |
| GET | `/reports/cash-forecast` | Show open items, weighted pipeline and recorded cash separately |
| GET | `/reports/project-profitability` | Preliminary contract fee less approved direct costs |
| POST | `/exchange-rates` | Record dated sourced FX rate (pending by default) |
| POST | `/exchange-rates/{id}/review` | Approve/reject FX rate for use |
| GET | `/exchange-rates` | Retrieve latest approved rate of a type on/before a date |

## Document import and tax review

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/document-imports` | Upload original XML/PDF to the local vault and create import queue item |
| GET | `/document-imports` | List imported source files |
| GET | `/document-imports/{id}` | Inspect extraction, status and original-file metadata |
| GET | `/document-imports/{id}/original` | Retrieve preserved original bytes |
| POST | `/document-imports/{id}/approve` | Confirm/correct normalized fields and create approved document |
| POST | `/documents/manual` | Register a document manually as needs_review |
| POST | `/documents/parse-xml` | Parse supported basic UBL XML to a non-persisted candidate |
| GET | `/documents` | List normalized documents |
| POST | `/documents/{id}/approve` | Mark a manually registered document reviewed |
| POST | `/documents/{id}/service-tax-assessment` | Record local/export/exempt/inaffected classification for review |
| POST | `/service-tax-assessments/{id}/review` | Record reviewer decision |
| POST | `/documents/{id}/detraction` | Record manually reviewed SPOT/detracción assessment |
| POST | `/detractions/{id}/deposit` | Record Banco de la Nación deposit reference and amount |
| POST | `/documents/{id}/fee-receipt-details` | Record gross/withheld/net values for a receipt for fees |
| POST | `/tax/rules` | Create inactive draft tax rule |
| POST | `/tax/rules/{id}/approve` | Approve a rule after source/date/reviewer validation |
| GET | `/tax/rules/active` | Retrieve approved rules effective on a date |
| POST | `/tax-review/import` | Import accountant-reviewed 2026 JSON package; stores feedback only |
| GET | `/tax-review/imports` | List accountant feedback imports |
| GET | `/tax-review/imports/{id}` | Inspect comments, decisions, corrections and original values |

Upload accepts up to 15 MB per file. XML parsing is basic and review-required; it is not complete SUNAT XSD/signature validation. PDF extraction reads embedded text only; scanned PDFs require manual capture in this version. The original file is stored under the configured local document vault. File upload is deduplicated by SHA-256.

## Accounting

| Method | Endpoint | Purpose |
|---|---|---|
| POST/GET | `/accounts` | Create/list configurable chart-of-account records |
| POST/GET | `/journal-entries` | Create/list journal drafts and entries |
| GET | `/journal-entries/{id}` | Read a journal with lines and debit/credit totals |
| POST | `/journal-entries/{id}/review` | Mark draft as reviewed |
| POST | `/journal-entries/{id}/approve` | Approve after review by a different person |
| POST | `/journal-entries/{id}/post` | Post approved entry by a third person |
| POST | `/journal-entries/{id}/reverse` | Create a draft reversal entry for a posted journal |
| GET | `/reports/general-ledger/{account_code}` | Account ledger with opening and running balance |
| GET | `/reports/trial-balance` | Posted-entry trial balance in PEN |
| GET | `/export/json` | Export implemented records as interchange JSON snapshot |

## Backup and restore

Backup and restore are local CLI operations (not API endpoints):

```bash
bbos backup ./backups/bbos.zip
bbos restore ./backups/bbos.zip --target-dir ./restore/bbos
```

Restore verifies paths, file hashes, SQLite integrity and foreign keys, and writes to a separate directory.

The account chart is configurable and is not preloaded with invented Icónica mappings. Journal debit/credit PEN values must balance. Foreign-currency lines retain original amount and exchange rate as evidence; the user/accountant supplies the PEN book amounts. Posted entries cannot be edited; corrections must use reversal entries. The current reviewer/poster names are not authenticated identities.

## Multi-agent operating system

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/agents` | List executive/specialist registry |
| GET | `/agent-workflows` | List configured workflows |
| POST | `/agent-workflows/weekly-company-review` | Six executive reviews followed by CEO synthesis |
| POST | `/agents/{agent_id}/consult` | On-demand read-only specialist consultation |
| GET | `/agent-runs` | List workflow runs |
| GET | `/agent-runs/{id}` | Inspect task-level status, inputs, outputs and errors |
| POST | `/company-memory` | Propose company or project memory (starts pending) |
| GET | `/company-memory` | List memory by scope/status |
| POST | `/company-memory/{id}/review` | Approve/reject a memory proposal |
| POST/GET | `/decisions` | Create/list proposed decisions |
| POST | `/decisions/{id}/review` | Record owner decision |
| POST/GET | `/action-items` | Create/list proposed actions |
| POST | `/action-items/{id}/approve` | Approve an action |
| POST | `/action-items/{id}/status` | Advance approved action status |

### Run the weekly executive review

Configure `BBOS_LLM_API_KEY` (or `OPENAI_API_KEY`) and `BBOS_LLM_MODEL`, then call:

```bash
curl -X POST http://127.0.0.1:8000/agent-workflows/weekly-company-review \
  -H "Content-Type: application/json" \
  -d '{"question":"¿Qué debe priorizar la dirección esta semana?","data_cutoff":"2026-12-02"}'
```

The workflow builds one company snapshot, asks CFO, CMO, PMO, COO, CLO and CTO to analyze role-scoped information, then asks CEO to synthesize only if all six reports succeed. A failed task returns `partial` and prevents false synthesis. The weekly workflow is user-triggered; no scheduler is included.

### Import accountant feedback

```bash
bbos import-accountant-review ./peru-tax-baseline-2026-reviewed.csv --imported-by "Juan Gayoso"
# or use reviewed JSON:
bbos import-accountant-review ./peru-tax-baseline-2026-reviewed.json --imported-by "Juan Gayoso"
```

For a CSV outside the repository, pass `--baseline ./config/peru-tax-baseline-2026-review.json`. Inspect the import at `GET /tax-review/imports/{import_id}`. Import does not activate tax rules.

## Bank statement reconciliation

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/bank-accounts` | Register a bank account label and currency |
| GET | `/bank-accounts` | List active accounts |
| POST | `/bank-statements/import-csv?bank_account_id=…&created_by=…` | Import a CSV statement, preserve original file and parse transaction lines |
| GET | `/bank-statements` | List imported statements |
| GET | `/bank-statements/{id}/reconciliation` | Inspect statement totals and lines |
| GET | `/bank-statement-lines/{id}/candidates` | Suggest cash transaction matches by exact amount, currency, sign and date within ±7 days |
| POST | `/bank-statement-lines/{id}/match` | Confirm one match manually; the line and cash transaction can only be matched once |

CSV headers may use Spanish or English aliases: date/fecha, description/descripcion/glosa, amount/importe/monto, and optionally currency/moneda and reference/referencia. UTF-8 CSV files up to 10 MB are accepted. Currency must equal the registered bank account currency. The original statement is stored in the local document vault and included in full backups.

### Important matching semantics

- A candidate is a suggestion, not a reconciliation.
- Matching requires exact absolute amount, same currency, compatible sign/direction and transaction date within seven days.
- A human explicitly confirms each match.
- A match links a bank statement line to an already-recorded cash transaction. It does not create another receipt/payment, alter the receivable/payable balance or generate an accounting journal.
- Duplicate statements and one-to-many duplicate matches are blocked. The original statement bytes are retained.

## Important semantics

- Currency is mandatory on monetary records. Amounts are transmitted as decimal strings; avoid binary floating-point calculations.
- Pipeline, signed contract, receivables/payables and actual cash are separate lifecycle stages. Reports must not sum them as additive income.
- Imported documents remain review-required until a human corrects/confirms values.
- Tax rule records are drafts by default. Service tax decisions, detracción values and fourth-category withholding are not automatically determined.
- Keep the API on localhost; no authentication/authorization or secure digital signatures are included in this prototype.

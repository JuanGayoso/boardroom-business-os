# User manual (0.1.0 API prototype)

This release has an API and interactive API explorer, not a finished graphical user interface. Open http://127.0.0.1:8000/docs after starting the server.

## 1. Set up parties

Use `POST /parties` to register a client, supplier or professional. Enter the party type, legal/display name, RUC where applicable, country and contact details. Use synthetic data when testing.

## 2. Build the commercial pipeline

Use `POST /opportunities` to create an opportunity. Record client, service line, expected fee, currency, probability, expected close date and next action.

`GET /reports/pipeline` returns open pipeline grouped by currency. Weighted pipeline is fee × probability. It is not contracted revenue, an invoice or confirmed cash.

## 3. Convert a won opportunity

Use `POST /opportunities/{id}/convert` after the authorized commercial decision. This creates a contract and project linked to the opportunity and changes its status to won. The opportunity then stops contributing to open pipeline. A repeated conversion is rejected.

The current endpoint is a minimal foundation: contract changes, milestones, deliverables, timesheets, consultants and project costs are planned but not yet fully implemented.

## 4. Register documents

Use `POST /documents/manual` for manual entry. The new document stays in `needs_review`. Duplicate issuer/document-type/series/number keys are rejected.

Use `POST /documents/parse-xml` to parse a supported basic UBL Invoice, CreditNote or DebitNote payload. It returns extracted candidate fields but does not persist or approve the document. Verify every field against the original XML.

Use `POST /documents/{id}/approve` to mark a manually registered document reviewed. In 0.1.0, the reviewer is a supplied name; authentication and digital-signature controls are not implemented.

PDF extraction is not yet implemented. Manual entry is available as a fallback.

## 5. Configure tax rules

Create a rule through `POST /tax/rules`. New rules are always draft and are not used in calculations. After an accountant has verified the official source, effective date and rule parameters, `POST /tax/rules/{id}/approve` records the reviewer and verification date.

`GET /tax/rules/active?rule_type=igv&on_date=YYYY-MM-DD` lists approved rules effective on that date. This endpoint is configuration retrieval only; no tax calculation or automatic service classification is implemented yet.

## 6. Export

`GET /export/json` returns a JSON snapshot of implemented tables. It is an interchange export, not a complete backup: original XML/PDF files and other future attachments must also be preserved.

## 7. What is not in this release

There is no finished dashboard/UI, PDF extraction, AP/AR payment allocation, bank reconciliation, full accounting journal/ledger, tax-return generation, CSV/JSON import, or AI agent runtime. See [Roadmap](ROADMAP.md).

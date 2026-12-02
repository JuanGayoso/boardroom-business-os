# Peru tax and accounting design

**This document is a software design specification, not tax advice.** Peruvian rules change; every operational rate, threshold, category, exemption and procedure must be verified against official sources and approved by the company's accountant before activation.

## 1. Tax determination is contextual

Do not infer tax treatment from a customer address or a product label alone. Each service transaction needs a reviewable classification including:
- supplier/service provider and customer identity and tax residence,
- service nature and contractual scope,
- place/use/benefit of service and relevant evidence,
- local vs export designation proposed by user,
- tax category (taxable, exempt, unaffected, export treatment, or pending review),
- rule version and supporting evidence,
- reviewer, decision timestamp and rationale.

Export-of-services treatment must be explicitly reviewed against current Peruvian statutory requirements and facts. The application must not automatically treat every foreign customer invoice as an export or zero-rated operation.

## 2. IGV

Model IGV as an effective-dated rule, with configurable rates, taxable base definitions, exemptions/inafectaciones and rounding rules. For each document, store line-level bases/tax classifications and document-level totals. Validation should recompute subtotals and totals and show differences rather than silently changing user data.

Do not hard-code a single rate in application logic. Example configuration files must be clearly labeled illustrative and inactive until verified.

## 3. Detracciones / SPOT

A detraction decision may depend on the nature of the operation/service or good, category, thresholds, exemptions and rule effective date. Model:
- operation category/code,
- applicable rate,
- threshold or minimum amount condition,
- currency/base calculation rule,
- timing/obligation trigger,
- deposit account (Banco de la Nación) reference,
- constancia number/date and deposited amount,
- amount pending to deposit,
- rule source/version and reviewer.

Never assume all architecture/engineering services share one SPOT treatment. The exact category and contractual facts need accountant review. Track the detraction separately from the invoice total and net cash received.

## 4. Receipts for fees (recibos por honorarios)

Support supplier/person identity, RUC, receipt number, issue date, gross amount, withholding status/amount, net payable, payment allocations and evidence. Fourth-category income rules and withholding thresholds/rates are effective-dated configuration. Do not hard-code a threshold or rate in code. Record whether the issuer's declaration/exception or other legal condition was reviewed when relevant.

## 5. Local and foreign currency

Every document stores original currency and amount. For accounting views, retain the PEN value, exchange-rate value, date, source and rate type (for example, the applicable accounting/tax basis as determined by the accountant). Do not assume a single exchange rate applies to every accounting or tax purpose. Foreign-currency settlement differences should be represented explicitly and reviewed.

## 6. Electronic documents and SUNAT XML

Implement versioned parsers for known SUNAT/U​​BL 2.1 document profiles. XML profile support should be tested with valid fixtures and edge cases. Extract issuer and receiver RUC, document type, series-number, issue date, currency, line items, taxable bases, IGV, total, references and payment terms where present. Do not claim every SUNAT XML variant is supported until tested.

Keep:
- exact original bytes and checksum,
- parser name/version,
- normalized extracted payload,
- validation results,
- human corrections and approval.
Reject unsafe XML constructs; disable external entity resolution and network access in XML parsers. Validate signatures only if an explicit, reliable signature-verification implementation is added.

PDF extraction is assisted capture only. It may use OCR/text extraction, but every financial field requires visual verification. Manual entry must remain available.

## 7. PCGE and journal proposals

Provide a configurable chart of accounts aligned to the current applicable PCGE edition and the company's accounting policy. The app must not assert that one universal account mapping is correct for every transaction. Store mapping rules with effective dates and approval.

Journal lifecycle: draft → reviewed → approved → posted → reversed (where needed). Posted entries are immutable; corrections use reversing/amending entries. Provide journal, ledger and trial balance views after posting. Require balanced debit/credit totals and PEN base currency for statutory-style reporting, while retaining foreign-currency details.

## 8. Official source register (to be completed and verified)

Before activating production tax rules, maintain records from official sources such as:
- SUNAT: IGV, comprobantes de pago electrónicos, recibos por honorarios, detracciones/SPOT and exchange-rate guidance.
- Ministerio de Economía y Finanzas: PCGE and applicable accounting standards.
- El Peruano / official legal publication: laws and amendments.

Each source entry must include the exact regulation/page, article or annex as applicable, publication/effective date, URL, access date, reviewer and affected configuration keys. A generic homepage is not adequate evidence for a tax-rule value.

# Accountant review and feedback workflow

## Purpose

The 2026 configuration package is for review by Icónica's accountant. It contains proposed baseline values, official-source references, applicability conditions and fields for comments/corrections. It is not an automatic legal determination and is not active in BBOS.

## Files to send

- config/peru-tax-baseline-2026-review.json — canonical structured file for round-trip import.
- config/peru-tax-baseline-2026-review.csv — spreadsheet-friendly review matrix.
- config/peru-tax-baseline-2026-review.schema.json — JSON structure.
- docs/TAX_AND_ACCOUNTING_PERU.md — tax design and source notes.

## Instructions for the accountant

For each item, set accountant_review.decision to one of:
- approved: source and interpretation accepted for the stated context.
- approved_with_changes: provide corrected value/conditions and explanation.
- rejected: not applicable or legally incorrect for the stated context.
- needs_more_information: cannot decide without company-specific facts.

Add accountant name, review date, comments and replacement source/legal reference. Do not delete the original proposal; corrections go in review fields. Keep package ID and parameter IDs unchanged. Return both reviewed JSON and edited CSV if possible.

Do not send Clave SOL, passwords, bank credentials or personal information in this package. Company RUC/regime and representative contracts can be provided separately through a secure channel.

## Re-import behavior

The intended importer validates package ID, schema version, unique IDs, decisions, dates, sources and corrections. It retains the original proposal and stores feedback separately. It produces a diff of original value, decision, corrected value/condition, comment/source and next state.

**Reimporting does not activate a rule.** A separate authorized administrator must verify accountant feedback and approve the effective-dated rule after reviewing the diff. The current prototype does not yet implement this import endpoint; until Sprint 5 is complete, return the reviewed JSON for controlled import.

## Company-specific questions

1. Which corporate income-tax regime is Icónica registered under for 2026 (General or MYPE)?
2. Is it registered as an exporter of services, and for which service type?
3. Which contracts/deliverables are properly classified under CIIU 7421?
4. Does any contract include execution of construction works or only design/consultancy?
5. Which detraction exceptions and rules apply to typical invoices/payments?
6. Which professionals have a current suspension certificate?
7. Which exchange-rate type and recognition policy is used for USD invoices/balances/settlement differences?
8. What PCGE mappings and cost-center/project accounting policies are already used?

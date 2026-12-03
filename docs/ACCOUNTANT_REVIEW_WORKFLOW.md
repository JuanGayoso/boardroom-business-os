# Accountant review and feedback workflow

## Purpose

The 2026 configuration package is for review by Icónica's accountant. It contains proposed baseline values, official-source references, applicability conditions and fields for comments/corrections. It is not an automatic legal determination and is not active in BBOS.

## Files to send

- `config/peru-tax-baseline-2026-review.csv`: recommended file for review in Excel; includes each tax parameter, source, proposed value, decision, correction/comment fields and company-profile review fields.
- `config/peru-tax-baseline-2026-review.json`: canonical structured source package.
- `config/peru-tax-baseline-2026-review.schema.json`: JSON structure.
- `docs/TAX_AND_ACCOUNTING_PERU.md`: tax design and source notes.

## Instructions for the accountant

For each row in CSV, set `accountant_decision` to:
- `approved`: source and interpretation accepted for the stated context.
- `approved_with_changes`: provide corrected value/conditions and explanation.
- `rejected`: not applicable or legally incorrect for the stated context.
- `needs_more_information`: cannot decide without company-specific facts.

Fill `accountant_name`, `review_date`, `accountant_comments`, `corrected_value`, `corrected_applicability` and `replacement_source_url` as appropriate. Do not rename column headers or change `parameter_id`. Do not overwrite `proposed_value`; the importer takes the original value from the canonical JSON baseline and imports only the review fields.

At the right side of the CSV, complete company profile and package-level fields where known: RUC, tax regime, exporter registration, activity/CIIU, exchange-rate policy, accountant name/date, overall decision and comments. Use `needs_more_information` where the accountant cannot verify without additional company facts.

Do not send Clave SOL, passwords, bank credentials or unnecessary personal information in this package. Company RUC/regime and representative contracts can be provided separately through a secure channel.

## Re-import process

1. The accountant returns the edited CSV (preferred) or reviewed JSON.
2. Start BBOS locally.
3. Run either:

```bash
bbos import-accountant-review ./peru-tax-baseline-2026-reviewed.csv --imported-by "Juan Gayoso"
# or
bbos import-accountant-review ./peru-tax-baseline-2026-reviewed.json --imported-by "Juan Gayoso"
```

For a CSV outside the repository, supply the canonical baseline explicitly:

```bash
bbos import-accountant-review ./peru-tax-baseline-2026-reviewed.csv \
  --baseline ./config/peru-tax-baseline-2026-review.json \
  --imported-by "Juan Gayoso"
```

The CLI submits the reconstructed package to `POST /tax-review/import` and prints an import ID plus counts/status. Inspect the stored comparison at `GET /tax-review/imports/{import_id}`. The record preserves original proposed values alongside accountant decisions, corrections, comments, reviewer and date.

**Reimporting does not activate a rule.** A separate authorized system-administrator approval and effective-dated activation workflow is still required before rules can affect calculations. The current API has no authentication; reviewer names are metadata, not verified signatures.

## Critical company-specific questions

1. Which corporate income-tax regime is Icónica registered under for 2026 (General or MYPE)?
2. Is it registered as an exporter of services, and for which service type?
3. Which contracts/deliverables are properly classified under CIIU 7421?
4. Does any contract include execution of construction works or only design/consultancy?
5. Which SPOT exceptions apply to its typical local and non-domiciled customers?
6. Which professionals have a current suspension certificate?
7. Which exchange-rate type and recognition policy is used for USD invoices/balances/settlement differences?
8. What PCGE mappings and cost-center/project accounting policies are already used?

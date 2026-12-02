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

The importer is implemented as `POST /tax-review/import`. It validates the package structure, unique parameter IDs, reviewer identity text, ISO review dates, decisions and correction fields. It stores the original package and each reviewed item separately. The resulting import can be inspected through `GET /tax-review/imports` and `GET /tax-review/imports/{import_id}`.

After the JSON has been returned, start BBOS and run:

```bash
bbos import-accountant-review ./peru-tax-baseline-2026-reviewed.json --imported-by "Juan Gayoso"
```

The CLI submits the package to the local API and prints an import ID plus counts/status. Alternatively, POST JSON to `/tax-review/import` with `{"imported_by":"Nombre del responsable","package":{...contenido completo del archivo...}}`.

**Reimporting does not activate a rule.** The import is an immutable accountant-feedback record. A separate authorized system-administrator approval and effective-dated activation workflow is still required before rules can affect calculations. The current API has no authentication, so keep it bound to localhost; reviewer names are metadata, not verified signatures.

## Company-specific questions

1. Which corporate income-tax regime is Icónica registered under for 2026 (General or MYPE)?
2. Is it registered as an exporter of services, and for which service type?
3. Which contracts/deliverables are properly classified under CIIU 7421?
4. Does any contract include execution of construction works or only design/consultancy?
5. Which detraction exceptions and rules apply to typical invoices/payments?
6. Which professionals have a current suspension certificate?
7. Which exchange-rate type and recognition policy is used for USD invoices/balances/settlement differences?
8. What PCGE mappings and cost-center/project accounting policies are already used?

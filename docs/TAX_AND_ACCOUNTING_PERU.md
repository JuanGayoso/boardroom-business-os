# Peru tax and accounting design

**This document is a software design specification, not tax advice.** Rules must be verified for the company's tax regime, the exact service/contract, transaction date and applicable legal changes. The 2026 review package in config/peru-tax-baseline-2026-review.json is a sourced proposal for the accountant, not active system configuration.

## 1. 2026 baseline — values to be reviewed

The official sources consulted on 2026-12-02 support the following starting points:
- Combined IGV/IPM rate for 2026: 18% (IGV component 15.5% and IPM component 2.5%).
- UIT 2026: S/ 5,500.
- Fourth-category withholding: 8% when the payer is a withholding agent; no withholding where an individual receipt is S/ 1,500 or less, or a valid suspension applies.
- Fourth-category 2026 income limits shown by SUNAT: S/ 4,010 monthly in the general independent-worker scenario; S/ 3,208 monthly for directors and similar cases; annual suspension limits S/ 48,125 and S/ 38,500 respectively.
- SPOT Anexo III: Other business services includes CIIU Rev. 3 7421 activities of architecture and engineering and related technical advice; 12% applies to the listed services from 01-04-2018. For Anexo III services, operation amounts equal to or below S/ 700 are generally excluded, subject to specified exceptions.
- SPOT construction contracts: 4% when the transaction legally qualifies as a construction contract under the applicable definition; do not apply automatically to design/consulting.
- Corporate income tax annual rate in General Regime: 29.5%; RMT scale: 10% up to 15 UIT of net annual income, 29.5% on the excess, subject to regime eligibility.
- Export of services: not automatically zero-rated because the customer is foreign. Conditions and evidence are required.
- PCGE: MEF/CNC provides PCGE Modificado 2019; accountant must confirm the accounting policy, applicable updates and detailed account mapping.

Check all of these against the structured review package and source links. The accountant must confirm Icónica's actual income-tax regime, export registration where relevant, service classifications, contracts and accounting policy.

## 2. IGV and IPM

For 2026 the combined rate published by SUNAT is 18%, split as 15.5% IGV + 2.5% IPM under the staged composition set by Law 32387. Model total rate and component rates separately. Store tax class at line/document level (taxable, exempt, unaffected, export treatment, pending review). Do not hard-code the rate in program logic; select a dated, approved rule.

## 3. Detracciones / SPOT — important for architecture services

The current SUNAT appendix lists "Otros servicios empresariales" (Anexo III, numeral 5) and expressly includes activities of architecture and engineering and related technical advisory services, CIIU Rev. 3 code 7421. SUNAT's update table says 12% applies from 01-04-2018 for those listed services. The service category and the contract's actual scope must still be checked. SUNAT also lists exceptions for Anexo III services, including cases involving a non-domiciled user; verify the exception conditions for each customer/operation. A foreign customer may therefore affect both export-of-services analysis and SPOT applicability, but those are separate legal tests.

The same appendix treats "Contratos de construcción" separately (Anexo III, numeral 9) with 4%, for activities under the construction definition of the IGV law. Do not classify architectural design/engineering consulting as a construction contract merely because it concerns a building project. Mixed contracts require review and possibly scope separation.

The general exclusion for Anexo III services is operations equal to or below S/ 700, subject to statutory exceptions. The user of the service is generally the party required to deposit; the provider may be required when receiving the full payment, depending on the rule. Track operation code, rate, amount/base, due moment, Banco de la Nación account reference, constancia and deposited balance.

## 4. Receipts for fees (recibos por honorarios)

Store professional identity, RUC, receipt number, issue date, gross amount, withholding status/amount, net payable, current suspension certificate details and payment allocations. For 2026, SUNAT shows 8% withholding by an agent, exception for receipts of S/ 1,500 or less and suspension limits/thresholds in the review file. The actual withholding depends on payer status, worker's circumstances and valid suspension. Do not treat the 8% as a final annual income tax rate.

## 5. Local and foreign currency

Every document stores original currency and amount. For accounting views retain the PEN value, exchange-rate value, date, source and rate type. No fixed PEN/USD rate is included in the 2026 review package: the rate is date- and purpose-dependent. Accountant must define initial recognition, period-end remeasurement and settlement-difference policy.

## 6. Export of services

SUNAT states that the general export-of-services treatment requires the service to be supplied for consideration from Peru abroad, a domiciled exporter, a non-domiciled user/beneficiary and use/exploitation/enjoyment abroad. Some specific modes, including services performed partially abroad under the described conditions, require prior registration in the Register of Exporters of Services; other enumerated cases are treated differently. Check Article 33 of the IGV law and SUNAT guidance for the exact service and facts. A foreign customer or USD payment alone is insufficient.

## 7. Corporate income-tax regime

The review package includes the General Regime 29.5% annual rate and the RMT progressive scale 10% up to 15 UIT then 29.5% over the threshold. The system must know the company's actual regime before selecting either. Monthly advance payments, coefficients, credits, losses and eligibility rules require additional configuration and accountant review.

## 8. PCGE and journal proposals

Use a configurable chart aligned with the PCGE edition and company policy. The official MEF/CNC portal provides the PCGE Modificado 2019 and identifies Resolución CNC Nº 002-2019-EF/30. Do not assume one account mapping is universal. Each mapping is versioned and reviewed.

Journal lifecycle: draft → reviewed → approved → posted → reversed. Posted entries are immutable; corrections use reversals/amendments. Debits and credits must balance, base currency is PEN for statutory-style reporting and original foreign-currency details remain available.

## 9. Electronic documents and SUNAT XML

Use versioned parsers for supported SUNAT/U​​BL 2.1 profiles. Preserve exact original bytes, checksum, parser/version, normalized fields, validation results and human corrections. Disable XML external entities and network access. A parsed XML draft is not an approved document or tax decision.

PDF extraction is assisted capture only. Every financial field requires visual verification. Manual entry remains available.

## 10. Official references

- SUNAT IGV rate and composition: https://orientacion.sunat.gob.pe/3053-concepto-tasa-y-operaciones-gravadas-igv-empresas
- UIT 2026 D.S. 301-2025-EF: https://busquedas.elperuano.pe/dispositivo/NL/2469116-1/
- SUNAT UIT values: https://www.sunat.gob.pe/indicestasas/uit.html
- SUNAT SPOT appendices and service definitions: https://orientacion.sunat.gob.pe/apendices-del-sistema-de-detracciones
- SUNAT SPOT overview and exclusions: https://emprender.sunat.gob.pe/principales-impuestos/impuesto-general-las-ventas-igv/sistema-detracciones-igv
- SUNAT fourth-category declaration/retention thresholds: https://personas.sunat.gob.pe/trabajador-independiente/declaracion-pago
- SUNAT fourth-category suspension: https://personas.sunat.gob.pe/trabajador-independiente/suspension-retenciones
- SUNAT corporate income-tax rates: https://orientacion.sunat.gob.pe/03-tasas-para-la-determinacion-del-impuesto-la-renta-anual
- SUNAT export of services: https://emprender.sunat.gob.pe/principales-impuestos/impuesto-general-las-ventas-igv/exportacion-servicios
- MEF/CNC PCGE: https://www.mef.gob.pe/es/consejo-normativo-de-contabilidad/pcge

Every rule activated in production must include the official source, exact legal reference, effective dates, verification date, reviewer and approved configuration key. Generic homepages are not sufficient.

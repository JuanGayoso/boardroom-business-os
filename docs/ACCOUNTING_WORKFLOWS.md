# Service-company finance workflows

## Contract lifecycle

A commercial opportunity is only an estimate. When the authorized user marks it won, BBOS creates a linked contract and project and removes the opportunity from the open weighted pipeline. Contract value, invoice value, receivable balance and cash receipts are separate facts.

## Receivables and payables

A financial item stores direction (receivable/payable), party, optional source document, optional project, original amount, open balance, currency and due date. A cash transaction is either a receipt or a payment. Allocation records connect a transaction to one or more open items.

Partial settlement reduces the open balance. Currency must match between movement and allocated item in this version. Over-allocation, wrong direction and amount greater than open balance are rejected. An unallocated portion of a cash transaction remains visible for later allocation.

## Project cost controls

Professional time is entered with hours and an internal cost rate. Direct project costs can be classified and linked to a supplier and supporting document. Both remain pending until a reviewer approves them. The preliminary project indicator subtracts approved costs in the contract currency from signed contract fee; it is not accounting profit and is not a substitute for full cost accounting.

## Peruvian tax evidence

- Local/export service classification is a documented review decision, not an automated legal conclusion.
- SPOT/detracción records carry the operation code, reference to the applicable rule, manually entered rate/base/expected amount and deposit evidence. No category or rate is assumed by the software.
- Receipt-for-fees details carry gross, withholding and net values and must reconcile arithmetically. The legal withholding obligation and applicable threshold still require external verification.
- IGV, export treatment, SPOT and fourth-category withholding must use approved, effective-dated rule records before any future calculation engine is enabled.

## Currency discipline

Keep each currency in its own reporting bucket. Do not add PEN and USD values. This release does not automatically fetch exchange rates or calculate tax/accounting exchange differences.


## Bank statement reconciliation

1. Register the bank account label and currency; avoid storing full account credentials in the prototype.
2. Export the statement from the bank as UTF-8 CSV with date, description and signed amount columns. Include currency and bank reference when available.
3. Import the CSV into the matching bank account. BBOS stores the original file, checksum, statement period and parsed lines.
4. Review each bank line and request candidate matches. Candidates use exact amount, same currency, compatible direction/sign and a date window of ±7 days.
5. Inspect bank reference and cash transaction details; manually confirm a match. A bank line and a cash transaction can only be reconciled once.
6. Investigate unmatched items such as bank fees, FX differences, direct bank charges, receipts not yet registered or payments missing from BBOS. Do not create a duplicate transaction merely to make the reconciliation appear complete.
7. Preserve the reviewed statement and exceptions for the monthly close.

This workflow links statement evidence to existing cash entries. It does not yet import live bank feeds, automatically create accounting journals, or handle statement opening/closing balance reconciliation across all bank formats. A manual match does not alter invoice balances.

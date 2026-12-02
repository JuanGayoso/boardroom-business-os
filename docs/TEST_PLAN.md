# Test plan and acceptance cases

## Financial correctness
- Monetary calculations never use binary floating point.
- Partial payment allocations cannot exceed available payment or document open balance unless an explicit overpayment workflow is used.
- Foreign currency retains source amount, rate, date, source and PEN accounting value.
- Rounding follows a documented, configurable policy and is covered by fixtures.

## CRM and forecast
- Weighted pipeline = eligible open opportunity amount × probability.
- Won opportunities leave open pipeline and link to a contract.
- Issued invoices move expected billing into receivables without duplicating forecast inflows.
- Collections move receivable balances into actual cash; they are not additional revenue.
- Lost/withdrawn opportunities no longer contribute to pipeline.

## Documents
- Valid XML fixture parses into normalized fields.
- Malformed XML is quarantined with a comprehensible error.
- Unsafe XML external entity payload is rejected without network/file access.
- Duplicate document key is flagged and not posted twice.
- PDF extraction remains needs_review until a human approves it.
- Manual entry follows the same validation rules as imported data.
- Source file checksum and parser version are retained.

## Peru tax/accounting
- Rule selection uses transaction date and effective period.
- Expired or unapproved tax rules cannot be used for posting.
- Local/export service classification requires explicit review evidence.
- SPOT decision can be pending and does not invent a rate or category.
- Fourth-category withholding is calculated only from an approved effective rule.
- Journal posting requires approval and balanced entries.
- Posted journal cannot be overwritten; correction requires reversal/amendment.

## Security and governance
- Agent tool policy denies write calls in phase 1.
- Unauthorized users cannot view restricted financial documents.
- Every approved change creates an audit event.
- Backups include both DB and document vault and restore with checksum validation.

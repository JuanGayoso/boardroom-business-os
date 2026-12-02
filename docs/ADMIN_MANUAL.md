# Administrator manual

## User and role administration

Create individual accounts and assign least-privilege roles. Suggested roles:
- Owner / administrator
- General management
- Commercial
- Project manager
- Project team member
- Finance / treasury
- Accounting reviewer
- Read-only analyst

An agent role is not a human identity and cannot approve on behalf of a user.

## Master data governance

Maintain unique RUC values where applicable, controlled document types, currencies, bank accounts and project/service categories. Do not delete master data used in posted transactions; deactivate or merge with an audit trail.

## Tax-rule administration

Every tax configuration record must contain jurisdiction, rule type, rate/amount/threshold where applicable, base definition, effective_from, effective_to, source name, official source URL, retrieval/verification date, reviewer and approval status. A rule without a verified source and human approval must remain draft and must not be used for posting.

## Database and documents

Protect the database and vault with OS-level permissions. Schedule consistent backups, test restores, verify checksums and document retention policy. Do not email raw production databases without encryption.

## Incident response

If an incorrect document or tax rule is detected: stop downstream posting, identify impacted documents/journals, preserve audit evidence, correct through a reversal/amendment workflow, notify the responsible reviewer and record the remediation. Never silently overwrite historical amounts.

# Logical data model

The first schema is deliberately compact and will evolve through versioned migrations.

## Core entities

| Domain | Entities | Notes |
|---|---|---|
| Organization | companies, users, roles, permissions | One-company MVP; keep company_id for portability |
| Parties | parties, party_contacts | Client, supplier, professional; RUC and identity type |
| CRM | leads, opportunities, proposals, activities | Weighted forecast with probability |
| Delivery | contracts, contract_changes, projects, project_phases | Link opportunity to resulting contract |
| Project controls | milestones, deliverables, time_entries, cost_rates, project_costs, consultant_engagements | Supports service fee models and cost to complete |
| Documents | documents, document_lines, document_files, import_jobs | Preserve original file and normalized fields |
| Treasury | receivables, payables, payments, payment_allocations, bank_accounts, cash_movements | Partial settlement and ageing |
| Tax | tax_rules, tax_decisions, tax_withholdings, detraction_records | Effective dated, source linked |
| Accounting | accounts, journal_entries, journal_lines, account_mappings | Human approval and immutable posted entries |
| Governance | audit_events, approval_requests, agent_runs, agent_tool_calls | Complete traceability |

## Identity and uniqueness

Use UUID primary keys. Recommended uniqueness for an imported external document: (issuer_tax_id, document_type_code, series, document_number), scoped by jurisdiction/company as appropriate. Store normalized and original values. A duplicate must be flagged for review; never silently overwrite.

## Monetary representation

Use currency ISO code, decimal amount represented safely (integer minor units or canonical decimal string), exchange rate as canonical decimal string, rate date/source/type and derived PEN amount. Preserve precision and rounding metadata.

## Forecast lineage

Opportunity and contract/invoice/cash records carry source/parent linkage. Record explicit lifecycle events such as opportunity_converted, milestone_billed and receivable_collected. Reports show stage balances separately, not as additive revenue.

## Data retention

Document retention and personal-data processing need a company policy. Keep audit history for financial corrections; define lawful retention and access controls before production.

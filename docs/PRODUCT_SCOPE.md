# Product scope and MVP

## 1. Product definition

BoardRoom Business OS (BBOS) is a governed operating environment for a service company. It has two connected planes:

- **Business system of record:** CRM, clients, projects, contracts, documents, billing, receivables/payables, cash, tax support and management reporting.
- **Agent operating system:** roles, skills, rules, procedures, memory, orchestration, approvals, evaluations and audit records.

Business records remain authoritative. Agent summaries and recommendations never become accounting entries or legal determinations by themselves.

## 2. Reference company profile

The initial template is for a Peruvian architecture/engineering consultancy:
- Revenue primarily from professional services and project-based contracts.
- Fees may be fixed, milestone-based, time-based, progress-based or mixed.
- Projects have deliverables, schedules, team allocations, professional hours, consultants/subcontractors and reimbursable expenses.
- Clients may be local or foreign; projects and services require an explicit tax/export review.
- Suppliers include companies issuing electronic invoices and independent professionals issuing receipts for fees (recibos por honorarios).
- Main working currencies: PEN and USD.

All sample company and transaction data must be synthetic unless a user explicitly imports real data.

## 3. MVP modules

### A. Organization and master data
Company profile, RUC, fiscal address, users, roles, clients, contacts, suppliers, professionals, bank accounts, currencies and project categories.

### B. CRM
Lead → qualified opportunity → proposal → negotiation → won/lost. Store expected amount, currency, probability, expected decision date, next action, owner and evidence. Weighted pipeline is amount × probability, but never treated as confirmed income.

### C. Contracts and projects
Contract, scope, fee model, signed value, change orders, project, phases, milestones, deliverables, planned/actual dates, project manager, team assignments, timesheets, consultant commitments and reimbursable expenses.

Project profitability should distinguish:
- Contracted fee and approved changes.
- Invoiced revenue.
- Collected revenue.
- Direct labor cost (hours × approved cost rate).
- Subcontractor and other direct costs.
- Forecast cost to complete.
- Contribution / margin, with calculation basis visible.

### D. Documents and billing
Document register with issuer/receiver, document type, series/number, dates, currency, exchange rate, bases, taxes, totals, payment terms, project/contract linkage, source file and review state. Support invoices, credit/debit notes and receipts relevant to the workflow; define each supported XML profile explicitly.

### E. Treasury
Receivables/payables, due dates, partial payments/collections, payment allocations, cash/bank accounts, transfers and bank reconciliation references. Forecast view separates:
1. confirmed contractual/billing obligations,
2. issued but unpaid documents,
3. expected opportunities weighted by probability,
4. discretionary or unapproved assumptions.

Lifecycle transitions must prevent the same forecast amount from appearing again as a second independent cash inflow after it becomes a contract or invoice.

### F. Tax and accounting support
Effective-dated configuration for IGV, export-of-services assessment, SPOT/detracciones, fourth-category receipts/withholding and PCGE account mapping. Provide draft journal proposals, journals, general ledger and trial balance only after human approval. The MVP is not a tax-return filing tool.

### G. Management
Sales conversion, pipeline, backlog, project margin, utilization, billed vs collected, ageing, payables, cash runway and forecast variance.

## 4. Out of scope for first MVP

- Direct SUNAT submission, declaration, payment or certification.
- Automatic legal determination of exported-service treatment.
- Payroll, inventory, fixed assets depreciation, full statutory financial statements.
- Automatic bank connectivity or unattended payment execution.
- Multi-tenant SaaS, complex consolidation and multi-company eliminations.
- Autonomous agent writes to accounting or tax records.

## 5. MVP acceptance definition

A user can:
1. Create a client and opportunity, submit a proposal, set a close probability and see weighted pipeline.
2. Convert a won opportunity into a contract/project without duplicating pipeline value.
3. Define project fee milestones, deliverables, time, expenses and suppliers.
4. Register an issued or received document from XML, assisted PDF capture or manual entry.
5. Link invoices/receipts to client, supplier, contract and project.
6. Record partial collection/payment and see open balances and due dates.
7. View cash flow separated into confirmed and probabilistic amounts.
8. Work with PEN/USD and explicit, auditable exchange rates.
9. Prepare a tax/accounting review packet with source evidence and configured rules.
10. Export/import JSON and create/restore a verified backup.
11. Inspect an audit trail for every material change.

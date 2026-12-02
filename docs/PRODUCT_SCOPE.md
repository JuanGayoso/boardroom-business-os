# Product scope — the multi-agent company operating system

## 1. The product in one sentence

**BoardRoom Business OS is a virtual leadership and operating team that helps the owners and managers run, understand, improve and grow a company.** It provides continuous analysis, advice, planning, coordination and follow-through through specialized AI agents working from a shared, governed company context.

It is not an ERP with chatbots attached. The multi-agent organization is the product. CRM, project controls, finance, accounting support, documents and other systems are the operational memory and tools that allow the organization to reason from real company information.

## 2. What the system should help the company do

BBOS should help leadership answer:
- Are we working on the right strategy and priorities?
- Which opportunities should we pursue, price differently, decline or renegotiate?
- Is our pipeline sufficient and likely to convert?
- Which projects are at risk of schedule slippage, scope creep, low margin or client dissatisfaction?
- Do we have the right people and capacity for the work we are selling?
- What is happening to cash, collections, payables, profitability and working capital?
- Are proposals, contracts and delivery obligations commercially safe?
- Where are processes wasting time or producing rework?
- Which improvements will create the highest value, and how will we know they worked?
- What decisions should the owner make this week, and what evidence supports them?

The system must not only answer questions. It should proactively surface exceptions, formulate options, assign analysis to the right agents, recommend actions, track approved decisions and revisit outcomes.

## 3. Two connected foundations

### A. Agent Operating System — the core product
Executive team, specialist agents, skills, procedures, workflows, shared company context, memory, decision log, evidence register, action tracking, approvals, evaluation and audit. The operating system should support daily exceptions, weekly operating reviews, monthly management reviews and quarterly strategy cycles.

### B. Business Data & Tools Layer — the evidence and action substrate
CRM and commercial pipeline; clients, proposals, contracts and projects; project delivery and capacity; documents, billing, receivables/payables, cash and management accounts; Peru tax/accounting support; and later integrations with Odoo, Microsoft 365, email, calendars, document stores, BIM/project systems and other company tools.

SQLite and the first local CRM/ERP modules are a proof-of-concept data layer, not the definition of the product.

## 4. Reference organization: Peruvian architecture and engineering consultancy

The initial model is tailored to a professional-services company like Icónica:
- Design and consulting revenue is won through relationships, proposals and contracts.
- Work is organized as client projects with scopes, deliverables, milestones and fee models.
- Project profitability depends on professional hours, disciplines, external consultants, revisions, coordination and scope changes.
- Resources are shared between concurrent projects, so capacity and sequencing matter.
- Cash depends on advances, milestone billing, progress valuations, client acceptance, invoice terms and collections.
- Suppliers include companies and independent professionals issuing recibos por honorarios.
- Local and foreign clients require distinct tax review.
- Management needs a combined view of sales, backlog, utilization, project performance, cash and strategic priorities.

## 5. Executive agent organization

- **CEO / Chief of Staff:** direction, priorities, trade-offs, decision briefs and cross-functional coordination.
- **CFO:** financial health, cash, budgets, pricing economics, project contribution, receivables/payables and accountant coordination.
- **COO:** operating model, processes, capacity, utilization, quality, workload and improvement.
- **PMO:** portfolio, project performance, delivery risk, schedules, scope, milestones and project controls.
- **CLO:** contract obligations, commercial risks, claims, compliance watch and issue spotting; not a substitute for counsel.
- **CMO:** market, positioning, key accounts, development, content, lead generation, proposals and conversion.
- **CTO:** information systems, data quality, automation, integrations, AI governance and cybersecurity.

Specialists are called for deeper analysis: key-account research, proposal/fee estimation, architecture/BIM/VDC operations, project controls, people/capacity, procurement, tax-document preparation, Lean improvement, market/regulatory research and management analytics.

## 6. Standard management cycles

- **Daily:** urgent exceptions, overdue decisions, cash/collection alerts, project blockers and client matters.
- **Weekly:** company pulse, sales pipeline, project health, resource capacity, cash outlook, risks and decisions.
- **Monthly:** management performance, project profitability, commercial conversion, cash, cost, utilization and improvement outcomes.
- **Quarterly:** strategy, target markets, service portfolio, pricing, capacity, investment and capability-building.

## 7. Agent workflow principles

1. Start with a clear business question or trigger.
2. Retrieve authorized data and disclose its cutoff date.
3. Assign work to agents by responsibility and expertise.
4. Parallelize only independent analysis; preserve dependency order.
5. State evidence, assumptions, unknowns, risks and confidence.
6. Have CEO/Chief of Staff synthesize cross-functional implications.
7. Present options, recommendation, expected effect, cost/effort, owner and success metric.
8. Obtain human approval for consequential decisions and external actions.
9. Record the decision and follow-up; measure whether results occurred.

## 8. Business records are not agent memory

The database is the source of truth for operational facts. Agent memory stores approved context, decisions and lessons with provenance. It must never turn an agent guess into a company fact.

## 9. Initial releases

The current branch is a foundation prototype. The next product increments must implement the Agent Operating System and advisory workflows alongside the business-data layer. Expanding the ERP in isolation is not an acceptable product strategy.

## 10. Acceptance vision

An owner can request a weekly company review, evaluate an opportunity with cross-functional perspectives, identify projects requiring attention, design a process improvement, approve or reject recommended actions and inspect the evidence behind each recommendation.

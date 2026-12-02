# Agent organization and governance

## Executive agents

- **CEO / Chief of Staff:** strategy, priorities, decision briefs and cross-functional coordination.
- **CFO:** cash, financial performance, budgets, receivables/payables and accounting-review preparation.
- **COO:** operating system, process health, capacity and resource allocation.
- **PMO:** project portfolio, schedules, milestones, risks, deliverables and project controls.
- **CLO:** contracts, obligations, claims and compliance issue spotting; not a legal adviser.
- **CMO:** market positioning, content, campaigns, lead generation and proposal pipeline.
- **CTO:** platform architecture, data quality, automation, integrations and security.

Specialist agents may be invoked for estimating, BIM/VDC, procurement, HR/capacity, tax-document review or analytics. They report to the relevant executive role and do not create independent sources of truth.

## Agent package convention

Each agent definition should include:
- purpose and non-goals,
- owner / accountable human,
- input data contracts,
- authorized tools and read/write scope,
- required skills and procedures,
- decision boundaries and escalation triggers,
- output schema,
- evaluation cases,
- version and change history.

## Workflow model

Use explicit workflows with typed inputs/outputs, preconditions, checkpoints, retry policy and audit events. Parallelize independent research only. Preserve sequential dependencies where one agent's output is required by another.

## Memory

Separate:
1. company facts (approved durable context),
2. project facts (scoped and permissioned),
3. agent working notes (temporary),
4. decision log (human-approved decisions),
5. source/evidence register.

Never store credentials or unnecessary personal data in memory. Memory entries include owner, scope, source, confidence, created/updated dates and expiry/review date.

## Human approval gates

Always require human approval for:
- tax classification or rule activation,
- journal posting,
- payment execution,
- contract acceptance or amendment,
- external communications sent on behalf of the company,
- deleting or merging financial records,
- changing access/security settings.

Initially, all agents have read-only access to the business database.

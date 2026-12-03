# Agent organization and governance

BoardRoom Business OS represents a virtual executive organization. It is the central product, not a set of decorative personas attached to an ERP.

## Executive team

- **CEO / Chief of Staff:** strategy, priorities, decision briefs, executive synthesis and cross-functional coordination.
- **CFO:** cash, financial performance, pricing economics, budgets, project contribution, receivables/payables and accountant coordination.
- **COO:** operating system, process health, capacity, utilization, quality and continuous improvement.
- **CMO:** market positioning, account development, campaigns, lead generation, proposals and pipeline conversion.
- **PMO:** portfolio, schedules, milestones, risks, scope, deliverables and project controls.
- **CLO:** contracts, obligations, claims, commercial risk and compliance issue spotting; not a legal adviser.
- **CTO:** platform architecture, data quality, automation, integrations, security and AI governance.

## Specialist bench

On-demand experts include Proposal & Fee Estimator, Key Account Researcher, BIM/VDC & Design Operations, Project Controls, People & Capacity, Procurement & Consultant Analyst, Tax/Accounting Preparation, Lean/Process Improvement, Market/Regulatory Research and Management Data Analyst.

They report to the requesting executive and never create competing sources of truth.

## Agent package convention

Each versioned agent manifest contains purpose/non-goals, accountability owner, inputs/data scope, instructions, skills/procedures, authorized tools, decision boundaries/escalation, output schema, evaluation cases and change history.

## Workflow model

Use explicit workflows with typed inputs/outputs, preconditions, checkpoints, dependency order, parallel groups, retry policy, human approval gates and audit events. Do not parallelize dependent work. The CEO synthesizes after required executive reports are complete.

## Memory

Separate approved company facts, project facts, temporary agent working notes, human-approved decisions and source/evidence register. Each memory item needs owner, scope, source, confidence, created/updated dates, approval state and expiry/review date. Never store credentials or unnecessary personal data.

## Decision rights

Agents may read permitted facts, analyze, recommend, draft and propose internal actions. Any write action must go through typed business commands and role-based permission checks. Tax decisions, journal posting, payments, contract acceptance, client-facing communications and security changes require human approval. The current prototype has no authenticated authorization layer; reviewer names are metadata only.

## Quality and evaluation

Evaluate evidence grounding, correctness, uncertainty, appropriate escalation, usefulness, time saved and decision outcomes. Keep regression tests for critical workflows. Agent outputs identify data cutoff, sources, assumptions, confidence and unresolved questions.

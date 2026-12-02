# BoardRoom Business OS

**The multi-agent operating system for running, advising, improving and growing a professional-services company.**

BoardRoom Business OS (BBOS) is a virtual leadership team with specialized executive and specialist agents. It helps the owner and managers understand company performance, make decisions, coordinate work, identify risks, improve processes and follow approved actions through to measurable outcomes.

**It is not an ERP with chatbots attached. The multi-agent organization is the product.** The CRM, project, finance, document and accounting modules are its evidence and operational tool layer.

> **Current release:** 0.1.0 foundation prototype. It contains a preliminary local business-data API plus the product/agent architecture. The full multi-agent runtime, graphical management cockpit, secure approvals and complete ERP/CRM workflows remain in development. See [Implementation status](docs/IMPLEMENTATION_STATUS.md).

## What BBOS is meant to do

- Provide a CEO/Chief of Staff agent that coordinates the virtual executive team.
- Have CFO, COO, CMO, PMO, CLO and CTO agents continuously analyze their areas.
- Call specialist agents for proposals, fee estimates, BIM/VDC, project controls, capacity, procurement, tax-document review, Lean improvement, research and analytics.
- Deliver weekly company reviews, opportunity decisions, project recovery plans, monthly performance reviews and quarterly strategy briefs.
- Advise with evidence, alternatives, assumptions, confidence, risks, expected impact and measurable next actions.
- Maintain shared, permissioned company context, project memory, decisions, source evidence and action registers.
- Track whether approved recommendations were implemented and whether they improved results.
- Use CRM, projects, cash, documents and finance as structured information sources.

## The two layers

1. **Agent Operating System — core product:** agent roles, charters, skills, procedures, workflows, orchestration, memory, decision support, human approvals, evaluation and audit.
2. **Business Data & Tools — operational substrate:** CRM, proposals, contracts, projects, project controls, treasury, tax/accounting support, document ingestion and integrations.

The first local SQLite CRM/ERP prototype is only one of the tools available to the virtual organization. It does not define the product.

## Reference company

The initial configuration is designed for a Peruvian architecture and engineering consultancy such as Icónica:
- Project-based professional-services revenue.
- Commercial relationships, proposals, fee estimates and contract negotiations.
- Projects with disciplines, deliverables, milestones, revisions, hours, consultants and reimbursable costs.
- Shared teams and concurrent projects requiring capacity planning.
- Advances, milestone billing, progress valuations, acceptance and collection.
- Local and foreign clients, Peruvian IGV/export assessment, SPOT/detracciones and receipts for fees.

All sample data must be synthetic and visibly marked.

## Executive agents

| Agent | Main responsibility |
|---|---|
| CEO / Chief of Staff | Strategy, priorities, trade-offs, executive coordination and decision briefs |
| CFO | Financial health, pricing economics, cash, budgets and project contribution |
| COO | Operating model, capacity, quality, bottlenecks and process improvement |
| CMO | Markets, accounts, positioning, pipeline, proposals and conversion |
| PMO | Portfolio, schedules, deliverables, scope, risk and project performance |
| CLO | Contract obligations, commercial risk and compliance issue spotting |
| CTO | Systems, data, automation, integrations, security and AI governance |

Specialists are invoked on demand and return their work to the relevant executive agent.

## Implemented in 0.1.0

The present branch includes an early FastAPI + SQLite data service with:
- Parties, opportunities, weighted open pipeline and opportunity-to-contract/project conversion.
- Manual document registration, basic UBL XML candidate extraction and review status.
- Effective-dated tax-rule records and manual service-tax review fields.
- Receivables/payables, partial payments and allocations.
- Project milestones, professional time and direct costs with review markers.
- Preliminary cash and project-cost reports.
- JSON snapshot export, automated tests and CI.

## Not implemented yet

The first executive orchestration slice is now implemented: agent registry, configurable OpenAI-compatible provider, weekly review workflow, parallel executive analysis followed by CEO synthesis, persisted run/task records, approved company memory, decision register, action register and accountant feedback importer. It is still an API prototype: there is no graphical cockpit, authentication/secure approvals, autonomous action execution, specialist workflow runtime, full agent evaluation suite or production-ready ERP.

## Quick start

Requires Python 3.12+ and Git.

```bash
git clone https://github.com/JuanGayoso/boardroom-business-os.git
cd boardroom-business-os
git checkout feat/local-mvp-foundation
python -m venv .venv
```

Activate the environment:

Windows PowerShell:
```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install and run:

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
bbos init-db
bbos serve
```

Open http://127.0.0.1:8000/docs. Run tests using `pytest -q`. The API is local-only by default.

To run executive reviews, set `BBOS_LLM_API_KEY` (or `OPENAI_API_KEY`) and `BBOS_LLM_MODEL` in your terminal before `bbos serve`. The model ID must be enabled for your provider account. `BBOS_LLM_BASE_URL` is optional for another compatible endpoint. See [Installation](docs/INSTALLATION.md).

## Key documents

- [Product scope](docs/PRODUCT_SCOPE.md)
- [Agent operating model](docs/AGENT_OPERATING_MODEL.md)
- [Agent workflows](docs/AGENT_WORKFLOWS.md)
- [Agent governance](docs/AGENT_GOVERNANCE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Implementation status](docs/IMPLEMENTATION_STATUS.md)
- [Sprint plan and audits](docs/SPRINT_PLAN_AND_AUDITS.md)
- [Peru tax baseline for accountant review](config/peru-tax-baseline-2026-review.json)
- [Accountant review workflow](docs/ACCOUNTANT_REVIEW_WORKFLOW.md)
- [Agent operating playbooks](docs/AGENT_WORKFLOWS.md)
- [API reference](docs/API.md)

## License

MIT. See [LICENSE](LICENSE).

## Important disclaimer

BBOS is not SUNAT-certified, does not file tax returns and is not a legal, accounting or investment adviser. Regulatory configuration must be verified against current official sources and approved by the company's accountant before operational use. Agents may advise and draft, but consequential decisions and external actions remain under human authority.

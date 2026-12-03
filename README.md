# BoardRoom Business OS

**The multi-agent operating system for running, advising, improving and growing a professional-services company.**

BoardRoom Business OS (BBOS) is a virtual leadership team with executive and specialist agents. It helps the owner and managers understand company performance, make decisions, coordinate work, identify risks, improve processes and follow approved actions through to measurable outcomes.

**It is not an ERP with chatbots attached. The multi-agent organization is the product.** CRM, project, finance, document and accounting modules are its evidence and operational tool layer.

> **Current release:** 0.1.0 foundation prototype. Includes a local management cockpit, SQLite business-data backend, and a Claude Desktop integration through a local MCP server. Claude uses the user's signed-in session; BBOS does not need an LLM API key for Project-based analysis. It is not a secure multi-user production deployment. See [Implementation status](docs/IMPLEMENTATION_STATUS.md).

## What BBOS is meant to do

- Provide a CEO/Chief of Staff agent that coordinates the virtual executive team.
- Have CFO, COO, CMO, PMO, CLO and CTO agents analyze their areas.
- Call specialist agents for proposals, fee estimates, BIM/VDC, project controls, capacity, procurement, tax-document review, Lean improvement, research and analytics.
- Deliver weekly company reviews, opportunity decisions, project recovery plans, monthly performance reviews and quarterly strategy briefs.
- Advise with evidence, alternatives, assumptions, confidence, risks, expected impact and measurable next actions.
- Maintain shared company context, approved memory, project memory, decisions, source evidence and action registers.
- Track whether approved recommendations were implemented and whether they improved results.
- Use CRM, projects, cash, documents and finance as structured information sources.

## The two layers

1. **Agent Operating System — core product:** agent roles, charters, skills, procedures, workflows, orchestration, memory, decision support, human approvals, evaluation and audit.
2. **Business Data & Tools — operational substrate:** CRM, proposals, contracts, projects, project controls, treasury, tax/accounting support, document ingestion and integrations.

The SQLite CRM/ERP is one tool available to the virtual organization. It does not define the product.

## Reference company

The initial configuration is designed for a Peruvian architecture and engineering consultancy such as Icónica:
- Project-based professional-services revenue, commercial relationships and fee proposals.
- Projects with disciplines, deliverables, milestones, revisions, hours, consultants and reimbursable costs.
- Shared teams and concurrent projects requiring capacity planning.
- Advances, milestone billing, progress valuations, acceptance and collection.
- Local and foreign clients, Peruvian IGV/export assessment, SPOT/detracciones and receipts for fees.

All example data must be synthetic and visibly marked.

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

Specialists are invoked on demand and report to the relevant executive.

## Implemented in this branch

**Agent Operating System**
- Registry for seven executive agents and specialist roles.
- Configurable OpenAI-compatible LLM provider.
- Executive roles and weekly review workflow are defined in BBOS. For the no-API-key mode, Claude Project performs the reasoning through the local MCP bridge; the older in-process workflow provider remains a separate optional/legacy path.
- Persisted workflow runs, task outputs and failure states.
- Scoped on-demand specialist consultation.
- Approved company memory, decision register and action register.

**CRM and service-project operations**
- Parties, opportunities, weighted commercial pipeline and opportunity-to-contract/project conversion.
- Versioned proposals and commercial activity timeline.
- Contract change orders with review/approval/signature states.
- Project milestones and internal milestone-to-receivable billing events.
- Professional time and direct project costs with review.
- Partial collections/payments and cash/project reports.

**Documents, finance and accounting support**
- XML/PDF import queue, local original-file vault and SHA-256 duplicate detection.
- Basic UBL candidate extraction and PDF embedded-text extraction (no OCR).
- Human-reviewed conversion from imported file to normalized document.
- Manual SPOT/detracción, export/local service and receipt-for-fees review records.
- Sourced 2026 tax baseline in CSV/JSON; accountant feedback can be re-imported without activating rules.
- Dated FX-rate records with review state.
- Configurable account chart, balanced PEN journal, review → approval → posting, ledger, trial balance and reversal.

## Claude Desktop and Claude Project

The recommended no-API-key experience is to run the local BBOS API and connect its MCP server to Claude Desktop. Claude Desktop uses the user's signed-in Claude account as the model host; the MCP server only exposes local business tools and does not access Claude session tokens. Create a Claude Project named **BoardRoom Business OS**, load `claude-project/PROJECT_INSTRUCTIONS.md` and the governance documents, then enable the local `BoardRoom Business OS` connector. See [Claude Desktop setup](docs/CLAUDE_DESKTOP.md).

The browser cockpit is for CRM/ERP data operations. Executive reasoning and specialist consultations for this mode take place in the Claude Project, not in the cockpit. The legacy `/agent-workflows/weekly-company-review` and `/agents/{id}/consult` API endpoints still use the configurable provider and are not used by Claude Project MCP mode.

## Not production-ready

There is now an initial local executive cockpit, but it is not a finished multi-user product. Authenticated multi-user authorization, secure digital approval, automatic recurring scheduler, live FX feed, OCR for scanned PDFs, full SUNAT XML schema/signature verification, automatic tax calculator, complete PCGE chart for Icónica, live bank connectivity and full automated source-to-journal posting remain on the roadmap. CSV statement import and human-confirmed reconciliation are included.

Current reviewer names are metadata, not verified identities. Keep API bound to localhost. Do not use the prototype for statutory filing, unattended payments or legal/tax decisions.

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

Open http://127.0.0.1:8000/ for the Spanish management cockpit or http://127.0.0.1:8000/docs for the technical API explorer. Run tests using `pytest -q`.

For the Claude Project workflow, follow [Claude Desktop setup](docs/CLAUDE_DESKTOP.md); no `BBOS_LLM_API_KEY` or `OPENAI_API_KEY` is required. The older in-process workflow provider can still be enabled separately using `BBOS_LLM_API_KEY` and `BBOS_LLM_MODEL`.

## Key documents

- [Product scope](docs/PRODUCT_SCOPE.md)
- [Agent operating model](docs/AGENT_OPERATING_MODEL.md)
- [Claude Desktop / Claude Project setup (no model API key)](docs/CLAUDE_DESKTOP.md)
- [Claude Project instructions](claude-project/PROJECT_INSTRUCTIONS.md)
- [Agent workflows](docs/AGENT_WORKFLOWS.md)
- [Agent governance](docs/AGENT_GOVERNANCE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Implementation status](docs/IMPLEMENTATION_STATUS.md)
- [Sprint plan and audits](docs/SPRINT_PLAN_AND_AUDITS.md)
- [Peru 2026 tax baseline for accountant review — CSV](config/peru-tax-baseline-2026-review.csv)
- [Peru 2026 tax baseline — JSON](config/peru-tax-baseline-2026-review.json)
- [Accountant review workflow](docs/ACCOUNTANT_REVIEW_WORKFLOW.md)
- [API reference](docs/API.md)

## License

MIT. See [LICENSE](LICENSE).

## Important disclaimer

BBOS is not SUNAT-certified, does not file tax returns and is not a legal or accounting adviser. Regulatory configuration must be verified against current official sources and approved by Icónica's accountant before operational use. Agents may advise and draft, but consequential decisions and external actions remain under human authority.

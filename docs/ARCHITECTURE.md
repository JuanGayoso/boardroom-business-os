# Architecture — Agent OS core and business data substrate

## 1. Product architecture

BBOS is organized around the Agent Operating System. The business-data layer is a set of authoritative records and typed tools used by agents and humans.

```text
              OWNER / MANAGEMENT COCKPIT
                         |
              AGENT ORCHESTRATION LAYER
     CEO / CFO / COO / CMO / PMO / CLO / CTO
           + on-demand specialist agents
                         |
        workflows / skills / procedures / memory
           decisions / action register / audit
                         |
        permissioned read models and commands
                         |
       BUSINESS DATA & TOOLS (system of record)
 CRM | Proposals | Contracts | Projects | Finance
 Docs | Treasury | Tax | Accounting | Reporting
                         |
         SQLite + document vault + connectors
```

The ERP/CRM is not the user-facing purpose of the whole product. It is one data source and toolset within the larger virtual organization.

## 2. Technical shape

Start as a modular monolith with explicit boundaries. Use a workflow runner for agent coordination before introducing distributed services.

Suggested stack:
- Python 3.12+.
- FastAPI local API and management endpoints.
- Pydantic typed inputs/outputs.
- SQLite for local single-workstation persistence.
- Primary no-key AI runtime: Claude Desktop/Project hosts the model using the user's signed-in Claude session; a local stdio MCP bridge exposes typed BBOS tools.
- Optional legacy model-provider adapter (OpenAI-compatible endpoint) for the old in-process workflow routes.
- pytest; later add linting, type checks and dependency/security scans.
- A lightweight Spanish web cockpit, selected and implemented after core workflow tests.

Do not commit provider keys. Model provider, base URL, model, temperature and timeout are environment/configuration values.

## 3. Layers and ownership

### Agent Operating System
Agent registry, executive charters, specialist definitions, skills, procedures, workflow contracts, Claude Project instructions, MCP tool scopes, curated context, shared/project memory, decision/action registers, approvals, evaluations and audit.

### Business domain services
Organization, CRM, proposals, contracts, project delivery, documents, billing, treasury, tax/accounting support and reporting. Business services own validation and authoritative writes.

### Read models and tools
Agents initially access curated read-only summaries. A later command tool may draft operational changes; financial/tax/accounting and external actions require permission and an authenticated human approval.

### Persistence
SQLite structured records plus a local document vault. Original XML/PDF bytes must be preserved with hash, MIME type and parser/version metadata. JSON/CSV are interchange formats; full backups include both database and vault.

## 4. Multi-agent execution

A workflow contains a trigger, owner, input contract, data cutoff, task graph, agent roles, dependencies, parallel groups, output schema, approval gates, retries and evaluation cases.

A typical weekly review:
1. Snapshot authorized business data once.
2. Run independent executive analyses (CFO, CMO, PMO, COO, CLO, CTO) in parallel.
3. Persist each individual task output and status.
4. If required tasks fail, mark the run partial/failed and do not present CEO synthesis as complete.
5. Run CEO synthesis only after its dependency tasks complete.
6. Return a decision brief plus proposed actions; never execute those actions automatically.

The first model adapter has no direct database write tools. Prompt content from documents/web/email is untrusted evidence and cannot override permissions.

## 5. Memory and evidence

System-of-record facts, approved company profile, project memory, decision log and temporary working memory are different stores. Every memory item needs owner/scope, source reference, confidence, timestamps, status and expiry/review date. Agents must not convert guesses into company facts.

## 6. Business-data lifecycle and double counting

Opportunity forecast, signed contract, billing milestone, issued receivable/payable and cash movement are separate lifecycle states linked by conversion lineage. Reports must not add amounts from all stages as if they were independent revenue. Preserve source currency, currency code, rate, rate date/source/type and PEN book value; never add PEN and USD together without conversion.

## 7. Document ingestion

Upload/manual capture → file validation/hash → import queue → parser (SUNAT XML/PDF text/manual) → normalized draft and extraction evidence → validation/deduplication → human review → approved document → optional draft journal/receivable/payable. OCR confidence never substitutes for human review. Reject unsafe XML and external entities.

## 8. Security and operations

The current prototype binds to localhost and has no authenticated user system. Do not expose it to a LAN/public internet. Before production: authentication, role-based data access, separate agent tool scopes, protected approvals, encrypted backup, tested restore, migration controls, audit retention and incident procedures.


## 9. Claude Desktop / Project integration

In the recommended configuration, Claude Desktop is the model host and uses the user's signed-in Claude account. BBOS does not call the Claude API and does not consume a copied browser token or session cookie. The local MCP process translates Claude tool calls into requests against the loopback FastAPI service; SQLite and the document vault remain the system of record.

The Claude Project stores organization-wide instructions and executive role charters. It consults live business records through MCP tools. The classic Project itself is not a backend model runtime: analysis outputs are in Claude conversations unless the user explicitly records decisions/actions through the MCP tools.

The legacy Python agent workflow still uses the configurable API provider. It is not the no-key execution path and should not be described as a Claude Desktop session integration.

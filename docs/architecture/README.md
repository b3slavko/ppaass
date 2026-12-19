# Architecture

**Status:** Initial target-architecture baseline  
**Scope:** Process Analysis Coach  
**Last reviewed:** 2026-12-19

This documentation describes the proposed target architecture. It is not a claim that the components have already been implemented or deployed.

## Views

| View | Purpose | Source / status |
|---|---|---|
| C4 Level 1 | System boundary, users and external dependencies | [System context](c4/README.md#level-1--system-context) |
| C4 Level 2 | Runtime containers and their responsibilities | [Containers](c4/README.md#level-2--containers) |
| C4 Level 3 | Internal components and control flow of the agent runtime | [Agent Runtime](c4/README.md#level-3--agent-runtime) |
| Deployment | Physical/runtime topology and trust boundaries | Deferred — no deployment view is maintained yet |

## Architectural direction

Start with a **modular monolith** and an explicit agent workflow runtime. Keep responsibilities separate in code and interfaces without introducing distributed deployment complexity prematurely.

Key decisions:

1. The workflow orchestrator owns state transitions and tool execution.
2. The LLM interprets, extracts, proposes and explains; it does not authoritatively approve workflow gates.
3. Quality Gates are evaluated by deterministic rules.
4. Project knowledge is stored as structured, traceable knowledge items—not inferred from chat history alone.
5. PostgreSQL is the transactional source of truth; vector search is a retrieval aid, not an authority.
6. All model calls pass through an AI Gateway/adapter.
7. File access is mediated by a provider-neutral storage abstraction; deployments may select different storage providers through configuration.
8. Document content is untrusted input and must never be treated as system instructions.

These are proposed architectural decisions. Their approval status is tracked in the [ADR index](decisions/README.md) and in each ADR.

## Container interpretation

In C4, a *container* means an independently meaningful application, service, or data store—not necessarily a Docker container.

The Agent Runtime, AI Gateway and Quality Engine are shown as separate containers to communicate their responsibilities. In the first implementation they may be modules deployed inside the same backend process. Split deployment only when scale, isolation, reliability or team ownership justifies it.

## Technology direction (proposed)

- Web: Next.js + TypeScript.
- API and application services: Python 3.12+ / FastAPI.
- Agent orchestration: LangGraph.
- Contracts and validation: Pydantic / structured model outputs.
- Persistence: PostgreSQL; pgvector where semantic retrieval is needed.
- Files: provider-neutral storage port; candidate adapters include local filesystem (including a directory synchronized by OneDrive for a SharePoint document library) and S3-compatible object storage (e.g. MinIO or Amazon S3). See [ADR-0006](decisions/ADR-0006-provider-neutral-file-storage.md).
- Background work: optional worker/queue when long-running jobs require it.
- Delivery: Docker Compose initially; CI via GitHub Actions.
- Observability: structured logs, traces and metrics (OpenTelemetry).

Technology choices are provisional until the relevant ADRs are accepted.

## How to change the architecture

- Update the relevant embedded diagram in [C4 diagrams](c4/README.md) when system boundaries, responsibilities or dependencies change.
- Add an ADR for a consequential decision, including context, alternatives and consequences.
- Keep diagrams consistent with the implementation, and mark planned components clearly.
- Review architecture changes through pull requests.

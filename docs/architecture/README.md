# Architecture

**Status:** Initial target-architecture baseline  
**Scope:** Process Analysis Coach  
**Last reviewed:** 2026-12-20

This documentation describes the proposed target architecture. It is not a claim that the components have already been implemented or deployed.

## Views

| View | Purpose | Source / status |
|---|---|---|
| C4 Level 1 | System boundary, users and external dependencies | [System context](c4/README.md#level-1--system-context) |
| C4 Level 2 | Runtime containers and their responsibilities | [Containers](c4/README.md#level-2--containers) |
| C4 Level 3 | Component decomposition for all eight application containers | [L3 index](c4/README.md#level-3--component-decompositions); [component catalogue](c4/component-catalogue.md) |
| C4 Level 4 | Logical design for all 56 L3 components | [L4 index](c4/README.md#level-4--component-design-views); [traceability matrix](c4/traceability-matrix.md) |
| Deployment | Physical/runtime topology and trust boundaries | Deferred — no deployment view is maintained yet |

## Architectural direction

Start with a **modular monolith** and an explicit agent workflow runtime. Keep responsibilities separate in code and interfaces without introducing distributed deployment complexity prematurely.

Key decisions:

1. The workflow orchestrator owns state transitions and tool execution.
2. The LLM interprets, extracts, proposes and explains; it does not authoritatively approve workflow gates.
3. Quality Engine combines LLM-assisted expert analysis with deterministic mandatory gates; model-only potential blockers do not block.
4. Project knowledge is stored as structured, traceable knowledge items—not inferred from chat history alone.
5. PostgreSQL is the transactional source of truth; pgvector is optional and vector search is a retrieval aid, not an authority.
6. All model calls pass through an AI Gateway/adapter.
7. Document content is untrusted input and must never be treated as system instructions.

The architectural decisions are tracked in the [ADR index](decisions/README.md); ADR-0001 through ADR-0005 are Accepted.

## Container interpretation

In C4, a *container* means an independently meaningful application, service, or data store—not necessarily a Docker container.

The Agent Runtime, AI Gateway and Quality Engine are shown as separate containers to communicate their responsibilities. In the first implementation they may be modules deployed inside the same backend process. Split deployment only when scale, isolation, reliability or team ownership justifies it.

## Technology direction (proposed)

- Web: Next.js + TypeScript.
- API and application services: Python 3.12+ / FastAPI.
- Agent orchestration: LangGraph.
- Contracts and validation: Pydantic / structured model outputs.
- Persistence: PostgreSQL; pgvector where semantic retrieval is needed.
- Files: provider-independent storage abstraction; MVP uses local filesystem synchronized with SharePoint, with S3-compatible storage as an alternative.
- Background work: optional worker/queue when long-running jobs require it.
- Delivery: Docker Compose initially; CI via GitHub Actions.
- Observability: structured logs, traces and metrics (OpenTelemetry).

The relevant ADRs have been explicitly accepted. Technology details not fixed by those ADRs remain provisional.

## C4 Level 3 and Level 4 coverage

All eight application containers in the Level 2 view have documented component decompositions. The [component catalogue](c4/component-catalogue.md) enumerates 56 stable component IDs. Every component has an implementation-neutral Level 4 design in one of the [eight L4 views](c4/README.md#level-4--component-design-views).

The [traceability matrix](c4/traceability-matrix.md) maps all 56 L3 components to their L4 design elements, relevant accepted ADRs, domain concepts/contracts and related GitHub Issues. Optional Background Worker components and alternative DOC storage providers are documented, not treated as missing coverage.

These documents describe a proposed target architecture; they do not claim that the components are implemented or deployed.

## Component contracts

The [Component Contract Standard](contracts/component-contract-standard.md) defines module-boundary, external-adapter and internal-component contracts. The [Shared Contract Vocabulary](contracts/shared-vocabulary.md) provides canonical cross-component terms and semantics. The [56-component definition plan](contracts/component-contract-plan.md) assigns a contract kind/depth to every catalogue ID and sequences the follow-up work. These are proposed design artifacts; B0 shared vocabulary and B1–B9 contract batches cover all 56 L4 components. The project owner accepted the delivered contract documentation set as design artifacts; this does not imply implementation. See [B2 WEB contracts](c4/level-4/web-application.md#contract-records--b2-web-application-boundary), [B3 Agent Runtime contracts](c4/level-4/agent-runtime.md#contract-records--b3-cross-module-runtime-boundaries), [B3 Quality Engine contracts](c4/level-4/quality-engine.md#contract-records--b3-cross-module-quality-boundaries), [B4 AI Gateway contracts](c4/level-4/ai-gateway.md#contract-records--b4-ai-gateway), [B5 Quality Engine internal contracts](c4/level-4/quality-engine.md#contract-records--b5-quality-engine-internals), [B6 Document Service contracts](c4/level-4/document-service.md#contract-records--b6-document-service), [B7 Agent Runtime internal contracts](c4/level-4/agent-runtime.md#contract-records--b7-agent-runtime-internal-collaborators) and [the execution plan](contracts/component-contract-plan.md).

## How to change the architecture

- Update the relevant embedded diagram in [C4 diagrams](c4/README.md) when system boundaries, responsibilities or dependencies change.
- Add an ADR for a consequential decision, including context, alternatives and consequences.
- Keep diagrams consistent with the implementation, and mark planned components clearly.
- Review architecture changes through pull requests.


## Component contract delivery

The Phase 0 component-contract programme is tracked by [Issue #29](https://github.com/b3slavko/ppaass/issues/29). B0–B9 delivery is complete; the [B9 integrated review report](contracts/b9-integrated-review.md) records 56/56 coverage and cross-contract findings. The project owner accepted the delivered B0–B9 component contract documentation set as design artifacts. This acceptance does not imply that the specified behavior is implemented or that implementation-dependent open decisions are resolved. B8 defines five Draft contracts for the optional Background Worker ([Issue #47](https://github.com/b3slavko/ppaass/issues/47), [PR #48](https://github.com/b3slavko/ppaass/pull/48)); this is architectural documentation only and does not imply implementation, broker adoption or a separate deployment boundary. See the [Background Worker L4 contract records](c4/level-4/background-worker.md#contract-records--b8-background-worker).

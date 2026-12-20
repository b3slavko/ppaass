# C4 Component Catalogue — Level 3 and Level 4

**Status:** Proposed target architecture; Level 3/4 design baseline  
**Issue:** [#26 — Complete C4 Level 4 and traceability documentation](https://github.com/b3slavko/ppaass/issues/26)  
**Source:** [C4 diagrams](README.md)  
**Scope:** All eight application containers retained in the approved Level 2 view.

This catalogue is the authoritative coverage register for the proposed target architecture at Levels 3 and 4. It does not claim that any component is implemented. Level 4 logical design coverage is recorded in the [traceability matrix](traceability-matrix.md). Draft component contracts for the WEB boundary are tracked in [Issue #35](https://github.com/b3slavko/ppaass/issues/35) and maintained in [Web Application L4](level-4/web-application.md#contract-records--b2-web-application-boundary). The contract taxonomy and coverage/depth plan for all 56 IDs are defined in the [Component Contract Standard](../contracts/component-contract-standard.md) and [Component Contract Definition Plan](../contracts/component-contract-plan.md). Detailed contract records are delivered in dependency-ordered batches tracked under [Issue #29](https://github.com/b3slavko/ppaass/issues/29). B6 Document Service contracts (7 records) are documented in [Document Service L4](level-4/document-service.md#contract-records--b6-document-service). The shared vocabulary is in [B0](../contracts/shared-vocabulary.md). Draft contract batches are documented in the relevant L4 views: [B1 AUTH/API (11 records)](level-4/authorization-project-policy.md#contract-records--b1-identity-and-authorization-boundary), [B2 Web (7 records)](level-4/web-application.md#contract-records--b2-web-application-boundary), [B3 Agent/Quality cross-module boundaries (10 records)](level-4/agent-runtime.md#contract-records--b3-cross-module-runtime-boundaries) plus [Quality L4](level-4/quality-engine.md#contract-records--b3-cross-module-quality-boundaries), and [B4 AI Gateway (6 records)](level-4/ai-gateway.md#contract-records--b4-ai-gateway), plus [B5 Quality Engine internals (3 records)](level-4/quality-engine.md#contract-records--b5-quality-engine-internals), [B6 Document Service (7 records)](level-4/document-service.md#contract-records--b6-document-service), and [B7 Agent Runtime internals (7 records)](level-4/agent-runtime.md#contract-records--b7-agent-runtime-internal-collaborators), plus [B8 Background Worker (5 records)](level-4/background-worker.md#contract-records--b8-background-worker). All remain Draft design records; implementation is not implied. The integrated B9 review is recorded in [B9 review report](../contracts/b9-integrated-review.md) ([Issue #49](https://github.com/b3slavko/ppaass/issues/49), [PR #50](https://github.com/b3slavko/ppaass/pull/50)); project-owner acceptance remains pending.

## Container coverage

| L2 ID | Container | L3 document | Component count | Coverage |
|---|---|---|---:|---|
| WEB | Web Application | [web-application.md](level-3/web-application.md) | 7 | Complete |
| API | Backend API | [backend-api.md](level-3/backend-api.md) | 6 | Complete |
| AUTH | Authorization and Project Policy | [authorization-project-policy.md](level-3/authorization-project-policy.md) | 5 | Complete |
| AGT | Agent Runtime | [agent-runtime.md](level-3/agent-runtime.md) | 13 | Complete |
| QLT | Quality Engine | [quality-engine.md](level-3/quality-engine.md) | 7 | Complete |
| AI | AI Gateway | [ai-gateway.md](level-3/ai-gateway.md) | 6 | Complete |
| DOC | Document Service | [document-service.md](level-3/document-service.md) | 7 | Complete |
| WRK | Background Worker (optional) | [background-worker.md](level-3/background-worker.md) | 5 | Complete |
| **Total** | **8 application containers** | **8 L3 views** | **56** | **Complete** |

Data stores in L2 are not application containers requiring separate L3 decomposition. Their access boundaries and responsibilities are described by the owning application modules and storage ports.

## Component register

### WEB — Web Application

| Component ID | Name |
|---|---|
| WEB-01 | Workspace Shell |
| WEB-02 | Conversation Panel |
| WEB-03 | Artifact View Host |
| WEB-04 | Process Model View |
| WEB-05 | Findings and Quality View |
| WEB-06 | Evidence Viewer |
| WEB-07 | API Client |

### API — Backend API

| Component ID | Name |
|---|---|
| API-01 | API Router |
| API-02 | Authentication Adapter |
| API-03 | Request Context Resolver |
| API-04 | Application Use-case Facade |
| API-05 | Contract and DTO Mapper |
| API-06 | Request Integrity Handler |

### AUTH — Authorization and Project Policy

| Component ID | Name |
|---|---|
| AUTH-01 | Identity Claims Mapper |
| AUTH-02 | Project Membership Resolver |
| AUTH-03 | Authorization Policy Evaluator |
| AUTH-04 | Resource Scope Guard |
| AUTH-05 | Authorization Audit Publisher |

### AGT — Agent Runtime

| Component ID | Name |
|---|---|
| AGT-01 | Workflow Orchestrator |
| AGT-02 | Transition Policy |
| AGT-03 | Workflow State Repository |
| AGT-04 | Workflow Recovery Manager |
| AGT-05 | Next Best Action Selector |
| AGT-06 | Context Builder |
| AGT-07 | LLM Task Coordinator |
| AGT-08 | Tool Registry and Executor |
| AGT-09 | Tool Policy Guard |
| AGT-10 | Quality Gate Coordinator |
| AGT-11 | Human Checkpoint Manager |
| AGT-12 | Project Memory Access |
| AGT-13 | Agent Event Publisher |

### QLT — Quality Engine

| Component ID | Name |
|---|---|
| QLT-01 | Quality Analysis Coordinator |
| QLT-02 | LLM Quality Analyst |
| QLT-03 | Finding Normalizer |
| QLT-04 | Evidence Linker |
| QLT-05 | Deterministic Rule Evaluator |
| QLT-06 | Rule Set Registry |
| QLT-07 | Assessment and Gate Resolver |

### AI — AI Gateway

| Component ID | Name |
|---|---|
| AI-01 | Task Model Configuration |
| AI-02 | Provider Capability Registry |
| AI-03 | Request Router |
| AI-04 | OpenAI-compatible Provider Adapter |
| AI-05 | Response Normalizer and Validator |
| AI-06 | AI Observability and Secret Manager |

### DOC — Document Service

| Component ID | Name |
|---|---|
| DOC-01 | Document Identity Registry |
| DOC-02 | Document Version Manager |
| DOC-03 | Document Storage Port |
| DOC-04 | Local File Storage Provider |
| DOC-05 | SharePoint Synchronization Adapter |
| DOC-06 | S3-compatible Storage Provider |
| DOC-07 | Document Ingestion and Extraction |

DOC-04 and DOC-06 are alternative implementations of DOC-03, not a requirement to deploy both. The MVP selection is local filesystem synchronized with SharePoint.

### WRK — Background Worker

| Component ID | Name |
|---|---|
| WRK-01 | Job Intake |
| WRK-02 | Job Dispatcher |
| WRK-03 | Job Executor |
| WRK-04 | Job Recovery Manager |
| WRK-05 | Job State Repository |

## Contract planning coverage

The proposed contract-definition plan covers all 56 component IDs exactly once and assigns each an initial contract kind and depth. This is planning coverage, not completion of the detailed contracts. See the [56-component contract register](../contracts/component-contract-plan.md#3-contract-coverage-register).

## Level 4 coverage

| L2 container | L3 components | L4 design | Coverage |
|---|---:|---|---|
| Web Application (WEB) | 7 | [web-application.md](level-4/web-application.md) | 7/7 |
| Backend API (API) | 6 | [backend-api.md](level-4/backend-api.md) | 6/6 |
| Authorization and Project Policy (AUTH) | 5 | [authorization-project-policy.md](level-4/authorization-project-policy.md) | 5/5 |
| Agent Runtime (AGT) | 13 | [agent-runtime.md](level-4/agent-runtime.md) | 13/13 |
| Quality Engine (QLT) | 7 | [quality-engine.md](level-4/quality-engine.md) | 7/7 |
| AI Gateway (AI) | 6 | [ai-gateway.md](level-4/ai-gateway.md) | 6/6 |
| Document Service (DOC) | 7 | [document-service.md](level-4/document-service.md) | 7/7 |
| Background Worker (WRK, optional) | 5 | [background-worker.md](level-4/background-worker.md) | 5/5 |
| **Total** | **56** | **8 L4 views** | **56/56** |

The [traceability matrix](traceability-matrix.md) maps every L3 component ID to its L4 design element, relevant ADRs, domain concepts/contracts and related GitHub Issues. No L4 exclusions are recorded: optional/alternative components are documented with their deployment semantics.

## Cross-level design constraints

- L2 logical containers do not imply separate deployment units; see accepted ADR-0001.
- Quality Engine combines LLM expert analysis with deterministic mandatory gates; see accepted ADR-0002.
- Project Memory retains versioned, traceable knowledge and analyst authority; see accepted ADR-0003.
- PostgreSQL is the source of truth; pgvector is optional; document storage is provider-independent with local/SharePoint MVP and S3-compatible alternative; see accepted ADR-0004.
- AI Gateway uses OpenAI-compatible provider integration and per-task model configuration. Usage/cost telemetry is observational; no cost/token quotas or enforcement; see accepted ADR-0005.
- The MVP has one in-app analyst per analysis. Process owners and SMEs are offline information sources, not in-app approvers.
- Planned components are architectural design artifacts, not implementation claims.

## Architecture documentation completion checklist

- [x] Every L2 application container has an L3 decomposition.
- [x] Each L3 document describes component responsibilities.
- [x] Each L3 document describes internal interfaces and dependencies.
- [x] Each L3 document identifies external interactions and relevant trust/data boundaries.
- [x] The catalogue enumerates every L3 component with a stable ID.
- [x] The L2 and architecture indexes link to the L3 views.
- [x] Every L3 component has corresponding L4 design documentation; no exclusions are recorded.
- [x] The traceability matrix maps all 56 components to L4 elements, ADRs, domain concepts/contracts and related Issues.
- [x] Optional worker components and alternative document-storage providers are explicitly distinguished from mandatory/simultaneous deployment.
- [x] A proposed contract kind/depth and definition sequence are registered for all 56 components ([Issue #29](https://github.com/b3slavko/ppaass/issues/29)).
- [ ] Detailed component contract records are defined, reviewed and accepted for all 56 components.

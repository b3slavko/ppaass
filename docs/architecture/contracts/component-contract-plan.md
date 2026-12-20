# Component Contract Definition Plan — 56 C4 Components

**Status:** Proposed execution plan — pending project-owner approval  
**Tracking:** [Issue #29](https://github.com/b3slavko/ppaass/issues/29)  
**Standard:** [Component Contract Standard](component-contract-standard.md)  
**Inventory source:** [C4 Component Catalogue](../c4/component-catalogue.md)  
**Baseline:** 8 L2 application containers, 56 L3 components, 8 L4 design documents

## 1. Objective and boundary

Produce a reviewed, traceable architectural contract record for **every one of the 56 stable L3 component IDs**. The output is a design baseline for later implementation planning; it is not implementation work and does not authorize Phase 1.

The plan intentionally uses three contract kinds and three depths:
- **M / D1:** logical module-boundary contract;
- **E / D1:** external-system or adapter boundary contract;
- **I / D2:** concise internal component contract;
- **D0:** justified no-independent-seam record, allowed only with explicit review and still counted in coverage.

No component is automatically a REST endpoint, microservice, deployment unit, database boundary or independently versioned package.

## 2. Execution principles

1. Start with shared domain vocabulary and cross-cutting semantics, then define module and external boundaries before internal collaborators.
2. Work in dependency order: consumers and providers must agree on the same contract; the provider's ownership is authoritative.
3. Keep all records adjacent to the existing L4 component design tables unless review establishes a better shared location. Avoid scattering duplicate definitions.
4. Promote stable, cross-module data types to the domain/application contract baseline; do not copy them into each component card.
5. Specify alternative and optional components explicitly without implying simultaneous deployment.
6. Review each batch against all relevant L3/L4 documents, ADRs, domain contracts and the traceability matrix.
7. Record unresolved policy/technology choices as open questions with owner and decision point; do not silently guess.
8. Do not start implementation Issues #5–#10 as part of this plan.

### 2.2 B1 — identity, authorization and API boundary

B1 is delivered in [PR #34](https://github.com/b3slavko/ppaass/pull/34), tracked by [Issue #32](https://github.com/b3slavko/ppaass/issues/32). Scope: AUTH-01..05 and API-01..06 (11/11 Draft contract records). B1 reuses the merged B0 vocabulary in [PR #33](https://github.com/b3slavko/ppaass/pull/33).

### 2.1 B0 — shared vocabulary baseline

B0 is delivered as a shared cross-cutting reference in [Shared Contract Vocabulary and Cross-cutting Semantics](shared-vocabulary.md), tracked by [Issue #31](https://github.com/b3slavko/ppaass/issues/31). It standardizes actor/authority and project/resource scope, identifiers and version kinds, provenance, domain terms, operation metadata, idempotency/concurrency, result/failure categories, event semantics and security handling. B1–B9 MUST reuse it; amendments discovered by later batches must be reviewed and propagated rather than creating competing definitions.

B0 is a prerequisite for B1. The first component-contract batch is tracked separately in [Issue #32](https://github.com/b3slavko/ppaass/issues/32) and covers AUTH-01..05 and API-01..06. Later batches remain subject to the dependency order below and separate Issues/PRs.

### 2.3 B2 — Web Application boundary

B2 is delivered as seven Draft contract records in [Web Application L4](../c4/level-4/web-application.md#contract-records--b2-web-application-boundary), tracked by [Issue #35](https://github.com/b3slavko/ppaass/issues/35). Scope: WEB-07 API Client (M+E/D1), then WEB-01..06 UI collaborators (I/D2). B2 defines the browser/API consumer boundary and presentation semantics while preserving server authority, project/resource authorization, versioning, provenance and the separation of LLM candidates, analyst dispositions and deterministic quality outcomes. It depends on merged B0 and B1.

### 2.4 B3 — cross-module runtime orchestration

B3 is delivered as ten Draft contract records in [Agent Runtime L4](../c4/level-4/agent-runtime.md#contract-records--b3-cross-module-runtime-boundaries) and [Quality Engine L4](../c4/level-4/quality-engine.md#contract-records--b3-cross-module-quality-boundaries), tracked by [Issue #37](https://github.com/b3slavko/ppaass/issues/37). Scope: AGT-01, AGT-07..10, AGT-12 and QLT-01, QLT-02, QLT-04, QLT-07; all ten are M/D1 module-boundary contracts.

B3 establishes these provider/consumer seams: Runtime↔Quality assessment request/result and gate projection; Runtime/Quality↔AI Gateway typed task invocation and candidate result; Runtime↔Project Memory query/proposal with analyst confirmation authority retained by Memory; Quality↔Document Service/Memory evidence resolution with exact source versions; Runtime↔AUTH execution-time authorization and tool policy. Cross-module calls remain logical application ports inside the modular-monolith boundary, not a mandate for REST endpoints or separate deployments. B3 depends on B0/B1 semantics and B2's authenticated Web/API boundary. Open assessment partial-result vocabulary, audit-outage policy and implementation-specific retry/cancellation remain explicit.


### 2.5 B4 — AI Gateway internals and provider boundary

B4 defines six Draft records in [AI Gateway L4](../c4/level-4/ai-gateway.md#contract-records--b4-ai-gateway), tracked by [Issue #41](https://github.com/b3slavko/ppaass/issues/41) and delivered by [PR #42](https://github.com/b3slavko/ppaass/pull/42). Scope: AI-01..AI-06 — AI-01/02/03/05 are I/D2; AI-04 and AI-06 are E/D1.

The contracts align the B3 consumer seams (AGT-07 and QLT-02) with one provider-neutral task invocation/result model. AI-01 owns explicit per-task model configuration; AI-02 owns versioned capability facts and rejects unsupported/unknown parameters; AI-03 assembles a pinned invocation; AI-04 is the only provider API adapter; AI-05 validates structure against the exact schema version without asserting domain truth; AI-06 resolves secrets server-side and emits safe observational telemetry. ADR-0005 is preserved: reasoning/temperature are sent only when supported, usage/cost telemetry never enforces quotas or budgets, and no provider-specific business contract is exposed.

Open implementation choices (secret manager, capability discovery governance, protocol subset, telemetry retention/outage behavior, retries/timeouts and schema/config storage) remain unresolved and are coordinated with Issue #17 where relevant. B4 depends on B0–B3.

### 2.6 B5 — Quality Engine internals

B5 delivers three Draft internal contracts (QLT-03 Finding Normalizer, QLT-05 Deterministic Rule Evaluator and QLT-06 Rule Set Registry) in [Quality Engine L4](../c4/level-4/quality-engine.md#contract-records--b5-quality-engine-internals), tracked by [Issue #43](https://github.com/b3slavko/ppaass/issues/43). The records preserve the distinction between LLM candidate findings, normalized structural findings, deterministic mandatory-rule outcomes and analyst dispositions. Rule-set identity/version and evaluation reproducibility are explicit; rule authoring/governance and expression language remain open. B5 depends on B0 and B3.

### 2.7 B6 — Document Service

B6 delivers seven Draft contracts (DOC-01..DOC-07) in [Document Service L4](../c4/level-4/document-service.md#contract-records--b6-document-service), tracked by [Issue #44](https://github.com/b3slavko/ppaass/issues/44). PostgreSQL owns document identity, immutable version metadata, provenance and synchronization state; provider storage owns binary bytes behind a provider-independent port. Evidence binds to exact source versions/checksums. Local filesystem is the MVP provider, SharePoint synchronization is supported, and S3-compatible storage is an alternative. Format/OCR, malware scanning, retention/deletion, sync direction/conflict policy and provider migration remain open. B6 depends on B0–B1 and ADR-0004.

### 2.8 B7 — Agent Runtime internal collaborators

B7 delivers seven Draft internal contracts (AGT-02..AGT-06, AGT-11 and AGT-13) in [Agent Runtime L4](../c4/level-4/agent-runtime.md#contract-records--b7-agent-runtime-internal-collaborators), tracked by [Issue #45](https://github.com/b3slavko/ppaass/issues/45). The records define deterministic transition policy, versioned workflow state, recovery coordination, Next Best Action candidate selection, authorized context construction, analyst checkpoint lifecycle and event publication. Workflow/transition authority remains in Agent Runtime; analyst decisions remain explicit and auditable. B7 depends on B3–B6.

### 2.9 B8 — Background Worker

B8 defines five Draft contracts in [Background Worker L4](../c4/level-4/background-worker.md#contract-records--b8-background-worker), tracked by [Issue #47](https://github.com/b3slavko/ppaass/issues/47) and delivered by [PR #48](https://github.com/b3slavko/ppaass/pull/48). Scope: WRK-01 Job Intake (M/D1), WRK-02 Job Dispatcher (I/D2), WRK-03 Job Executor (M/D1), WRK-04 Job Recovery Manager (I/D2), and WRK-05 Job State Repository (I/D2).

The contracts define idempotent durable acceptance, atomic claims and leases, execution-time authorization, handler dispatch through owning application-module contracts, guarded versioned state and recovery that reconciles ambiguous side effects before retry. PostgreSQL remains the job-state source of truth. Worker execution remains optional; synchronous execution is valid for small workloads. Queue/broker selection, lease/retry values, dead-letter handling, cancellation, retention and deployment topology remain open. B8 depends on B0/B6 and preserves B7 workflow and authority semantics.

## 3. Contract coverage register

The following register is the execution checklist. Every canonical component ID appears exactly once. Depth is the initial planning recommendation and may be changed only with a documented rationale during contract definition.

### WEB — Web Application (7/7)

| ID | Component | Kind / depth | Planned contract focus |
|---|---|---|---|
| WEB-01 | Workspace Shell | I / D2 | Composition, analyst/project context, navigation state; no domain authority |
| WEB-02 | Conversation Panel | I / D2 | Message/checkpoint presentation and analyst intent submission |
| WEB-03 | Artifact View Host | I / D2 | View registration/selection and lifecycle; no duplicate domain state |
| WEB-04 | Process Model View | I / D2 | Process read-model consumption and version-checked edit intents |
| WEB-05 | Findings and Quality View | I / D2 | Finding/assessment projection; preserve candidate/confirmed/formal status |
| WEB-06 | Evidence Viewer | I / D2 | Authorized evidence presentation, source version/location/provenance |
| WEB-07 | API Client | M+E / D1 | Authenticated client/server transport, typed requests/results/errors, correlation/cancellation |

### API — Backend API (6/6)

| ID | Component | Kind / depth | Planned contract focus |
|---|---|---|---|
| API-01 | API Router | E / D1 | HTTP transport boundary, route/version policy, middleware and error mapping |
| API-02 | Authentication Adapter | E / D1 | Identity-provider protocol, verified principal and authentication failures |
| API-03 | Request Context Resolver | I / D2 | Trusted actor/project/resource/correlation context construction |
| API-04 | Application Use-case Facade | M / D1 | Dispatch to owning application module contracts; transaction and command/query semantics |
| API-05 | Contract and DTO Mapper | I / D2 | Transport-to-application mapping, validation and compatibility; no domain ownership |
| API-06 | Request Integrity Handler | I / D2 | Idempotency, request correlation, replay/conflict and safe error semantics |

### AUTH — Authorization and Project Policy (5/5)

| ID | Component | Kind / depth | Planned contract focus |
|---|---|---|---|
| AUTH-01 | Identity Claims Mapper | E / D1 | Verified external claims to stable internal ActorContext; issuer/claim trust |
| AUTH-02 | Project Membership Resolver | I / D2 | Membership/ownership facts and repository port; cache/freshness assumptions |
| AUTH-03 | Authorization Policy Evaluator | M / D1 | Deny-by-default actor/action/resource/project policy decision |
| AUTH-04 | Resource Scope Guard | M / D1 | Resource-to-project resolution and cross-project reference rejection |
| AUTH-05 | Authorization Audit Publisher | I / D2 | Safe append-only decision event mapping and audit provenance |

### AGT — Agent Runtime (13/13)

| ID | Component | Kind / depth | Planned contract focus |
|---|---|---|---|
| AGT-01 | Workflow Orchestrator | M / D1 | Start/resume/respond workflow commands, checkpoint results and owning-module dispatch |
| AGT-02 | Transition Policy | I / D2 | Deterministic state/command/gate evaluation and transition rejection |
| AGT-03 | Workflow State Repository | I / D2 | Versioned load/save, optimistic concurrency and persistence failures |
| AGT-04 | Workflow Recovery Manager | I / D2 | Retry/resume eligibility, idempotency and terminal failure semantics |
| AGT-05 | Next Best Action Selector | I / D2 | Candidate action inputs, eligibility/ranking/explanation; formal constraints precedence |
| AGT-06 | Context Builder | I / D2 | Authorized, bounded, version-pinned context bundle and provenance |
| AGT-07 | LLM Task Coordinator | M / D1 | Typed task contract to AI Gateway; candidate validation and prompt/schema identity |
| AGT-08 | Tool Registry and Executor | M / D1 | Allowlisted tool descriptor, argument/result contract and owning-module dispatch |
| AGT-09 | Tool Policy Guard | M / D1 | Re-authorization, scope, approval requirement and allow/deny/checkpoint outcomes |
| AGT-10 | Quality Gate Coordinator | M / D1 | Assessment request/result mapping and formal gate facts to workflow |
| AGT-11 | Human Checkpoint Manager | I / D2 | Analyst checkpoint lifecycle, expected state version and response validation |
| AGT-12 | Project Memory Access | M / D1 | Authorized knowledge query and candidate-change submission; no confirmation authority |
| AGT-13 | Agent Event Publisher | I / D2 | Versioned event envelope, outbox seam and correlation/causation metadata |

### QLT — Quality Engine (7/7)

| ID | Component | Kind / depth | Planned contract focus |
|---|---|---|---|
| QLT-01 | Quality Analysis Coordinator | M / D1 | Fixed process/evidence snapshot assessment request and immutable result |
| QLT-02 | LLM Quality Analyst | M / D1 | Typed AI task, bounded context and candidate findings; no authoritative decisions |
| QLT-03 | Finding Normalizer | I / D2 | Candidate schema/taxonomy normalization and validation failures |
| QLT-04 | Evidence Linker | M / D1 | Authorized evidence resolution, exact source versions and provenance |
| QLT-05 | Deterministic Rule Evaluator | I / D2 | Versioned rule/input evaluation and PASS/FAIL/NOT_APPLICABLE/INSUFFICIENT_EVIDENCE |
| QLT-06 | Rule Set Registry | I / D2 | Immutable rule-set identity/version and rule metadata retrieval |
| QLT-07 | Assessment and Gate Resolver | M / D1 | Distinct LLM/rule outcomes, analyst dispositions and assessment result to Agent Runtime |

### AI — AI Gateway (6/6)

| ID | Component | Kind / depth | Planned contract focus |
|---|---|---|---|
| AI-01 | Task Model Configuration | I / D2 | Versioned per-task model selection and optional reasoning/temperature settings |
| AI-02 | Provider Capability Registry | I / D2 | Model capability profile and parameter compatibility validation |
| AI-03 | Request Router | I / D2 | Typed task envelope to normalized provider invocation plan |
| AI-04 | OpenAI-compatible Provider Adapter | E / D1 | OpenAI-compatible protocol, request/response translation and provider error mapping |
| AI-05 | Response Normalizer and Validator | I / D2 | Structured response/schema validation and untrusted candidate result semantics |
| AI-06 | AI Observability and Secret Manager | E / D1 | Secret resolution and safe usage/cost/latency telemetry; no quota/budget enforcement |

### DOC — Document Service (7/7)

| ID | Component | Kind / depth | Planned contract focus |
|---|---|---|---|
| DOC-01 | Document Identity Registry | M / D1 | Stable provider-independent document identity and authorized references |
| DOC-02 | Document Version Manager | I / D2 | Immutable version/checksum/source-version lifecycle |
| DOC-03 | Document Storage Port | M / D1 | Provider-neutral binary operations, stable references and typed integrity failures |
| DOC-04 | Local File Storage Provider | E / D1 | Alternative DOC-03 adapter; safe filesystem access and atomicity assumptions |
| DOC-05 | SharePoint Synchronization Adapter | E / D1 | MVP local↔SharePoint sync, conflicts, freshness, retry and recovery |
| DOC-06 | S3-compatible Storage Provider | E / D1 | Alternative DOC-03 adapter; S3-compatible operations and provider error translation |
| DOC-07 | Document Ingestion and Extraction | M / D1 | Authorized import/extraction, source-located excerpts and explicit quality/failure result |

DOC-04 and DOC-06 implement the same DOC-03 port as deployment alternatives. DOC-05 is the MVP synchronization integration; this plan does not require all storage options to run simultaneously.

### WRK — Background Worker (5/5)

| ID | Component | Kind / depth | Planned contract focus |
|---|---|---|---|
| WRK-01 | Job Intake | M / D1 | Producer-facing typed job envelope, idempotent acceptance and project scope |
| WRK-02 | Job Dispatcher | I / D2 | Eligibility, lease/claim and concurrency semantics |
| WRK-03 | Job Executor | M / D1 | Handler invocation through owning module contracts; authorization re-check and side effects |
| WRK-04 | Job Recovery Manager | I / D2 | Lease expiry, bounded retry, deduplication and terminal failure |
| WRK-05 | Job State Repository | I / D2 | Durable job state, attempts, lease and result/failure references |

WRK is optional. Its logical contracts must not assume a particular broker or require asynchronous execution for every operation.

## 4. Delivery batches and order

Batches are ordered to resolve shared semantics and boundary dependencies before internal details. The IDs in the register above are the authoritative membership list; batch execution must update status per ID in the working checklist/PR.

| Batch | Focus and components | Main outputs | Depends on |
|---|---|---|---|
| B0 | Shared contract vocabulary, domain types, envelope/error semantics and cross-cutting policy | Canonical shared types, naming/version rules, contract record skeleton | Existing domain baseline; ADR-0001..0005 |
| B1 | Identity, authorization and API boundary: AUTH-01..05; API-01..06 | Authenticated context, policy/resource-scope contracts, API transport and application facade | B0; Issue #17 policy inputs where relevant |
| B2 | Web/API consumer boundary: WEB-07; then WEB-01..06 | Client/server contract, UI view-model/interaction records and provenance/status display semantics | B0–B1 |
| B3 | Cross-module runtime orchestration: AGT-01, AGT-07..10, AGT-12; QLT-01, QLT-02, QLT-04, QLT-07 | Agent↔Quality, Agent↔AI, Agent↔Memory and Agent↔Authorization contract set | B0–B2 |
| B4 | AI Gateway internals and provider boundary: AI-01..06 | Task config/capability/invocation/result contracts and provider/secret/telemetry boundary — delivered in [Issue #41](https://github.com/b3slavko/ppaass/issues/41) / [PR #42](https://github.com/b3slavko/ppaass/pull/42) | B0–B3 |
| B5 | Quality Engine internals: QLT-03, QLT-05, QLT-06 | Finding schema normalization, versioned deterministic rule input/output and registry contracts — delivered in [Issue #43](https://github.com/b3slavko/ppaass/issues/43) | B0, B3 |
| B6 | Document Service: DOC-01..07 | Identity/version/storage-port/adapter/sync/ingestion contracts — delivered in [Issue #44](https://github.com/b3slavko/ppaass/issues/44) | B0–B1; ADR-0004; evidence policy input |
| B7 | Agent Runtime internal collaborators: AGT-02..06, AGT-11, AGT-13 | Seven Draft D2 records delivered in [Issue #45](https://github.com/b3slavko/ppaass/issues/45); state, transition, recovery, context, NBA, checkpoint and event contracts | B3–B6 |
| B8 | Background Worker: WRK-01..05 | Five Draft contracts delivered in [Issue #47](https://github.com/b3slavko/ppaass/issues/47) / [PR #48](https://github.com/b3slavko/ppaass/pull/48): job envelope, handler, lease, retry and durable state contracts | B0, B6; async scope decision |
| B9 | Integration and architecture review: all 56 IDs | Cross-module consistency review, traceability updates, examples and validation report | B1–B8 |

The sequence is a review order, not a requirement to create a separate deployment or PR for every batch. Keep PRs reviewable and group adjacent batches only when dependencies and scope remain clear.

## 5. Per-component execution workflow

For each component:
1. Confirm identity, responsibility and dependency direction against L3 and L4.
2. Assign M/E/I and D1/D2/D0; record rationale, including why no separate API is needed where relevant.
3. Identify provider/consumer and authoritative owner for every interface.
4. Reuse or propose canonical data contracts; identify schema version, provenance and source of truth.
5. Specify success, validation, authorization, conflict, transient and terminal outcomes.
6. Specify preconditions, postconditions, invariants, idempotency, concurrency and recovery according to side effects.
7. Review trust boundaries, privacy, audit and observability.
8. Add at least one representative success/failure example for D1 contracts and testable assertions.
9. Link the record to L3, L4, relevant ADRs, domain concepts and implementation Issues.
10. Mark the component Reviewed only after checklist completion; mark Accepted only after project-owner approval.

## 6. Definition of done and completeness controls

The contract-definition work is complete only when all conditions below hold:

### Coverage
- [ ] 8/8 L2 application containers represented.
- [ ] 56/56 canonical component IDs represented exactly once in the register and exactly once in the detailed contract coverage index.
- [ ] Each component has a contract kind, depth, rationale and status.
- [ ] Any D0 record has a specific justification and reviewer approval; no component is silently excluded.
- [ ] DOC-04/DOC-06 remain alternative providers; WRK remains optional.

### Contract quality
- [ ] All D1 contracts describe operations, data, authority, pre/postconditions, errors, security, reliability, versioning and observability.
- [ ] All D2 contracts describe meaningful inputs/outputs, collaborators, invariants and failure behavior.
- [ ] Domain types and application contracts have one canonical definition.
- [ ] Every cross-module dependency points to an owned interface; no private implementation dependency crosses a module boundary.
- [ ] No unjustified REST, broker, service, database or deployment boundaries have been introduced.
- [ ] ADR-0001..0005 and single-analyst MVP constraints remain satisfied.

### Consistency and traceability
- [ ] L2→L3→L4→contract→ADR→domain→Issue links are valid.
- [ ] Provider and consumer sides agree on names, data, versioning and failure semantics.
- [ ] Security review confirms project/resource authorization and untrusted-input handling at each relevant boundary.
- [ ] Reliability review confirms idempotency, concurrency, retries and recovery for side-effecting operations.
- [ ] Open decisions are explicitly listed with owner/decision point; no provisional choice is presented as accepted.
- [ ] Structural validation checks exact ID coverage, duplicates, broken relative links, heading anchors and Markdown fences.

### Approval
- [ ] Architecture consistency review completed.
- [ ] Project owner has reviewed and accepted the contract baseline.
- [ ] Follow-up implementation work is mapped to Issues/PRs; Phase 1 remains gated by Phase 0 exit and approved Phase 1 plan.

## 7. Known dependencies and open decisions

- Issue #17 must settle or explicitly bound evidence, retention, privacy, access and operational constraints that affect document and evidence contracts.
- Issue #18 defines MVP/pilot evaluation measures; contract observability should support those measures without inventing target thresholds.
- Rule expression/authoring governance and combined assessment status vocabulary remain open in the Quality Engine L4 design.
- Provider capability discovery, secret manager, SharePoint synchronization strategy, conflict policy, retention/deletion and supported extraction formats remain open.
- Worker/broker adoption and asynchronous scope remain optional and evidence-driven.
- Exact API paths, HTTP status mapping, language signatures, Pydantic/TypeScript DTO definitions, SQL schema and concrete retry/timeout values belong to implementation design unless separately approved.

## 8. Expected artifacts

1. This plan and [contract standard](component-contract-standard.md).
2. A completed contract record for each of the 56 component IDs, maintained in the relevant L4 document or a linked contract catalogue.
3. Updated [component catalogue](../c4/component-catalogue.md) and [traceability matrix](../c4/traceability-matrix.md) with contract links/status.
4. Cross-module contract inventory and open-decision log.
5. Validation/review report and project-owner approval record.

This plan is proposed. Starting the contract-definition batches requires approval of this plan; it does not authorize Phase 1 implementation.


### 2.10 B9 — Integrated contract review

B9 is delivered by [Issue #49](https://github.com/b3slavko/ppaass/issues/49) and [PR #50](https://github.com/b3slavko/ppaass/pull/50). It reconciles the 56 canonical IDs, eight L4 contract sets, batch dependencies, traceability and cross-cutting authority/security/reliability semantics. The review report records validated coverage, consistency conclusions, unresolved decisions and validation limits. B9 does not grant project-owner acceptance: all component records remain Draft until the explicit approval required by the standard.


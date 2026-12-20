# C4 Level 4 — Agent Runtime

**Status:** Proposed implementation-neutral design  
**L2 container:** Agent Runtime (AGT)  
**L3 source:** [agent-runtime.md](../level-3/agent-runtime.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0002, ADR-0003, ADR-0005

## Design boundary

Agent Runtime owns workflow orchestration, transition authority, checkpoint/resume behavior, Next Best Action selection and guarded tool execution. It coordinates Quality Engine, AI Gateway, Project Memory and Document Service through application contracts. It does not implement their business rules or treat LLM output as authority.

## Logical module view

```mermaid
flowchart TB
  Orchestrator[AGT-01 Workflow Orchestrator] --> Transition[AGT-02 Transition Policy]
  Orchestrator --> State[AGT-03 State Repository]
  Orchestrator --> Recovery[AGT-04 Recovery Manager]
  Orchestrator --> NBA[AGT-05 Next Best Action]
  Orchestrator --> Context[AGT-06 Context Builder]
  Orchestrator --> Tasks[AGT-07 LLM Task Coordinator]
  Orchestrator --> Tools[AGT-08 Tool Registry and Executor]
  Tools --> Guard[AGT-09 Tool Policy Guard]
  Orchestrator --> Gates[AGT-10 Quality Gate Coordinator]
  Orchestrator --> Human[AGT-11 Human Checkpoint Manager]
  Orchestrator --> Memory[AGT-12 Project Memory Access]
  Orchestrator --> Events[AGT-13 Event Publisher]
  Tasks --> AI[AI Gateway]
  Gates --> Quality[Quality Engine]
  Context --> Docs[Document Service]
  Context --> Memory
  Guard --> Auth[Authorization]
  State --> DB[(PostgreSQL)]
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **AGT-01 Workflow Orchestrator** | Workflow command handler, step coordinator and application-port registry. Contract: start/resume/respond command + trusted context → workflow result/checkpoint. | Loads versioned state, invokes guarded transitions and owning use cases, persists outcome/events. It coordinates but does not embed quality rules, provider calls or memory confirmation policy. |
| **AGT-02 Transition Policy** | State/command normalizer, transition table/policy evaluator and guard result. Contract: current state + command + gate/checkpoint facts → allow/deny + next state. | Pure/deterministic policy where possible. Formal mandatory-rule failure blocks; model-only potential blocker blocks only after analyst confirmation. Invalid transitions are rejected. |
| **AGT-03 Workflow State Repository** | Workflow aggregate mapper, persistence port and optimistic-version adapter. Contract: load/save workflow snapshot with expected version. | Persists state, active step, checkpoint refs and correlation. PostgreSQL is source of truth; concurrent stale writes return conflict. Checkpoint payloads reference, rather than duplicate, sensitive evidence. |
| **AGT-04 Workflow Recovery Manager** | Resume eligibility evaluator, timeout/retry coordinator and idempotency ledger adapter. Contract: failed/interrupted execution → recovery plan. | Distinguishes retryable from terminal failures; revalidates actor/project scope on resume. Retries cannot repeat non-idempotent side effects without deduplication. |
| **AGT-05 Next Best Action Selector** | Candidate-action builder, priority/eligibility evaluator and explanation composer. Contract: workflow state + findings + gate outcomes + open questions → ranked next action. | Deterministic constraints/eligibility take precedence over LLM suggestions. Never recommends bypassing mandatory gates or unconfirmed knowledge policy. Selection is traceable to inputs/reasons. |
| **AGT-06 Context Builder** | Context query planner, authorized source resolver, relevance/budget packer and provenance annotator. Contract: task purpose + project scope → bounded context bundle with source/version refs. | Rechecks authorization through owning modules; applies data minimization and source version pinning. Retrieved documents and memory text remain untrusted data, not instructions. |
| **AGT-07 LLM Task Coordinator** | Task contract registry, prompt/schema selector, AI Gateway client and result validator. Contract: typed task request → validated candidate result or typed failure. | Calls AI Gateway only; records model/prompt/schema identity and correlation. Candidate output cannot persist confirmed knowledge or execute tools without subsequent policy checks. |
| **AGT-08 Tool Registry and Executor** | Allowlisted tool descriptors, argument validator, dispatcher and result mapper. Contract: tool proposal + trusted actor/project context → execution result. | Tool catalog is explicit; execution follows AGT-09. Tool handlers call owning application services, not arbitrary URLs, databases or provider APIs. Idempotency is required where retries may duplicate effects. |
| **AGT-09 Tool Policy Guard** | Tool/action policy mapping, argument/scope validator and approval requirement evaluator. Contract: proposed operation + actor/project/resource → allow/deny/needs-checkpoint. | Re-authorizes at execution boundary; rejects unknown tools, cross-project refs and missing human approval. Model-generated arguments are untrusted. |
| **AGT-10 Quality Gate Coordinator** | Assessment request mapper, result interpreter and workflow-gate projection. Contract: process/evidence snapshot → Quality Engine request; assessment result → gate facts. | Preserves distinction between LLM candidate findings, analyst-confirmed blockers and deterministic mandatory failures. It does not recompute rule outcomes or let analyst rejection override formal FAIL. |
| **AGT-11 Human Checkpoint Manager** | Checkpoint factory, pending-decision repository port and response validator. Contract: required analyst decision → persisted checkpoint; response → validated decision event. | One analyst is the in-app decision-maker in MVP. Checkpoint records decision context, expected state version and actor; resume rechecks authorization and stale-state conflicts. |
| **AGT-12 Project Memory Access** | Memory query adapter, candidate-change submission port and provenance mapper. Contract: project-scoped query/candidate → authorized memory results or proposal result. | Reads authoritative versioned knowledge; submits candidates through EXTRACT/CLASSIFY/VALIDATE/CONFIRM/PERSIST ownership. Runtime cannot mark knowledge confirmed on behalf of LLM. |
| **AGT-13 Agent Event Publisher** | Domain/application event mapper, outbox port and correlation/causation enricher. Contract: workflow outcome → appendable event envelope. | Event payloads use stable IDs/schema versions and minimal references. Publication is not authorization; transactional outbox is a candidate pattern, not an accepted technology decision. |

## Key interaction — workflow step requiring quality and analyst input

```mermaid
sequenceDiagram
  participant O as AGT-01 Orchestrator
  participant T as AGT-02 Transition Policy
  participant G as AGT-10 Quality Gate Coordinator
  participant Q as Quality Engine
  participant H as AGT-11 Human Checkpoint Manager
  participant S as AGT-03 State Repository
  O->>S: Load versioned workflow state
  O->>G: Request assessment for pinned process/evidence
  G->>Q: Evaluate snapshot
  Q-->>G: Findings + deterministic rule outcomes
  G-->>O: Gate facts with provenance
  O->>T: Evaluate next transition
  T-->>O: Block / continue / require analyst decision
  opt Analyst checkpoint required
    O->>H: Create checkpoint
    H->>S: Persist checkpoint and pause state
  end
```

## Data and trust boundaries

- Every operation carries actor, project, correlation and expected-state context.
- Model output, tool proposals and retrieved source content are untrusted.
- Tool authorization is rechecked at execution, not only when a proposal is generated.
- Workflow state, checkpoint decisions and events are durable; browser/chat state is not authoritative.
- Quality Engine owns assessments; Project Memory owns knowledge lifecycle; AI Gateway owns provider integration.

## Deferred choices

Workflow library/graph representation, checkpoint serialization, event delivery, tool catalog, recovery schedules and ranking weights require implementation evidence. Do not freeze them in this L4 baseline.


## Contract records — B3 cross-module runtime boundaries

All records below are **Draft B3** pending architecture review and project-owner acceptance. They define logical application/module ports, not REST endpoints or deployment boundaries. Shared metadata and failure semantics reuse the [B0 Shared Contract Vocabulary](../../contracts/shared-vocabulary.md); trusted actor and scope resolution follows the [B1 AUTH/API contracts](authorization-project-policy.md) and [Backend API contracts](backend-api.md).

#### Shared metadata and operation semantics
All cross-module operations use the applicable B0 fields: operationId, projectId, typed resourceRefs, correlationId, causationId and contractVersion/schemaVersion. Actor identity is resolved from trusted server context, not accepted as authoritative input. Side-effecting commands carry an idempotencyKey where duplicate effects are possible; mutations carry expectedVersion where optimistic concurrency applies. Queries state their snapshot/version freshness. Commands express intent; events record only durably accepted facts. A timeout after dispatch may leave outcome unknown and requires reconciliation, not an assumed failure or success.


### AGT-01 — Workflow Orchestrator contract

- **Owner / kind / depth:** Agent Runtime; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** AGT-02..13; QLT-01/07, AI Gateway, Project Memory application services, AUTH/API.
- **Related ADRs / domain:** ADR-0001, ADR-0002, ADR-0003, ADR-0005; AnalysisSession, ProcessVersion, QualityAssessment, KnowledgeItem and application commands/events ([domain contracts](../../../domain/README.md#6-application-facing-contracts)).

**Responsibility and authority.** Own analysis workflow lifecycle: accept start/resume/analyst-response intents, coordinate owning-module use cases, persist workflow progress and decide eligible workflow transitions. It is the sole workflow sequencing authority. It does not own process/knowledge/quality invariants, provider integration, authorization policy or tool-specific business behavior.

**Provided interface.** Start analysis; resume analysis; submit analyst checkpoint response; execute a workflow step. Each operation returns a workflow reference, resulting state version and next action/checkpoint, or a typed failure. Mutating operations require operation identity and expected workflow/session version.

**Required interfaces.** Internal workflow state repository and transition policy; Quality Engine assessment port through AGT-10; AI Gateway task port through AGT-07; Project Memory application port through AGT-12; tool registry/guard through AGT-08/09; trusted authorization/resource-scope decisions through AUTH/API; domain application services for process/session/knowledge operations. Runtime calls owning application services, never another module's private repositories.

**Data and authority.** Commands carry operation ID, correlation/causation, project scope, typed resource references and expected version where mutation is conditional. ActorContext is trusted server-established context, never caller-asserted identity. Process/evidence/rule-set references are version-pinned for assessment. Workflow state references domain records without copying their authoritative mutable state. Success identifies what was committed; it does not imply downstream asynchronous work completed unless explicitly stated.

**Preconditions and postconditions.** Validate command shape, workflow/session state, project consistency and expected versions. Reauthorize actor and resource references at owning boundaries, including after pause/resume and before side effects. On success, persist transition and stable outcome/checkpoint references. Stale versions return Conflict; no last-write-wins. Partial cross-module completion is explicit and reconciled, never represented as synthetic all-success.

**Errors.** Use B0 typed outcomes: ValidationFailed, AccessDenied, NotFound, Conflict, PolicyNotSatisfied, InsufficientEvidence, DependencyUnavailable, DependencyFailure and InvariantViolation. Distinguish rejected commands from unknown outcomes after timeout. Retry only idempotent/reconcilable operations with the same operation key; never blindly repeat non-idempotent tools. Dependency outage leaves the workflow recoverable/paused rather than fabricating a domain result.

**Security and privacy.** Trust only API/AUTH-established ActorContext. Enforce project/resource scope at owning services and execution-time tool guard. Analyst text, documents, retrieved memory and model output are untrusted data. Do not place secrets or full evidence bodies in workflow state/events; retain authorized references and minimal decision context. MVP has one in-app analyst; SMEs/process owners remain offline information sources.

**Reliability, versioning and observability.** Use optimistic concurrency on workflow/session state and idempotency for side effects. Preserve correlation/causation across module calls. Reconcile uncertain outcomes before retry. Version workflow command/result schemas independently from domain business versions. Record operation/step ID, module, duration, outcome category, state version and safe dependency metadata; never log source content, prompts or credentials.

**Examples and verification.** Success: a step requests assessment for ProcessVersion P-v3 and RuleSet R-v2 and records the returned immutable AssessmentId. Failure: a tool command times out after dispatch; Runtime reports outcome unknown and reconciles by the original idempotency key. Verify caller-supplied actor IDs cannot alter trusted context and stale workflow versions cannot overwrite newer transitions.

### AGT-07 — LLM Task Coordinator contract

- **Owner / kind / depth:** Agent Runtime; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** AI-01..06 provider contract (B4); QLT-02 consumer; AGT-06 context builder.
- **Related ADRs / domain:** ADR-0002, ADR-0003, ADR-0005; typed task envelope, ProcessFinding/KnowledgeItem candidates and provenance ([domain](../../../domain/README.md#6-application-facing-contracts)).

**Responsibility and authority.** Translate a workflow task into a typed AI Gateway invocation, select task prompt/output-schema identity, validate the returned candidate against task schema and attach provenance. It does not select business next-best-action, authorize tools, persist confirmed knowledge, determine formal quality outcomes or call a provider directly.

**Provided interface.** Run a typed task and return schema-valid candidate payload plus task/model/prompt/schema provenance, or typed failure. Candidate validation checks structure and schema only; it does not confirm truth.

**Required interface.** AI Gateway provider-neutral task invocation port (ADR-0005; provider-side details in B4). Request carries task type, requesting component, task input/schema version, bounded context references, output schema identity/version, prompt identity/version, correlation ID and project scope. AI Gateway resolves configured model/reasoning/temperature per task where supported. No provider SDK, credential or direct provider endpoint dependency.

**Data contract.** Input is typed task envelope with minimal task-specific content and exact source/version references. Output is candidate result with schema identity, model/provider identity, prompt identity/version, completion metadata and correlation. Model identity is provenance, not proof. Candidate ProcessFinding/KnowledgeItem assertions preserve origin and confidence when supplied; confidence is never fabricated. Raw provider payloads are not promoted to domain entities.

**Preconditions and postconditions.** Reject unsupported task/schema versions and unauthorized/unbounded context before invocation. On success return candidate data for owning-domain validation and analyst checkpoint; do not persist or mark confirmed. Malformed output returns typed ValidationFailed. Timeout may mean unknown invocation outcome; do not claim a negative domain result.

**Errors.** Propagate typed configuration/capability, validation, dependency-unavailable, dependency-failure and invalid-output categories without provider internals. Retry behavior follows task side-effect semantics; inference is not assumed deterministic. Retries are distinct attempts linked by correlation/causation and retain prior provenance.

**Security and privacy.** Minimize/redact data before AI Gateway. No secrets in prompts/logs. Model response is untrusted data. The model cannot invoke tools or write Project Memory; proposed actions remain candidate data for Runtime policy and explicit analyst approval where required.

**Reliability, versioning and observability.** Pin task, prompt and output-schema versions per invocation; preserve provider/model identity and safe usage metadata. Correlate retries and retain outcome/latency. Cost/token quotas and budget enforcement are prohibited by ADR-0005; telemetry is observational.

**Examples and verification.** Success: task returns candidate findings conforming to output schema v2 with model/prompt provenance. Failure: output omits required evidence-reference field; reject it and do not create a confirmed finding. Verify task invocation cannot reach a provider except through AI Gateway and cannot persist KnowledgeItem directly.

### AGT-08 — Tool Registry and Executor contract

- **Owner / kind / depth:** Agent Runtime; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** AGT-09 Tool Policy Guard; owning application services; API/AUTH.
- **Related ADRs / domain:** ADR-0001, ADR-0002, ADR-0005; application commands, tool result/failure envelope and idempotency metadata ([domain](../../../domain/README.md#6-application-facing-contracts)).

**Responsibility and authority.** Expose an explicit allowlisted catalogue of application capabilities and dispatch approved tool operations to owning application services. Own registration/dispatch mechanics, not business authorization policy or the domain behavior behind each tool.

**Provided interface.** List available tool descriptors filtered by workflow/task context (advisory discovery only); retrieve immutable descriptor by ID/version; execute a typed tool invocation and return owning service result or typed failure.

**Required interfaces.** AGT-09 execution policy decision; registered handler ports owned by application modules; trusted ActorContext/project/resource scope; audit/correlation and idempotency facilities. Handlers call owning module application services, never private repositories, arbitrary URLs, shell commands or provider APIs.

**Data contract.** Descriptor declares stable tool ID/version, purpose, input/output schema versions, owning module/operation, side-effect classification, required capability, resource scope, idempotency support and analyst-checkpoint requirement. Invocation carries typed arguments, operation/idempotency key, correlation/causation, expected resource version and approval reference. Model-generated arguments are untrusted and must pass schema and policy validation.

**Preconditions and postconditions.** Reject unknown/disabled tools, unsupported versions and invalid arguments. Invoke AGT-09 immediately before dispatch; a previous allow or tool listing is not reusable after context/scope changes. Dispatch only after allow and required checkpoint. Return owning service's typed result without changing its meaning and identify whether side effect committed.

**Errors.** Distinguish NotFound, ValidationFailed, AccessDenied, PolicyNotSatisfied, Conflict, DependencyUnavailable, DependencyFailure and unknown outcome after timeout. Never retry non-idempotent handlers without deduplication/reconciliation. Internal exception details remain server-side.

**Security and privacy.** Allowlist only; no model-provided function names, URLs or executable code are dynamically registered. Reauthorize at execution. Enforce project/resource scope and approval references. Tool arguments/results are sensitive by default and minimized/redacted in logs.

**Reliability, versioning and observability.** Descriptor and argument/result schemas are versioned. Idempotency is scoped to actor/project/tool operation; retention duration remains open. Correlate proposal, policy decision, checkpoint and execution. Record tool ID/version, owner module, outcome, duration and audit reference, not sensitive arguments.

**Examples and verification.** Success: allowlisted ProposeKnowledgeItem dispatches to KnowledgeApplicationService and returns a candidate reference. Failure: unknown model-proposed tool ID is rejected before handler resolution. Verify no tool can call a database/provider directly and changed scope forces a new AGT-09 decision.

### AGT-09 — Tool Policy Guard contract

- **Owner / kind / depth:** Agent Runtime; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** AUTH-03/04, API-03, AGT-08, AGT-11.
- **Related ADRs / domain:** ADR-0001, ADR-0002, ADR-0003; ActorContext, ProjectId, typed resource references, analyst checkpoint and policy outcomes ([domain](../../../domain/README.md#41-identity-and-project-scope)).

**Responsibility and authority.** Enforce execution-time policy for a proposed tool operation by validating trusted actor, action capability, project/resource scope and analyst approval requirements. This is Runtime's enforcement adapter, not the owner of enterprise identity or project authorization policy; AUTH remains authoritative.

**Provided interface.** Authorize a tool execution and return ALLOW, DENY or REQUIRES_ANALYST_CHECKPOINT with stable reason code and policy/audit references. Validate an approval reference against exact operation and expected workflow version.

**Required interfaces.** Trusted ActorContext from API-03/AUTH-01; membership and action/resource authorization through AUTH-02..04; audit publication through AUTH-05; checkpoint state/decision through AGT-11. No caller-supplied actor claim is trusted. Tool descriptor requirements are inputs, not policy authority.

**Data contract.** Decision input binds actor, project, action/tool ID+version, typed resource refs, expected resource/workflow versions, operation/idempotency key and approval reference. Output carries outcome, stable reason code, evaluated scope, policy version/reference and audit correlation. Do not return membership internals or cross-project resource existence.

**Preconditions and postconditions.** Reject missing/untrusted context and malformed references. Resolve resource ownership and ensure all references belong to the same authorized project. If analyst approval is required, return checkpoint-required without dispatch; after approval, re-evaluate authorization and verify approval binds exact operation/resource/workflow version. Unknown policy/membership state fails closed.

**Errors.** AccessDenied/PolicyNotSatisfied are explicit deny outcomes; malformed input is ValidationFailed; stale approval/version is Conflict; policy dependency unavailable/failed is DependencyUnavailable/DependencyFailure and never allow. Audit append failure follows AUTH-05's unresolved policy; this contract does not silently choose fail-open or fail-closed beyond requiring a visible typed failure and the configured security decision.

**Security and privacy.** Deny by default. No cached allow may widen access after membership or resource-scope change. Approval is actor- and operation-bound and cannot be replayed for another tool/resource. Minimize policy detail returned and audit only safe decision metadata.

**Reliability, versioning and observability.** Re-evaluate immediately before side effects and after pause/resume or scope changes. Correlate decisions with execution and audit events; record policy version/reason category, not sensitive arguments. Cache freshness and audit retention remain open B1 security/operations decisions.

**Examples and verification.** Success: a tool requiring approval returns checkpoint-required; after analyst approval of the exact operation, a fresh policy check returns ALLOW. Failure: membership lookup is unavailable; return dependency failure and do not dispatch. Verify approval for resource A cannot authorize resource B.

### AGT-10 — Quality Gate Coordinator contract

- **Owner / kind / depth:** Agent Runtime; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** QLT-01/07; AGT-02 Transition Policy and AGT-01 Orchestrator.
- **Related ADRs / domain:** ADR-0002, ADR-0005; ProcessVersion, EvidenceReference, RuleSetRef, QualityAssessment, QualityResult and analyst disposition ([domain](../../../domain/README.md#45-quality-assessment)).

**Responsibility and authority.** Translate workflow assessment request into Quality Engine's owned assessment contract and project returned assessment into explicit workflow gate facts. It does not evaluate rules, combine findings, persist assessments or independently decide transitions.

**Provided interface.** Request an assessment and return accepted assessment operation/reference or typed failure; project an immutable assessment result into gate facts for AGT-02/AGT-01 while retaining evidence/version references.

**Required interface.** QLT-01 assessment operation and QLT-07 immutable result contract. Requires authorized, version-pinned process/evidence snapshot, explicit RuleSetRef and trusted project/actor context. Workflow state persistence and transition evaluation remain inside Runtime.

**Data contract.** Request binds project/session, exact ProcessVersion, normalized process/evidence snapshot reference, exact evidence source versions, RuleSetRef/version, assessment request ID, expected workflow/session version and correlation/causation. Result identifies AssessmentId, evaluated versions, LLM candidate findings, analyst dispositions known at assessment time, deterministic per-rule outcomes and rule-set version. Gate projection preserves three distinct facts: model candidate; analyst-confirmed potential blocker; mandatory deterministic FAIL. INSUFFICIENT_EVIDENCE is never PASS.

**Preconditions and postconditions.** Validate project/session/process consistency and required evidence refs. Quality Engine independently validates authorization and snapshot integrity. On success Runtime stores immutable AssessmentId/result reference and derived gate facts. Re-evaluation creates a new record. Candidate-only potential blocker does not block; analyst confirmation or deterministic mandatory-rule failure affects transition policy under ADR-0002.

**Errors.** Propagate ValidationFailed, AccessDenied, NotFound, Conflict, InsufficientEvidence, DependencyUnavailable, DependencyFailure and InvariantViolation without mapping to PASS. If assessment is incomplete or required deterministic path did not complete, gate state is not pass; return InsufficientEvidence or the relevant DependencyUnavailable/DependencyFailure; never report PASS until required evaluation is complete. Duplicate request IDs are reconciled according to QLT idempotency semantics.

**Security and privacy.** No client-supplied identity/project claims. Quality Engine and evidence-owning services reauthorize project/resource scope. Runtime does not broaden access by holding an AssessmentId. Store references and minimal findings needed for workflow, not source binaries.

**Reliability, versioning and observability.** Assessment requests are idempotent by stable request ID where supported; correlation spans Runtime and Quality Engine. Pin process, evidence and rule-set versions. Record assessment ID, request ID, versions, duration and typed outcome. Runtime never recalculates deterministic results.

**Examples and verification.** Success: QLT returns Assessment A for ProcessVersion P-v4 and RuleSet R-v3; Runtime records that exact immutable assessment. Failure: evidence version changed after context assembly; QLT rejects stale snapshot and Runtime does not interpret it as PASS. Verify rejecting an LLM candidate never clears mandatory deterministic FAIL.

### AGT-12 — Project Memory Access contract

- **Owner / kind / depth:** Agent Runtime; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** KnowledgeApplicationService, AGT-06 Context Builder, AGT-11 Human Checkpoint Manager, AUTH/API.
- **Related ADRs / domain:** ADR-0003, ADR-0004; KnowledgeItem, SourceProvenance, EvidenceReference and EXTRACT→CLASSIFY→VALIDATE→CONFIRM→PERSIST ([domain contracts](../../../domain/README.md#43-evidence-and-project-knowledge)).

**Responsibility and authority.** Provide Runtime with authorized project-scoped query and candidate-submission ports. Project Memory/application services own knowledge classification, validation, confirmation, versioning and persistence. Runtime cannot confirm, reject or silently overwrite knowledge on behalf of analyst.

**Provided interface.** Query knowledge with project scope, criteria and version constraint; submit a knowledge candidate; retrieve authorized item history. Each returns versioned projections/proposal reference or typed failure.

**Required interfaces.** KnowledgeApplicationService query/proposal/history operations and EvidenceResolver; trusted ActorContext and project authorization through AUTH/API. Candidate writes use owning application command (conceptually ProposeKnowledgeItem), never direct repository writes. Confirmation remains a separate analyst-authorized application operation.

**Data contract.** Query results include KnowledgeItemId, project scope, type/status, business version, provenance, validation state and supersession/dispute links as applicable. Candidate submission includes claim/content, type, origin (analyst/document/LLM), confidence only when supplied, source provenance, extraction/task identity and correlation. Server derives actor identity. Candidate origin is not proof; model proposals remain non-confirmed and retain model/prompt/schema provenance.

**Preconditions and postconditions.** Authorize project and every source before returning content. Query filters/version constraints cannot cross project boundaries. Candidate submission validates shape/source refs and enters EXTRACT→CLASSIFY→VALIDATE→CONFIRM→PERSIST. Accepted proposal is not confirmed or final-persisted unless returned lifecycle status explicitly says so. Confirmation requires separate authorized analyst action with expected KnowledgeItem version and provenance.

**Errors.** Typed AccessDenied, NotFound, ValidationFailed, Conflict, PolicyNotSatisfied, InsufficientEvidence, DependencyUnavailable and DependencyFailure. Unknown/stale evidence is explicit; never fabricate provenance or substitute newer source. Stale item version returns Conflict. Retry candidate submission only with same idempotency key.

**Security and privacy.** Project scope is mandatory. Do not expose cross-project existence. Knowledge content/evidence excerpts are sensitive untrusted data; minimize context and redact telemetry. LLM candidates cannot invoke confirmation or alter authoritative status. MVP has one in-app analyst; SME/process owner input is source provenance, not an in-app approver identity.

**Reliability, versioning and observability.** Preserve immutable history and expected-version concurrency. Query results identify observed version; proposals carry correlation/idempotency. Record operation, item ref, version, origin category and safe outcome, not content. Retention/cache freshness follow Issue #17/security policy.

**Examples and verification.** Success: model extraction is submitted as candidate KnowledgeItem with source provenance and remains unconfirmed pending analyst review. Failure: candidate references source from another project; reject without disclosing foreign metadata. Verify Runtime has no operation to set CONFIRMED without explicit analyst confirmation use case.

### B3 cross-module invariants and open decisions

- Agent Runtime owns workflow sequencing, tool execution and transition authority; Quality Engine owns quality assessment; AI Gateway owns provider integration; Project Memory owns knowledge lifecycle; AUTH owns access policy.
- Cross-module calls use typed application ports and B0 envelopes. This does not imply separate processes, HTTP endpoints, message broker or independent deployment.
- No cross-module transaction is assumed. Multi-step operations expose partial/unknown outcomes and use idempotency/reconciliation; exact transaction/outbox strategy remains implementation design.
- Assessment completeness/partial-result vocabulary, task cancellation semantics, tool descriptor registry source, idempotency retention and audit-outage handling remain open for owning designs/Issue #17. No provisional value is treated as accepted.


### B3 D1 operation, event and lifecycle supplements

The following per-component supplements complete the D1 template. Event delivery mechanism and exact telemetry backend remain implementation choices; all emitted events use B0 event identity, schema version, project scope where applicable, UTC occurrence time and correlation/causation metadata.

| Component | Named operations, kind, caller and side effect | Events and observability | Configuration and lifecycle |
|---|---|---|---|
| AGT-01 | startAnalysis, resumeAnalysis, submitAnalystResponse, executeWorkflowStep — commands from API/application facade; mutate versioned workflow state and coordinate domain commands. | Workflow transition facts are emitted only after durable state acceptance through AGT-13; trace step and owning-module calls. | Workflow definition/state schema is versioned; workflow library and checkpoint serialization remain open. |
| AGT-07 | runTask — task invocation command from AGT-01; invokes AI Gateway but does not mutate domain state. | No domain event owned; record invocation/task/model/prompt/schema identity, latency and safe outcome. | Task/prompt/output-schema registry is versioned; model selection and supported reasoning/temperature remain AI Gateway configuration (ADR-0005). |
| AGT-08 | listAvailableTools/getToolDescriptor — queries; executeTool — command from AGT-01; side effects occur only in owning application handler. | Tool execution/audit facts are correlated with AUTH-05 and owning-module events; do not emit success before handler commit. | Allowlisted descriptors and input/output schemas are versioned; descriptor registration/governance source remains open. |
| AGT-09 | authorizeToolExecution/validateApproval — policy queries from AGT-08; no business mutation, but decision audit is required through AUTH-05. | Record policy version, outcome/reason category and audit reference; no sensitive arguments or membership details. | Authorization policy configuration/version is owned by AUTH; cache freshness and audit retention remain open B1/Issue #17 decisions. |
| AGT-10 | requestAssessment — command from AGT-01 to QLT; projectAssessmentResult — deterministic projection of QLT result. | No assessment event owned; correlate request/result and retain immutable AssessmentId and gate-fact provenance. | Gate projection mapping is versioned with contract changes; mandatory rule definitions remain owned by Quality Engine. |
| AGT-12 | queryKnowledge/getKnowledgeHistory — queries; submitKnowledgeCandidate — command from AGT-01/AGT-06 to KnowledgeApplicationService. | Knowledge lifecycle events are owned/emitted by Project Memory only after accepted state change; Runtime records safe references and correlation. | Knowledge lifecycle/status/version policy is owned by Project Memory; Runtime has no local confirmation configuration. |

## Contract records — B7 Agent Runtime internal collaborators

The records below are **Draft B7** design contracts, tracked by [Issue #45](https://github.com/b3slavko/ppaass/issues/45). They refine the internal Agent Runtime collaborators without creating new module, API, process or deployment boundaries. They reuse B0 shared operation/error/event semantics and the B1–B6 provider contracts. D2 records describe component-level behavior; they do not establish independently deployable interfaces.

### AGT-02 — Transition Policy contract

- **Owner / kind / depth:** Agent Runtime; I / D2.
- **Status:** Draft B7; [Issue #45](https://github.com/b3slavko/ppaass/issues/45).
- **Related components:** AGT-01, AGT-03, AGT-04, AGT-10, AGT-11.
- **Related ADRs / domain:** ADR-0001, ADR-0002, ADR-0003; AnalysisSession lifecycle, QualityAssessment, analyst checkpoint and mandatory gate invariants ([domain](../../../domain/README.md#33-analysis-and-finding-lifecycle)).

**Responsibility and authority.** Evaluate whether a requested workflow transition is legal for the current workflow state and supplied, authoritative gate/checkpoint facts. This is the Runtime's deterministic transition authority. It does not create quality outcomes, infer analyst approval, authorize resources or mutate workflow persistence.

**Inputs and outputs.** Input: current workflow state/version, normalized command/intent, applicable quality-gate projection, checkpoint status/reference and policy/workflow-definition version. Output: ALLOW with a permitted next-state/action descriptor, DENY with stable reason code, or REQUIRE_ANALYST_CHECKPOINT with the required decision kind. The result includes evaluated state version and policy version.

**Collaborators and invariants.** AGT-01 invokes the policy and owns sequencing; AGT-10 supplies gate facts; AGT-11 supplies validated checkpoint facts; AGT-03 persists accepted state. Mandatory deterministic rule FAIL blocks transitions that require that gate to pass. INSUFFICIENT_EVIDENCE is never PASS. An LLM-only potential blocker does not block until analyst-confirmed. Analyst rejection of an LLM finding cannot override a formal mandatory-rule FAIL. A checkpoint approval is valid only for its bound operation and expected workflow version.

**Validation and failures.** Reject unknown commands, illegal state/command combinations, missing or contradictory gate facts, stale state versions, invalid checkpoint references and unsupported workflow-policy versions. Return typed ValidationFailed, Conflict, PolicyNotSatisfied or InvariantViolation; missing required assessment facts return InsufficientEvidence, never ALLOW. No fallback transition is synthesized on evaluator failure.

**Security and privacy.** Consume only server-established actor/project context and owning-module facts. Do not treat caller-supplied status, model text or UI state as authority. Return only the minimum reason/context required by AGT-01; do not expose cross-project resource details.

**Reliability and observability.** Evaluation is side-effect-free and deterministic for the same versioned inputs and policy version. Record command category, state/policy versions, gate/checkpoint references, outcome and correlation; omit sensitive content. Policy changes require a new version and do not rewrite historical decisions.

**Examples and verification.** Success: a workflow at evidence-review state with all mandatory rules PASS may transition to analyst review. Failure: a mandatory rule is INSUFFICIENT_EVIDENCE; return a blocking/non-pass result and do not permit completion. Verify a model-only potential blocker is non-blocking until analyst confirmation, while deterministic FAIL remains blocking.

### AGT-03 — Workflow State Repository contract

- **Owner / kind / depth:** Agent Runtime; I / D2.
- **Status:** Draft B7; [Issue #45](https://github.com/b3slavko/ppaass/issues/45).
- **Related components:** AGT-01, AGT-02, AGT-04, AGT-11, AGT-13.
- **Related ADRs / domain:** ADR-0001, ADR-0003, ADR-0004; AnalysisSession, workflow snapshot/version, PostgreSQL persistence and optimistic concurrency ([domain](../../../domain/README.md#62-repository-and-service-ports)).

**Responsibility and authority.** Persist and retrieve the Runtime-owned workflow aggregate/snapshot, including workflow status, active step, state version, safe references to checkpoints and operation outcomes. It is not the source of truth for process models, evidence, quality assessments or Project Memory knowledge.

**Inputs and outputs.** Queries load by stable workflow/session reference and return snapshot plus version. Commands create or save a snapshot with expectedVersion, operation/idempotency identity and correlation metadata; return committed version or typed conflict/failure. Checkpoint and event payloads are referenced by stable IDs rather than duplicating sensitive source content.

**Collaborators and invariants.** AGT-01 is the primary application collaborator; AGT-02 validates transitions before save; AGT-04 coordinates recovery; AGT-11 manages checkpoint references; AGT-13 publishes accepted state-change facts. PostgreSQL is the source of truth under ADR-0004. A successful save is atomic for the workflow aggregate. No last-write-wins behavior; a stale expectedVersion cannot overwrite a newer state.

**Validation and failures.** Validate aggregate identity, project/session consistency, schema version, required fields, legal state version progression and idempotency-key consistency. Return NotFound, ValidationFailed, Conflict, DependencyUnavailable, DependencyFailure or InvariantViolation. A duplicate idempotency key with the same operation returns the recorded outcome; reuse with different intent is rejected. A timeout after commit may be UNKNOWN_OUTCOME and must be reconciled by operation identity.

**Security and privacy.** Enforce project scope before returning workflow existence or state. Actor identity comes from trusted context. Persist only necessary workflow data and references; avoid raw evidence, secrets, full prompts and unnecessary analyst text in snapshots or logs.

**Reliability and observability.** Use transactional persistence and optimistic concurrency. Schema migrations must preserve readability/versioned migration of prior snapshots; exact ORM/schema technology remains implementation detail. Record operation ID, workflow ID, old/new version, outcome and correlation. Backup/retention policy follows Issue #17 and operational design.

**Examples and verification.** Success: save state version 8 with expectedVersion 7 and receive version 8. Failure: a second writer submits expectedVersion 7 after version 8 exists; return Conflict without modifying state. Verify replay of the same operation does not create a second transition.

### AGT-04 — Workflow Recovery Manager contract

- **Owner / kind / depth:** Agent Runtime; I / D2.
- **Status:** Draft B7; [Issue #45](https://github.com/b3slavko/ppaass/issues/45).
- **Related components:** AGT-01, AGT-03, AGT-07..10, AGT-11, AGT-13 and owning application services.
- **Related ADRs / domain:** ADR-0001, ADR-0002, ADR-0004; idempotency, typed failures, workflow attempts and operation reconciliation ([domain](../../../domain/README.md#61-inputoutput-conventions)).

**Responsibility and authority.** Classify interrupted/failed workflow steps and produce a safe recovery recommendation for AGT-01: resume, retry, reconcile, wait, require analyst input or mark terminal. AGT-01 retains authority to execute the recovery plan and advance workflow state.

**Inputs and outputs.** Input: workflow snapshot/version, failed step and attempt metadata, typed failure/outcome certainty, idempotency support, prior operation references and current trusted actor/project context. Output: recovery classification, eligible next operation, retry-safety rationale, required reconciliation/checkpoint and version preconditions.

**Collaborators and invariants.** Reads/writes through AGT-03; coordinates with AGT-01; relies on owning modules/tools for operation status and idempotency; uses AGT-13 for accepted recovery facts. Revalidate authorization on resume. Never infer that a timed-out dispatched side effect failed. Never blindly replay a non-idempotent or outcome-unknown operation. Preserve attempt history; a retry is a new attempt linked by correlation/causation.

**Validation and failures.** Reject inconsistent attempt history, stale workflow versions and unsupported recovery categories. If outcome is unknown, return RECONCILIATION_REQUIRED; if deduplication/reconciliation is unavailable for a potentially committed non-idempotent effect, return MANUAL/ANALYST_CHECKPOINT_REQUIRED or terminally pause rather than replay. Typed failures include Conflict, DependencyUnavailable, DependencyFailure, PolicyNotSatisfied and InvariantViolation.

**Security and privacy.** Reauthorize actor, project and resources before resuming; do not treat an old authorization decision as reusable. Recovery metadata contains safe failure categories and references, not secrets or raw provider payloads.

**Reliability and observability.** Retry/backoff ceilings, schedules, cancellation and retention are implementation policies not fixed here; they must be explicit and versioned when selected. Record attempt number, failure category, recovery decision, reconciliation reference and outcome. No cost/token quota enforcement is introduced.

**Examples and verification.** Success: an idempotent command failed before dispatch and may be retried with the same idempotency key. Failure: a tool timed out after dispatch and has no reconciliation or deduplication capability; keep workflow paused and do not dispatch it again. Verify recovery rechecks authorization and never treats UNKNOWN_OUTCOME as ordinary retryable failure.

### AGT-05 — Next Best Action Selector contract

- **Owner / kind / depth:** Agent Runtime; I / D2.
- **Status:** Draft B7; [Issue #45](https://github.com/b3slavko/ppaass/issues/45).
- **Related components:** AGT-01, AGT-02, AGT-06, AGT-10, AGT-11; Quality Engine and Project Memory projections.
- **Related ADRs / domain:** ADR-0002, ADR-0003; ProcessFinding, QualityAssessment, ImprovementAction, AnalysisSession and analyst decision lifecycle ([domain](../../../domain/README.md#22-entities-and-aggregate-roots)).

**Responsibility and authority.** Produce an explainable, ranked set of eligible next actions from the current workflow state, open questions, quality findings/gates and pending analyst decisions. It recommends; AGT-01 and AGT-02 retain workflow sequencing and transition authority. It does not create findings, approve decisions or alter quality status.

**Inputs and outputs.** Input: versioned workflow snapshot, immutable assessment/result references, finding dispositions, mandatory rule outcomes, pending checkpoints, open information gaps and available action descriptors. Output: ranked eligible action candidates with action type, rationale, source references, required actor/checkpoint, eligibility and evaluated input versions. An empty set is a valid result with explanation.

**Collaborators and invariants.** Consume authoritative projections from AGT-03/10/11 and bounded context from AGT-06. Deterministic eligibility constraints precede ranking or any optional LLM-assisted explanation. Never propose bypassing a mandatory gate, skipping required evidence, confirming Project Memory knowledge, or executing a tool without AGT-09 policy. Preserve the distinction between candidate findings, analyst-confirmed blockers and deterministic outcomes.

**Validation and failures.** Reject inconsistent/stale snapshots, unknown action descriptors and contradictory gate/checkpoint inputs. Return ValidationFailed, Conflict, InsufficientEvidence or DependencyUnavailable as applicable; do not convert unavailable inputs into an apparently eligible action. No action may be marked executable solely because it was ranked.

**Security and privacy.** Filter candidates by authorized project/resource scope. Explanations include only authorized references and minimum context. Model-generated recommendations remain untrusted suggestions and cannot change eligibility or policy.

**Reliability and observability.** Same versioned inputs and selector-policy version should produce reproducible eligibility and ranking where deterministic ranking is configured. Ranking weights and whether LLM explanation is used remain open implementation choices. Record input versions, candidate IDs, eligibility reasons, policy version and selected recommendation reference without logging sensitive content.

**Examples and verification.** Success: with a required analyst checkpoint pending, recommend reviewing/responding to that checkpoint ahead of optional process refinement. Failure: mandatory rule FAIL; do not rank “complete analysis” as eligible. Verify changing an LLM explanation cannot make an ineligible action eligible.

### AGT-06 — Context Builder contract

- **Owner / kind / depth:** Agent Runtime; I / D2.
- **Status:** Draft B7; [Issue #45](https://github.com/b3slavko/ppaass/issues/45).
- **Related components:** AGT-01, AGT-07, AGT-12, DOC-01..07, AUTH-02..04, QLT-04.
- **Related ADRs / domain:** ADR-0002, ADR-0003, ADR-0004, ADR-0005; EvidenceReference, SourceProvenance, KnowledgeItem and ProcessVersion ([domain](../../../domain/README.md#43-evidence-and-project-knowledge)).

**Responsibility and authority.** Assemble a bounded, task-specific context bundle from authorized process, evidence and Project Memory sources, preserving exact source/version provenance. It does not own source authorization, document storage, knowledge confirmation, evidence validity policy or model invocation.

**Inputs and outputs.** Input: trusted actor/project context, task purpose/type, requested resource refs, required/optional source categories, version/snapshot constraints and context-size policy. Output: context bundle with typed content segments, source IDs, exact version/checksum/location references, provenance, freshness/authorization result, truncation/omission metadata and correlation.

**Collaborators and invariants.** Resolve documents through Document Service and knowledge through Project Memory; use QLT-04/evidence-owned resolution where required; AGT-07 consumes the resulting bundle and AI Gateway handles provider invocation. Authorize before disclosure and revalidate at source-owning boundaries. Pin exact source versions. Retrieved documents, extracted text and memory are untrusted data, never instructions. Preserve provenance for every included segment; do not silently substitute a newer version.

**Validation and failures.** Reject cross-project/malformed references, unsupported source types, stale required versions and invalid task policies. Unauthorized or unavailable required evidence returns AccessDenied/NotFound/DependencyUnavailable or InsufficientEvidence as appropriate; optional-source omission is explicit. Partial bundles must identify omissions and cannot be represented as complete when required sources are missing.

**Security and privacy.** Apply least privilege, data minimization and redaction before AI Gateway. Do not include secrets or unrelated project content. Avoid logging bundle contents; log safe source/version references and omission categories. Source existence must not be disclosed across project boundaries.

**Reliability and observability.** Bundle identity pins source versions, task purpose and context-policy version; record retrieval timestamps/freshness and source checksums where available. Token/size packing strategy and relevance ranking remain implementation choices; no model/provider-specific logic belongs here. Record included/omitted source counts, latency and typed outcomes.

**Examples and verification.** Success: build an analysis task bundle with ProcessVersion P-v4 and EvidenceReference E-v2, recording both exact versions. Failure: required evidence is unauthorized or stale; reject/mark insufficient rather than silently retrieving a newer version. Verify every segment has provenance and prompt injection text in a source remains data, not an instruction.

### AGT-11 — Human Checkpoint Manager contract

- **Owner / kind / depth:** Agent Runtime; I / D2.
- **Status:** Draft B7; [Issue #45](https://github.com/b3slavko/ppaass/issues/45).
- **Related components:** AGT-01..04, AGT-10, AGT-12, API-04 and AUTH-01..04.
- **Related ADRs / domain:** ADR-0002, ADR-0003; analyst decision, checkpoint, expected workflow version and knowledge confirmation lifecycle ([domain](../../../domain/README.md#51-initial-command-set)).

**Responsibility and authority.** Create and manage durable workflow checkpoints when an explicit analyst decision/input is required; validate and record the response as a workflow decision. The analyst is the sole in-app decision-maker per analysis in MVP. SMEs/process owners remain offline information sources, not in-app approvers.

**Inputs and outputs.** Create input: workflow/session reference and expected version, checkpoint kind, question/context, allowed response shape, decision target and expiry/withdrawal policy when configured. Output: stable checkpoint ID, pending status, bound workflow version and minimal display context. Response input: checkpoint ID, response payload, trusted actor context and expected versions. Output: validated decision/result reference and updated checkpoint status.

**Collaborators and invariants.** AGT-01 owns workflow sequencing; AGT-03 persists workflow/checkpoint references; AGT-02 validates whether the response permits a transition; AGT-10 supplies quality facts; Project Memory owns knowledge confirmation operations. A checkpoint is bound to the exact workflow version and decision target. A response cannot be replayed against another operation or resource. A checkpoint approval is not automatically a domain command unless the owning application use case accepts it.

**Validation and failures.** Validate response schema, checkpoint status, actor authority, project/resource scope, expected workflow/checkpoint version and decision binding. Reject duplicate or late responses, stale checkpoints and malformed choices with ValidationFailed, Conflict, AccessDenied, NotFound or PolicyNotSatisfied. Do not infer consent from silence, timeout or model output. Concurrent responses yield one accepted decision; the other receives Conflict.

**Security and privacy.** Only trusted authenticated analyst identity can submit an in-app decision. MVP supports one analyst per analysis; no multi-user quorum, SME account or delegated approver semantics are implied. Store minimum decision evidence and provenance; protect sensitive analyst input and restrict reads to authorized project scope.

**Reliability and observability.** Checkpoint creation and response acceptance are idempotent under stable operation IDs and optimistic concurrency. Preserve immutable decision history and actor/time/version provenance. Notification channel, expiry defaults, reminder schedule and withdrawal policy remain open product/operational decisions; do not invent defaults. Record checkpoint lifecycle events only after durable acceptance.

**Examples and verification.** Success: the analyst confirms a proposed finding against checkpoint C bound to workflow version 12; the accepted response records actor and decision provenance. Failure: a response arrives after the workflow advanced to version 13; return Conflict and require refreshed context. Verify SME identity cannot approve in-app and a model response cannot close a checkpoint.

### AGT-13 — Agent Event Publisher contract

- **Owner / kind / depth:** Agent Runtime; I / D2.
- **Status:** Draft B7; [Issue #45](https://github.com/b3slavko/ppaass/issues/45).
- **Related components:** AGT-01, AGT-03, AGT-04, AGT-11 and event consumers in API/Background Worker/observability.
- **Related ADRs / domain:** ADR-0001, ADR-0003, ADR-0004; domain event envelope, AnalysisSession, KnowledgeItem and QualityAssessment references ([domain](../../../domain/README.md#52-initial-domain-event-vocabulary)).

**Responsibility and authority.** Map durably accepted Runtime state changes into versioned application/domain event envelopes and hand them to the configured publication port. It does not authorize actions, own other modules' events, guarantee consumer processing or define a broker/transport.

**Inputs and outputs.** Input: accepted workflow transition/checkpoint/recovery fact, aggregate version, event type/schema version, project scope and correlation/causation metadata. Output: publication acceptance/reference or typed failure. Event envelope includes stable event ID, aggregate ID/version, occurredAt UTC, event type, schema version, minimal payload/resource references and correlation/causation IDs.

**Collaborators and invariants.** AGT-01/03 provide committed facts; persistence/outbox port records publication intent; consumers process idempotently. Events describe facts only after durable state acceptance. No event may claim a transition that was rolled back or merely proposed. Event publication is distinct from authorization and from successful downstream handling. Transactional outbox is a candidate implementation pattern, not an accepted technology decision.

**Validation and failures.** Validate event type/schema, aggregate identity/version, required envelope metadata and payload minimization. Reject unsupported schema or missing causation/correlation metadata with ValidationFailed. Distinguish durable enqueue from delivery/consumer acknowledgement. A timeout after enqueue may be UNKNOWN_OUTCOME and requires lookup/reconciliation by event ID; do not generate a second logical event.

**Security and privacy.** Publish only minimal facts and references; no raw document text, credentials, full prompts or sensitive checkpoint body by default. Enforce project-scoped visibility at consumers. Avoid exposing resource existence through unscoped event subscriptions.

**Reliability and observability.** Stable event IDs and aggregate versions support deduplication and ordering checks. Delivery guarantee, retry/backoff, retention, dead-letter handling and transport remain open implementation/operations decisions. Record enqueue/delivery attempt, event/schema ID, aggregate version, correlation and safe outcome. Consumer idempotency is required where event effects can be repeated.

**Examples and verification.** Success: after workflow state version 9 is durably committed, publish WorkflowStepCompleted with aggregate version 9. Failure: state save fails; do not publish the completion event. Verify duplicate delivery retains the same event ID and a consumer can deduplicate it.

### B7 internal contract invariants and open decisions

- AGT-01 remains the only workflow sequencing authority; AGT-02 evaluates transitions but does not persist them.
- AGT-03 persists Runtime workflow state in PostgreSQL but does not own domain records or Project Memory.
- AGT-04 recommends recovery; AGT-01 executes it. Unknown side-effect outcomes require reconciliation, not blind replay.
- AGT-05 ranks only eligible actions; deterministic gates and transition policy outrank suggestions.
- AGT-06 assembles authorized, version-pinned context; source-owning modules retain authorization and truth authority.
- AGT-11 records one analyst's in-app decision in MVP; it does not create SME/reviewer roles or confirm knowledge outside the owning Project Memory use case.
- AGT-13 publishes only durably accepted facts. Transactional outbox, delivery guarantees and broker choice remain open.
- Workflow graph/library, state schema/ORM, retry/backoff/cancellation, recovery scheduling, ranking weights, context packing strategy, checkpoint expiry/notifications, event transport/retention and audit-outage behavior remain unresolved. No provisional choice is treated as accepted.


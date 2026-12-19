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

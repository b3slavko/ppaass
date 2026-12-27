# Domain Model and Application Contracts

- **Status:** Initial MVP domain baseline
- **Issue:** [#4 — Define core domain model and contracts](https://github.com/b3slavko/ppaass/issues/4)
- **Architecture context:** [Target architecture](../architecture/README.md)
- **Decision context:** ADR-0001 through ADR-0005 in [Architecture Decision Records](../architecture/decisions/README.md) are **Accepted** by the project owner.

This document defines a technology-neutral domain baseline for Process Analysis Coach. It is a design artifact, not a description of implemented software. It deliberately separates business concepts and invariants from persistence, HTTP, workflow-engine and LLM implementation details. Cross-component contract authors should also use the [Shared Contract Vocabulary and Cross-cutting Semantics](../architecture/contracts/shared-vocabulary.md); domain definitions in this document remain authoritative for domain concepts.

> **Knowledge autonomy follow-up:** revised ADR-0003 approves risk-based autonomy for MVP and future configurable full autonomy. The [approved policy contract](../architecture/contracts/knowledge-autopilot-policy.md) (#121) separates operational admission from human confirmation. The existing domain commands and invariants below remain the baseline until the reviewed extension is implemented.

## 1. Domain boundaries

Process Analysis Coach helps an analyst discover, describe, validate and improve a business process. The domain must preserve the distinction between:

- **Process definition:** what the process is understood to be, including activities, roles and relationships.
- **Evidence:** source material supporting or challenging a statement.
- **Project knowledge:** validated facts, working assumptions, hypotheses, decisions and unresolved questions.
- **Analysis work:** a time-bounded collaboration in which an analyst builds or revises a process understanding.
- **Assessment:** a reproducible evaluation against a named set of quality rules.
- **Improvement:** a proposed or agreed change to the process.

Conversation messages, model prompts, embeddings, UI state and provider-specific payloads are not domain authorities. They may help produce candidate information, but domain changes must pass the relevant application and domain contracts.

### 1.1 Bounded responsibilities

| Area | Owns | Does not own |
|---|---|---|
| Project | Project identity, name, description and lifecycle | User authentication and enterprise identity |
| Process | Stable process identity and its versioned definition | Workflow execution state |
| Analysis | Analysis session, findings and analyst decisions made in that session | Durable project-wide knowledge lifecycle |
| Project Memory | Traceable knowledge items and their lifecycle | Raw conversation transcript as truth |
| Quality | Versioned assessment results and rule outcomes | LLM-generated subjective approval |
| Improvement | Proposed improvement actions and their status | Execution in external enterprise systems |
| Evidence | References to source material and provenance metadata | Binary document storage or document parsing |

Authorization and project membership are cross-cutting application policies. They must be checked at application boundaries; a project identifier supplied by a caller is not proof of access.

## 2. Core domain model

### 2.1 Relationship overview

The following is a conceptual relationship view, not a physical database schema.

```mermaid
erDiagram
    PROJECT ||--o{ PROCESS : contains
    PROJECT ||--o{ ANALYSIS_SESSION : scopes
    PROJECT ||--o{ KNOWLEDGE_ITEM : retains
    PROCESS ||--o{ PROCESS_VERSION : versions
    PROCESS_VERSION ||--o{ ACTIVITY : defines
    PROCESS_VERSION ||--o{ PROCESS_ROLE : defines
    ACTIVITY ||--o{ RESPONSIBILITY_ASSIGNMENT : has
    PROCESS_ROLE ||--o{ RESPONSIBILITY_ASSIGNMENT : participates_in
    ANALYSIS_SESSION }o--|| PROCESS_VERSION : analyzes
    ANALYSIS_SESSION ||--o{ PROCESS_FINDING : records
    PROCESS_FINDING ||--o{ IMPROVEMENT_ACTION : motivates
    PROCESS_VERSION ||--o{ QUALITY_ASSESSMENT : assessed_by
    QUALITY_ASSESSMENT ||--o{ QUALITY_RESULT : contains
    KNOWLEDGE_ITEM }o--o{ EVIDENCE_REFERENCE : supported_by
    PROCESS_FINDING }o--o{ EVIDENCE_REFERENCE : supported_by
    QUALITY_RESULT }o--o{ EVIDENCE_REFERENCE : cites
```

The diagram expresses conceptual associations. It does not prescribe join tables, foreign-key names, storage technology or aggregate transaction boundaries.

### 2.2 Entities and aggregate roots

An **aggregate root** is the consistency boundary through which its owned state is changed. References between aggregates use identifiers; callers must not mutate another aggregate's internals.

| Concept | Kind / boundary | Purpose and key attributes |
|---|---|---|
| **Project** | Aggregate root | Root scope for one analysis initiative. `ProjectId`, name, description, lifecycle status, created/updated timestamps. |
| **Process** | Aggregate root | Stable identity of a business process within a project. `ProcessId`, `ProjectId`, name, purpose, lifecycle status, current draft and published version references. |
| **ProcessVersion** | Versioned entity owned by Process | Snapshot of the process definition. `ProcessVersionId`, version number, status, activities, process roles, predecessor reference, creation metadata. |
| **Activity** | Entity owned by ProcessVersion | A step in the process. `ActivityId`, name, description, sequence/ordering information, optional entry/exit conditions and references to role assignments. |
| **ProcessRole** | Entity owned by ProcessVersion | A responsibility role used in the process definition. `ProcessRoleId`, name, description and optional role category. It is not necessarily a named person. |
| **ResponsibilityAssignment** | Value object owned by ProcessVersion | Associates an activity with a process role and, when known, a stakeholder reference. Detailed RACI semantics are not assumed. |
| **StakeholderRef** | Value object | Reference to a person, team or organizational unit relevant to the process. Identity-provider and directory synchronization are out of scope. |
| **AnalysisSession** | Aggregate root | Bounded unit of analysis work. `AnalysisSessionId`, `ProjectId`, target `ProcessVersionId`, lifecycle status, active step reference, timestamps and optimistic version. Detailed workflow transitions belong to Issue #6. |
| **ProcessFinding** | Aggregate root | A discovered process problem, risk, opportunity or information gap. `FindingId`, project/process/version references, kind, description, status, evidence references and origin session. |
| **KnowledgeItem** | Aggregate root | Durable, project-scoped knowledge with type, status, provenance, confidence where meaningful, validation metadata and version/supersession references. |
| **QualityAssessment** | Aggregate root; immutable result | Evaluation of a specific process version against a specific rule-set version. Includes overall outcome, timestamp and a collection of quality results. |
| **QualityResult** | Immutable child of QualityAssessment | Outcome of one rule: rule identifier/version, status, severity, explanation and evidence references. |
| **ImprovementAction** | Aggregate root | A proposed or agreed response to a finding. `ImprovementActionId`, source finding, description, owner reference (optional), priority, status and target dates (optional). |

A ProcessVersion is initially modeled as a versioned entity owned by Process so the process definition can be changed consistently as a unit. If real workloads show large definitions or concurrent editing pressure, it may become an independent aggregate in a later design.

### 2.3 Value objects

Value objects are immutable and compared by their values rather than identity.

| Value object | Meaning / constraint |
|---|---|
| `ProjectId`, `ProcessId`, `ProcessVersionId`, `ActivityId`, `ProcessRoleId`, `AnalysisSessionId`, `FindingId`, `KnowledgeItemId`, `AssessmentId`, `ImprovementActionId` | Strongly typed identifiers; UUID is the proposed wire/storage representation, not a domain dependency. |
| `EvidenceReference` | Source type, stable source identifier, source version or fingerprint where available, location within source (page/section/message/URI fragment), excerpt locator and capture metadata. Avoid copying large source content into the domain record. |
| `StakeholderRef` | Stakeholder identifier plus display label and kind (person, team or organizational unit); label is descriptive, not an authorization credential. |
| `VersionNumber` | Positive, monotonically increasing version within a Process. |
| `RuleSetRef` | Stable rule-set identifier and immutable version. |
| `Confidence` | Optional normalized value in the range 0–1, accompanied by its interpretation; absence is preferable to false precision. |
| `TimeRange` | Optional start/end interval; when both exist, end must not precede start. |
| `SourceProvenance` | Origin kind, source reference, author/originator reference and captured-at timestamp. |

Use UTC instants for persisted timestamps. Human-readable time zones belong to presentation and scheduling policy.

## 3. Enumerations and lifecycle vocabulary

The values below establish a shared vocabulary, not a mandate to expose every value in every UI.

### 3.1 Project and process lifecycle

- Project: `ACTIVE`, `ARCHIVED`.
- Process: `DRAFT`, `ACTIVE`, `RETIRED`.
- ProcessVersion: `DRAFT`, `PUBLISHED`, `SUPERSEDED`.

A published version is immutable. Editing a published process creates a new draft version; publishing it supersedes the prior published version without rewriting its historical contents.

### 3.2 Knowledge type and status

Type answers **what kind of statement is this?** Status answers **how is it currently treated?** They must not be collapsed into one field.

- Type: `FACT`, `ASSUMPTION`, `HYPOTHESIS`, `DECISION`, `QUESTION`.
- Status: `CONFIRMED`, `ASSUMED`, `HYPOTHESIS`, `DISPUTED`, `REJECTED`, `UNKNOWN`, `SUPERSEDED`.

These terms align with the proposed Project Memory lifecycle in ADR-0003. The exact confirmation/approval matrix remains a product-policy decision; the model must not infer who is authorized to confirm a given item.

### 3.3 Analysis and finding lifecycle

- AnalysisSession: `IN_PROGRESS`, `PAUSED`, `COMPLETED`, `CANCELLED`.
- ProcessFinding kind: `PROBLEM`, `RISK`, `OPPORTUNITY`, `INFORMATION_GAP`.
- ProcessFinding status: `OPEN`, `UNDER_REVIEW`, `ACCEPTED`, `REJECTED`, `RESOLVED`.

Detailed session transitions, guards, retries and resume behavior are specified separately under Issue #6. This document only defines the domain vocabulary and invariants.

### 3.4 Quality and improvement

- QualityResult status: `PASS`, `FAIL`, `NOT_APPLICABLE`, `INSUFFICIENT_EVIDENCE`.
- QualityResult severity: `BLOCKER`, `WARNING`, `INFO`.
- ImprovementAction status: `PROPOSED`, `ACCEPTED`, `PLANNED`, `IN_PROGRESS`, `COMPLETED`, `REJECTED`, `CANCELLED`.

A QualityAssessment is immutable after creation. Re-evaluation creates a new assessment, preserving the prior result and the exact process/rule-set versions evaluated.

## 4. Domain invariants

The following invariants must be enforced by domain operations and, where appropriate, reinforced by persistence constraints.

### 4.1 Identity and project scope

1. Every Process, AnalysisSession, ProcessFinding and KnowledgeItem belongs to exactly one Project.
2. A ProcessVersion belongs to exactly one Process; its Process must belong to the same Project as any session, finding or assessment referencing it.
3. Identifiers are stable and never reused after deletion/retirement.
4. Cross-project references are invalid unless an explicit future sharing contract is introduced.
5. Every application operation checks caller authorization for the target Project; possession of an identifier is not authorization.

### 4.2 Process definition and versioning

1. A Process has at most one current draft version and at most one current published version.
2. A published ProcessVersion and its activities/roles/assignments are immutable.
3. Changes to a published definition are made in a new draft version.
4. A ProcessVersion number is unique and increases monotonically within its Process.
5. An Activity identifier is unique within its owning ProcessVersion; activity ordering is deterministic within that version.
6. A ResponsibilityAssignment must reference an Activity and ProcessRole in the same ProcessVersion.
7. A StakeholderRef, when present, must be valid in the project context; the reference itself does not grant access.
8. Publishing requires the process-definition validation policy to pass. The precise completeness criteria are intentionally left to the relevant product/quality policy.

### 4.3 Evidence and project knowledge

1. A KnowledgeItem has exactly one Project scope and a stable identity.
2. A knowledge claim that is confirmed must retain at least one provenance reference or an explicitly recorded human decision/source, according to its type-specific policy.
3. A model-generated suggestion cannot become `CONFIRMED` solely because a model emitted it.
4. A change to a confirmed claim creates an auditable new version or superseding item; it does not silently overwrite the prior value.
5. Conflicting claims are represented as `DISPUTED` or otherwise explicitly linked; last-write-wins is not an acceptable conflict policy.
6. Evidence references identify a source and, when available, its version/fingerprint and location. A missing or unavailable source must be represented as such, not fabricated.
7. Evidence, knowledge and findings referenced by an operation must be project-scoped consistently.

### 4.4 Analysis, findings and improvement

1. An AnalysisSession references a ProcessVersion in the same Project.
2. An AnalysisSession's target ProcessVersion is fixed for that session. An analyst wishing to assess a newer version starts or explicitly migrates to another session under a future policy.
3. A completed or cancelled session cannot accept ordinary analyst input; reopening requires an explicit application operation and audit event if the product later supports it.
4. A ProcessFinding references the process/version and project from which it arose; its evidence references must be project-consistent.
5. An ImprovementAction must reference at least one valid ProcessFinding. Its lifecycle changes are auditable.
6. Completing an ImprovementAction records completion metadata; it does not by itself assert that the process definition has changed or that benefits were realized.

### 4.5 Quality assessment

1. A QualityAssessment evaluates exactly one immutable ProcessVersion and one immutable RuleSetRef.
2. Each QualityResult identifies the rule and rule-set version that produced it.
3. A result must include an explanation and references to evaluated evidence/data, or explicitly state why evidence is insufficient/not applicable.
4. Identical normalized inputs, process version and rule-set version produce identical deterministic results.
5. A new process version or rule-set version requires a new assessment; historical assessments remain readable and unchanged.
6. The LLM may suggest candidate gaps or explain results but cannot authoritatively alter a deterministic QualityResult.

## 5. Application commands and domain events

Commands express intent. Events record facts that have already occurred. Names are conceptual contracts; transport formats and event-bus technology are not prescribed.

### 5.1 Initial command set

| Command | Required input (conceptual) | Expected result |
|---|---|---|
| `CreateProject` | name, description, actor | New Project and `ProjectCreated` |
| `RegisterProcess` | projectId, name, purpose, actor | New Process and initial draft version |
| `CreateProcessDraft` | processId, sourceVersionId, actor | New editable ProcessVersion |
| `AddActivity` | processId, draftVersionId, activity data, actor | Activity added to draft |
| `DefineProcessRole` | processId, draftVersionId, role data, actor | ProcessRole added to draft |
| `AssignResponsibility` | processId, draftVersionId, activityId, roleId, optional stakeholderRef | ResponsibilityAssignment added |
| `PublishProcessVersion` | processId, draftVersionId, actor | Version published after validation |
| `StartAnalysisSession` | projectId, processVersionId, actor | New AnalysisSession |
| `RecordProcessFinding` | sessionId, finding data, evidence references, actor | ProcessFinding recorded |
| `ProposeKnowledgeItem` | projectId, type, content, provenance, actor/origin | KnowledgeItem created in a non-confirmed state |
| `ConfirmKnowledgeItem` | knowledgeItemId, expectedVersion, confirmation evidence, actor | KnowledgeItem confirmed if policy allows |
| `DisputeKnowledgeItem` | knowledgeItemId, expectedVersion, reason, actor | KnowledgeItem marked disputed |
| `CreateImprovementAction` | findingId, description, optional owner/priority, actor | ImprovementAction proposed |
| `EvaluateProcessQuality` | processVersionId, ruleSetRef, normalized evidence/context | Immutable QualityAssessment |

Every command carries an actor/context at the application boundary. Actor identity is resolved and authorized by application policy; it is not trusted from arbitrary command payload fields.

### 5.2 Initial domain event vocabulary

- Project: `ProjectCreated`, `ProjectArchived`.
- Process: `ProcessRegistered`, `ProcessDraftCreated`, `ActivityAdded`, `ProcessRoleDefined`, `ResponsibilityAssigned`, `ProcessVersionPublished`, `ProcessRetired`.
- Analysis: `AnalysisSessionStarted`, `AnalysisSessionPaused`, `AnalysisSessionResumed`, `AnalysisSessionCompleted`, `AnalysisSessionCancelled`, `ProcessFindingRecorded`, `ProcessFindingStatusChanged`.
- Memory: `KnowledgeItemProposed`, `KnowledgeItemConfirmed`, `KnowledgeItemDisputed`, `KnowledgeItemRejected`, `KnowledgeItemSuperseded`.
- Quality: `QualityAssessmentCompleted`.
- Improvement: `ImprovementActionProposed`, `ImprovementActionAccepted`, `ImprovementActionStatusChanged`, `ImprovementActionCompleted`.

Events should carry stable IDs, aggregate ID, project scope, occurrence time, schema version and correlation/causation identifiers where applicable. Sensitive source content should not be copied into event payloads unnecessarily; use authorized references.

### 5.3 Representative workflow

1. An authorized analyst creates a Project.
2. The analyst registers a Process and adds activities and roles to its draft version.
3. The analyst publishes the ProcessVersion after definition validation.
4. The analyst starts an AnalysisSession scoped to that exact version.
5. Evidence from interviews or documents is captured as EvidenceReferences. The system proposes KnowledgeItems and ProcessFindings with provenance.
6. An authorized human confirms, disputes or leaves knowledge items as assumptions/hypotheses according to project policy.
7. The Quality Engine evaluates the immutable ProcessVersion against a named RuleSetRef and persists an immutable QualityAssessment.
8. Findings may motivate ImprovementActions. The analyst reviews and tracks them; completion does not silently mutate the process definition.
9. If the process changes, a new ProcessVersion is created and assessed independently.

## 6. Application-facing contracts

The domain layer must not depend on FastAPI, LangGraph, PostgreSQL, pgvector, an LLM SDK, a message broker or a UI framework. Application services coordinate domain behavior through explicit ports.

### 6.1 Input/output conventions

- Commands are validated, typed inputs; successful handling returns the resulting aggregate identifier/version and emitted domain events (or an application result referencing them).
- Reads return project-scoped DTOs/read models, not mutable aggregate internals.
- Domain failures are typed and stable: `NotFound`, `AccessDenied`, `Conflict`, `InvariantViolation`, `ValidationFailed`, `InvalidStateTransition`, `PolicyNotSatisfied`.
- Optimistic concurrency uses an expected aggregate version. A stale write returns `Conflict`; it must not silently overwrite a concurrent change.
- All mutating operations are auditable and idempotent where a retry could otherwise duplicate a business action. Idempotency keys are application/transport concerns, not domain identity.

### 6.2 Repository and service ports

| Contract | Responsibility | Key operations (conceptual) |
|---|---|---|
| `ProjectRepository` | Load/save Project aggregate | `get(projectId)`, `add(project)`, `save(project, expectedVersion)` |
| `ProcessRepository` | Load/save Process and its owned versions | `get(processId)`, `getVersion(processVersionId)`, `add(process)`, `save(process, expectedVersion)` |
| `AnalysisSessionRepository` | Load/save AnalysisSession | `get(sessionId)`, `add(session)`, `save(session, expectedVersion)` |
| `FindingRepository` | Load/save ProcessFinding | `get(findingId)`, `add(finding)`, `save(finding, expectedVersion)` |
| `KnowledgeRepository` | Load/save KnowledgeItem and history | `get(itemId)`, `find(projectId, criteria)`, `add(item)`, `save(item, expectedVersion)` |
| `QualityAssessmentRepository` | Persist/read immutable assessments | `add(assessment)`, `get(assessmentId)`, `findForProcessVersion(versionId)` |
| `ImprovementActionRepository` | Load/save ImprovementAction | `get(actionId)`, `add(action)`, `save(action, expectedVersion)` |
| `UnitOfWork` | Commit a consistent set of aggregate changes and outbox events | `commit()`, `rollback()` |
| `AuthorizationPolicy` | Check actor permissions in project scope | `authorize(actor, projectId, action, resource)` |
| `EvidenceResolver` | Resolve whether a referenced source/version/location is available and permitted | `resolve(reference, actor, projectId)` |
| `QualityEvaluator` | Evaluate normalized input deterministically | `evaluate(processVersion, ruleSetRef, evidence)` |
| `Clock` / `IdGenerator` | Supply time and identifiers for deterministic tests | `now()`, `newId()` |

Repository interfaces are persistence-agnostic. The implementation may use PostgreSQL transactions and an outbox, but those mechanisms do not leak into domain types.

### 6.3 Application service boundaries

Initial application use cases should be organized around commands, not generic CRUD endpoints:

- `ProjectApplicationService`: create/archive projects and enforce project access.
- `ProcessApplicationService`: register processes, edit drafts, validate and publish versions.
- `AnalysisApplicationService`: start/manage sessions and record findings.
- `KnowledgeApplicationService`: propose, validate, confirm, dispute and supersede knowledge items.
- `QualityApplicationService`: run the deterministic evaluator and persist assessments.
- `ImprovementApplicationService`: propose and track improvement actions.

An application service performs authorization, loads the required aggregate, invokes domain behavior, commits changes and publishes/records resulting events. It must not place business invariants solely in HTTP handlers.

The Agent Runtime orchestrates these use cases and the workflow state machine (Issue #6). The AI Gateway (ADR-0005) may return candidate structured extractions or explanations, but its output must be validated and submitted through the same application contracts. The AI Gateway does not write Project Memory directly, authorize users or bypass Quality Engine rules.

## 7. Contract example

The following language-neutral example illustrates a candidate knowledge item. It is illustrative, not a finalized API schema.

```yaml
command: ProposeKnowledgeItem
project_id: "project-uuid"
item:
  type: FACT
  content: "Customer requests are reviewed by the service team before approval."
  status: UNKNOWN
  provenance:
    origin_kind: INTERVIEW
    source_id: "interview-042"
    source_version: "1"
    location: "section-3"
    captured_at: "2026-12-19T08:00:00Z"
  confidence: null
actor_context:
  actor_id: "user-uuid"
  correlation_id: "request-uuid"
```

Expected behavior:

- The application authorizes the actor for the Project.
- The EvidenceResolver verifies that the source reference is available and in scope.
- The KnowledgeItem is stored as a candidate; it is not automatically confirmed.
- The application returns the KnowledgeItem identifier, current version and resulting event reference.
- A later `ConfirmKnowledgeItem` command must satisfy the confirmation policy and include confirmation provenance.
- A repeated command with the same idempotency key must not create duplicate knowledge items.

## 8. Explicitly open modeling decisions

These questions are intentionally not silently resolved by this baseline.

| Question | Options / consequence | Initial recommendation |
|---|---|---|
| Process notation | Lightweight ordered activities vs BPMN-compatible graph with gateways/events. BPMN increases expressive power and modeling complexity. | Start with ordered activities and explicit relations only where the MVP needs them; revisit after validating real use cases. |
| Responsibility semantics | Simple role assignment vs RACI (Responsible, Accountable, Consulted, Informed). RACI adds useful governance but needs agreed semantics. | Keep assignments neutral; add RACI only after stakeholder validation. |
| Process version granularity | Whole-process snapshot vs independently versioned sub-processes. Fine-grained versioning adds merge and consistency complexity. | Whole-process immutable snapshots for MVP. |
| Knowledge confirmation policy | One global approver vs type/risk-based policy. A single rule may be too restrictive or unsafe. | Keep confirmation policy configurable; do not infer roles or approval authority. |
| Evidence retention | Store source copies in object storage vs retain references to enterprise repositories. Retention and access obligations differ. | Keep EvidenceReference storage-neutral; decide retention and source-copy policy before ingestion implementation. |
| Finding and issue terminology | Generic issue, process finding, risk, opportunity or gap. Generic “issue” can be confused with GitHub Issues. | Use ProcessFinding in the domain vocabulary. |
| Improvement governance | Analyst-managed actions vs formal owner/approval/benefit tracking. Formal governance affects workflow and audit scope. | Start with proposed/accepted/tracked actions; defer benefits realization and external task integration. |
| Stakeholder identity | Local project directory vs enterprise identity/directory integration. Integration affects privacy and access control. | Use StakeholderRef and defer identity integration. |
| Quality rule ownership | Product-maintained global rules vs project-configurable rule sets. Configurability affects governance and reproducibility. | Version rule sets; begin with centrally managed rules and revisit project overrides. |

Any decision that materially changes security, retention, approval authority or domain boundaries should be agreed with the project owner and recorded in an ADR before implementation.

## 9. Out of scope for this baseline

- Physical PostgreSQL schema, SQL migrations and pgvector indexes (Issue #5).
- Detailed workflow state machine, transition guards, retries and checkpoint persistence (Issue #6).
- Full Project Memory lifecycle implementation and retrieval strategy (Issue #7).
- Quality rule catalog, scoring thresholds and gate policy implementation (Issue #8).
- Provider-specific AI Gateway schemas, prompts and runtime integration (Issue #9).
- HTTP endpoint design, UI models, deployment topology and infrastructure.
- Enterprise identity integration, BPMN conformance, RACI governance and external task execution.

## 10. Acceptance checklist

- [x] Domain glossary and entity relationship overview documented.
- [x] Core entities/value objects and their invariants specified.
- [x] Commands/events and service/repository contracts defined.
- [x] Contract example covers a representative process-analysis workflow.
- [x] Open modeling decisions recorded explicitly.

These checkboxes indicate documentation coverage for Issue #4. They do not mean the domain has been implemented or that proposed architecture decisions have been accepted.

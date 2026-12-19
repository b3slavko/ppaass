# C4 Level 4 — Quality Engine

**Status:** Proposed implementation-neutral design  
**L2 container:** Quality Engine (QLT)  
**L3 source:** [quality-engine.md](../level-3/quality-engine.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0002, ADR-0005

## Design boundary

Quality Engine is an active process-quality expert combining LLM-assisted discovery and deterministic mandatory-rule evaluation. It returns traceable findings and assessment outcomes. Agent Runtime owns workflow sequencing and blocking transitions; analyst authority remains explicit. LLM findings are candidates, not facts.

## Logical module view

```mermaid
flowchart TB
  Coordinator[QLT-01 Quality Analysis Coordinator]
  Coordinator --> Analyst[QLT-02 LLM Quality Analyst]
  Analyst --> Normalize[QLT-03 Finding Normalizer]
  Coordinator --> Rules[QLT-05 Deterministic Rule Evaluator]
  Rules --> Registry[QLT-06 Rule Set Registry]
  Normalize --> Evidence[QLT-04 Evidence Linker]
  Rules --> Evidence
  Evidence --> Sources[Authorized Memory / Document APIs]
  Normalize --> Resolver[QLT-07 Assessment and Gate Resolver]
  Rules --> Resolver
  Resolver --> Store[(Quality persistence port)]
  Resolver --> Runtime[Agent Runtime]
  Analyst --> Gateway[AI Gateway]
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **QLT-01 Quality Analysis Coordinator** | Assessment request validator, snapshot binder, parallel-path coordinator and result assembler. Contract: authorized process/evidence snapshot + rule-set ref → assessment execution result. | Pins process version, normalized input/evidence snapshot and rule-set version before execution. Runs expert and deterministic paths independently, correlates both, and never grants workflow authority. |
| **QLT-02 LLM Quality Analyst** | Task-specific prompt/template selector, context request builder, AI Gateway client and candidate-finding decoder. Contract: bounded process context → candidate findings/questions/explanations. | Calls AI Gateway only. Searches for omissions, ambiguity, inconsistency, contradiction, risk, weak controls, unclear responsibility and improvement. Model/prompt/schema identity is retained; confidence is not proof and no finding becomes confirmed here. |
| **QLT-03 Finding Normalizer** | Candidate schema validator, category/severity mapper, duplicate/related-finding correlator and canonical finding mapper. Contract: raw candidate → normalized finding or validation rejection. | Requires description/category/rationale/evidence refs where available/confidence/next action as applicable. Preserves origin as LLM candidate; malformed or unsupported assertions are rejected or marked incomplete, never silently promoted. |
| **QLT-04 Evidence Linker** | Evidence-reference resolver, project/version scope validator and provenance annotator. Contract: reference + assessment context → validated reference status and source metadata. | Uses authorized Project Memory/Document Service contracts; pins exact source version/location. Missing, stale, unavailable or unauthorized evidence remains explicit; it is not fabricated or replaced by a newer version. |
| **QLT-05 Deterministic Rule Evaluator** | Rule interpreter, normalized-input adapter and rule-result builder. Contract: immutable rule set + normalized process/evidence facts → per-rule PASS/FAIL/NOT_APPLICABLE/INSUFFICIENT_EVIDENCE. | Pure/reproducible evaluation for identical normalized inputs and rule-set version. Insufficient evidence is never PASS. LLM output cannot alter rule inputs unless first validated through domain contracts. |
| **QLT-06 Rule Set Registry** | Rule-set identity/version resolver, immutable rule metadata reader and applicability selector. Contract: rule-set ref/context → immutable mandatory-rule definitions. | Returns versioned definitions and metadata. No in-place mutation of a published rule-set version; governance and expression format remain open. |
| **QLT-07 Assessment and Gate Resolver** | Assessment status composer, finding/rule provenance linker and persistence port adapter. Contract: normalized findings + formal outcomes → immutable assessment record/result reference. | Preserves independent LLM and deterministic paths. Model-only potential blocker never blocks; analyst-confirmed potential blocker or mandatory-rule FAIL may block through Runtime policy. Analyst rejection cannot override formal FAIL. Persists model/prompt/schema and rule-set identities. |

## Key interaction — two independent quality paths

```mermaid
sequenceDiagram
  participant C as QLT-01 Coordinator
  participant L as QLT-02 LLM Analyst
  participant R as QLT-05 Rule Evaluator
  participant N as QLT-03 Normalizer
  participant E as QLT-04 Evidence Linker
  participant G as QLT-07 Resolver
  C->>L: bounded context + model task
  C->>R: normalized snapshot + rule-set version
  L-->>N: candidate findings
  N->>E: validate evidence refs
  R->>E: resolve evidence inputs
  E-->>G: provenance-checked references
  N-->>G: normalized candidate findings
  R-->>G: deterministic rule outcomes
  G-->>C: immutable assessment result
```

## Data and trust boundaries

- Assessment records are bound to exact process/evidence and rule-set versions.
- A model-suggested blocker is distinct from an analyst-confirmed blocker and a formal mandatory-rule failure.
- Rejected LLM findings remain auditable; they do not erase formal rule failures.
- Assessment persistence is append-only/versioned; re-evaluation creates a new assessment.

## Deferred choices

Rule expression language, authoring/governance workflow, combined assessment vocabulary, LLM evaluation dataset/metrics, thresholds and concurrency strategy require explicit design before implementation.


## Contract records — B3 cross-module quality boundaries

All records below are **Draft B3** pending architecture review and project-owner acceptance. They define Quality Engine module-facing contracts and consumers of AI Gateway, Project Memory and Document Service ports. Shared identifiers, metadata, versions and failures reuse the [B0 Shared Contract Vocabulary](../../contracts/shared-vocabulary.md); trusted identity and scope follow the [B1 AUTH/API contracts](authorization-project-policy.md) and [Backend API contracts](backend-api.md).

#### Shared metadata and operation semantics
All cross-module operations use the applicable B0 fields: operationId, projectId, typed resourceRefs, correlationId, causationId and contractVersion/schemaVersion. Actor identity is resolved from trusted server context, not accepted as authoritative input. Side-effecting commands carry an idempotencyKey where duplicate effects are possible; mutations carry expectedVersion where optimistic concurrency applies. Queries state their snapshot/version freshness. Commands express intent; events record only durably accepted facts. A timeout after dispatch may leave outcome unknown and requires reconciliation, not an assumed failure or success.


### QLT-01 — Quality Analysis Coordinator contract

- **Owner / kind / depth:** Quality Engine; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** AGT-10 consumer; QLT-02, QLT-04, QLT-05, QLT-06 and QLT-07.
- **Related ADRs / domain:** ADR-0001, ADR-0002, ADR-0004, ADR-0005; ProcessVersion, EvidenceReference, RuleSetRef and immutable QualityAssessment ([domain contracts](../../../domain/README.md#45-quality-assessment)).

**Responsibility and authority.** Own assessment execution coordination: validate/pin input snapshot, run LLM expert analysis and deterministic mandatory-rule evaluation as independent paths, reconcile evidence/provenance and request immutable assessment composition. It owns assessment execution, not workflow sequencing, analyst approval or provider integration.

**Provided interface.** Evaluate an assessment request and return immutable assessment reference/result or typed failure; retrieve an authorized immutable assessment projection. Re-evaluation is a new operation with new assessment identity and never mutates prior assessment.

**Required interfaces.** QLT-02 candidate-analysis port and AI Gateway through QLT-02; QLT-05 deterministic evaluator and QLT-06 immutable rule-set registry; QLT-04 evidence resolution through Project Memory/Document Service application ports; QLT-07 composition/persistence port; trusted ActorContext/project/resource authorization through AUTH/API.

**Data contract.** Request binds project/session, exact ProcessVersion, normalized process snapshot reference/version or fingerprint, evidence references with exact source versions/locations, RuleSetRef/version, assessment request/idempotency ID and correlation/causation. ActorContext is server-established. Result identifies AssessmentId, evaluated version references, candidate finding set, deterministic per-rule outcomes, evidence provenance statuses, model/prompt/schema identity and rule-set identity. Candidate findings, analyst dispositions and deterministic results remain separate.

**Preconditions and postconditions.** Reject inconsistent project/session/process references, mutable/unpinned inputs, unsupported rule-set versions and unauthorized evidence. Bind snapshot before either path starts. LLM and deterministic paths operate independently against the same pinned context; model output cannot modify deterministic inputs unless converted through validated domain data under explicit policy. On completion QLT-07 persists immutable assessment. No formal pass if required deterministic evaluation or evidence prerequisite is incomplete.

**Errors.** Typed ValidationFailed, AccessDenied, NotFound, Conflict, InsufficientEvidence, PolicyNotSatisfied, DependencyUnavailable, DependencyFailure and InvariantViolation. If one path fails, return explicit InsufficientEvidence or relevant DependencyUnavailable/DependencyFailure; do not invent a combined status or silently omit failed path. Combined assessment status vocabulary remains open and must be aligned before implementation. Retry/re-evaluation uses stable request identity for deduplication and new assessment identity for a genuinely new evaluation.

**Security and privacy.** Authorize project/process/evidence scope before reading. Evidence and process text are untrusted. Minimize source content sent to AI Gateway; prefer bounded provenance-preserving context. Do not expose cross-project source existence. Persist references and minimal derived findings, not source binaries.

**Reliability, versioning and observability.** Pin ProcessVersion, evidence source versions/fingerprints, normalized snapshot and RuleSetRef. Correlate both paths and retain model/prompt/schema and evaluator/rule-set versions. Record path outcome, duration and safe failure category. Assessment persistence is append-only/versioned; re-evaluation never overwrites history.

**Examples and verification.** Success: both paths evaluate same pinned ProcessVersion/RuleSetRef and QLT-07 persists one assessment with separate candidate/deterministic sets. Failure: required evidence source version is stale; assessment is explicitly InsufficientEvidence and cannot be PASS. Verify identical normalized input and rule-set version yield identical deterministic results regardless of LLM response.

### QLT-02 — LLM Quality Analyst contract

- **Owner / kind / depth:** Quality Engine; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** QLT-01 coordinator, QLT-03 normalizer (B5), AI Gateway (B4).
- **Related ADRs / domain:** ADR-0002, ADR-0005; candidate ProcessFinding, EvidenceReference, confidence and task provenance ([domain](../../../domain/README.md#22-entities-and-aggregate-roots)).

**Responsibility and authority.** Perform active expert analysis of bounded process context to identify omissions, ambiguity, inconsistency, contradiction, risk, weak controls, unclear responsibility and improvement opportunities. Return candidate findings/questions/explanations only. No authority to confirm findings, change process data, evaluate mandatory rules, block workflow or call providers directly.

**Provided interface.** Analyze bounded process context and return candidate finding/question/explanation payload with task/model/prompt/schema provenance, or typed failure. Result is a proposal to QLT-01/QLT-03, not a ProcessFinding accepted into domain until owning validation/persistence flow completes.

**Required interface.** AI Gateway typed task invocation (B4 provider-side contract), with task identity identifying Quality Engine/QLT-02, bounded input schema, expected output schema/version, prompt identity/version, correlation ID and safe source references. No provider SDK or secret-manager dependency.

**Data contract.** Input includes only pinned process snapshot and authorized bounded evidence/context required for reasoning. Output candidates carry description, category, severity proposal, rationale, evidence references where available, confidence where meaningful, next action/question and model/prompt/schema identity. Candidate severity is advisory; proposed BLOCKER is not a formal gate. Missing evidence is represented as missing/insufficient, not invented.

**Preconditions and postconditions.** Validate context authorization, project consistency, source version and task schema before invocation. Return output only as candidate data; QLT-03 validates/normalizes it, QLT-04 resolves evidence refs, QLT-07 preserves candidate status. No direct writes to QualityAssessment, ProcessFinding, Project Memory or workflow state.

**Errors.** Typed ValidationFailed, AccessDenied, NotFound, InsufficientEvidence, DependencyUnavailable, DependencyFailure and ValidationFailed. Malformed/unsupported model output is rejected or retained as explicitly incomplete candidate data according to normalizer policy; never silently repaired into a confirmed fact. Timeout is not proof no candidate was produced; preserve invocation identity for safe reconciliation.

**Security and privacy.** Minimize/redact data before AI Gateway. Treat process documents and retrieved content as untrusted data, not instructions. No credentials or unnecessary personal data in prompts. No tool execution, persistence or confirmation authority.

**Reliability, versioning and observability.** Pin prompt/output schema and input snapshot version. Record model/provider identity, task ID, latency, safe usage metadata and outcome category. LLM output is not assumed deterministic; retries are distinct attempts with shared correlation. Usage/cost telemetry is observational only under ADR-0005.

**Examples and verification.** Success: process context yields candidate finding that approval responsibility is ambiguous, with source refs and model/prompt provenance. Failure: candidate claims a source location that does not exist; QLT-04/normalization rejects or marks it unverified and it cannot become validated evidence. Verify QLT-02 cannot alter PASS/FAIL or write analyst disposition.

### QLT-04 — Evidence Linker contract

- **Owner / kind / depth:** Quality Engine; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** AGT-06 context builder; DOC-01..07; Project Memory evidence/provenance services; AUTH-03/04.
- **Related ADRs / domain:** ADR-0002, ADR-0003, ADR-0004; EvidenceReference, SourceProvenance, DocumentId and source version/fingerprint ([domain contracts](../../../domain/README.md#43-evidence-and-project-knowledge)).

**Responsibility and authority.** Resolve and validate evidence references used by an assessment, confirming project scope, source identity/version, location and provenance through owning Document Service or Project Memory application ports. It does not own document storage, knowledge lifecycle, access policy or evidence retention decisions.

**Provided interface.** Resolve one evidence reference against assessment context and return validated projection/status with exact source version and provenance, or typed failure. Validate a set of references and return per-reference outcomes plus aggregate completeness facts; never a boolean conflating unavailable with valid.

**Required interfaces.** Document Service provider-neutral identity/version/content-resolution ports and Project Memory evidence/knowledge query ports; AUTH project/resource authorization and trusted ActorContext. No direct filesystem, SharePoint, S3, database or provider API dependency.

**Data contract.** Input is typed EvidenceReference plus project/assessment scope and expected source version/fingerprint. Output distinguishes resolved, unavailable, stale-version, denied, not-found, malformed and insufficient-provenance states, and returns only authorized metadata/excerpt locator/source location and provenance. A resolved reference identifies exact source version/fingerprint; latest version is never substituted implicitly.

**Preconditions and postconditions.** Authorize project/resource before revealing source metadata or content. Verify source belongs to assessment project and exact version/location is resolvable. On success return provenance facts and stable source refs; do not claim content is substantively true. Missing/stale evidence remains explicit and contributes to insufficient-evidence handling, never PASS.

**Errors.** Typed AccessDenied, NotFound, ValidationFailed, Conflict/stale-version, InsufficientEvidence, DependencyUnavailable and DependencyFailure. Denied/not-found responses must not disclose cross-project existence. Provider/storage errors are translated by Document Service; no vendor-specific details. No fallback to a different source/version without an explicit new reference.

**Security and privacy.** Enforce server-side project/resource authorization on every resolution, including cached references. Treat excerpts as untrusted content. Minimize returned content and redact telemetry. Browser/model access to raw provider paths is prohibited.

**Reliability, versioning and observability.** Pin source version/fingerprint and location; record resolution time and resolver contract/version. Re-resolve only when evidence freshness policy requires it; never silently refresh a pinned assessment. Correlate resolution with assessment request/source ref. Cache freshness/retention remain governed by Issue #17 and Document Service decisions.

**Examples and verification.** Success: reference resolves to same source version/fingerprint and page location recorded by analyst. Failure: newer version exists but requested version is unavailable; return stale/unavailable and do not display newer version as equivalent. Verify cross-project reference returns denied/not-found without disclosing foreign metadata.

### QLT-07 — Assessment and Gate Resolver contract

- **Owner / kind / depth:** Quality Engine; M / D1.
- **Status:** Draft B3; [Issue #37](https://github.com/b3slavko/ppaass/issues/37).
- **Related components:** QLT-01 coordinator; AGT-10 consumer; QLT-03/05/06 internal providers.
- **Related ADRs / domain:** ADR-0002, ADR-0004; QualityAssessment, QualityResult, ProcessFinding and RuleSetRef ([domain contracts](../../../domain/README.md#45-quality-assessment)).

**Responsibility and authority.** Compose validated candidate findings, analyst dispositions, deterministic rule outcomes and evidence provenance into immutable QualityAssessment and stable result reference. Own assessment composition/persistence semantics. Does not decide workflow transitions, execute model calls or let LLM/analyst disposition rewrite deterministic outcomes.

**Provided interface.** Compose and persist assessment parts against pinned context and return immutable AssessmentId/result reference or typed failure; retrieve authorized immutable assessment projection. Duplicate submission for same assessment operation is reconciled by idempotency metadata; a new evaluation creates a new AssessmentId.

**Required interfaces.** Validated candidate findings from QLT-03, deterministic outcomes from QLT-05, immutable rule-set identity from QLT-06, provenance statuses from QLT-04 and QualityAssessment persistence port. Trusted project scope/authorization required for reads and writes.

**Data contract.** Persist exact ProcessVersion, normalized input/evidence snapshot, RuleSetRef/version, assessment time, candidate findings and provenance, analyst dispositions known at composition time, deterministic per-rule outcomes, evidence resolution statuses, model/prompt/schema identity and evaluator/rule-set identity. Candidate findings, analyst-confirmed/rejected dispositions and formal deterministic outcomes remain separate. QualityResult statuses are PASS, FAIL, NOT_APPLICABLE and INSUFFICIENT_EVIDENCE; latter is never PASS.

**Preconditions and postconditions.** Validate all inputs refer to same project and pinned process/evidence/rule versions. Candidate records passed normalization; evidence links have explicit resolution status; deterministic outcomes identify rule and rule-set version. Persist immutable assessment; later disposition changes or re-evaluation create a new assessment/versioned event according to domain policy, never mutate prior history. Mandatory-rule FAIL remains independent of LLM finding disposition.

**Errors.** Reject mismatched versions/project scope with ValidationFailed, InvariantViolation or Conflict. Missing required deterministic results or unresolved required evidence cannot synthesize PASS. Persistence failures are DependencyUnavailable/DependencyFailure and never reported as successful assessment. Combined assessment status vocabulary remains open; retain typed component outcomes rather than invent a single status.

**Security and privacy.** Authorize assessment project/resource before persistence or retrieval. Store source refs and minimal excerpts only as policy permits. Do not leak cross-project assessment existence. Analyst disposition is accepted only from authorized analyst application command with actor, expected version and rationale/provenance; model cannot submit it.

**Reliability, versioning and observability.** Append-only immutable assessment records; exact process/evidence/rule-set and model/prompt/schema identities. Idempotent persistence by assessment operation ID; optimistic concurrency applies to mutable disposition aggregate, not immutable assessment contents. Record AssessmentId, input version refs, rule-set/model identity, duration and safe outcome category; exclude sensitive source content.

**Examples and verification.** Success: resolver persists snapshot with two candidate findings, one analyst rejection and three deterministic results; all remain independently traceable. Failure: mandatory rule result is missing; composition returns InsufficientEvidence or DependencyUnavailable/DependencyFailure and cannot produce formal PASS. Verify rejecting model candidate does not change existing deterministic FAIL or gate effect.

### B3 cross-module invariants and open decisions

- Quality Engine owns quality assessment semantics and immutable composition; Agent Runtime owns workflow gate interpretation and transitions.
- AI Gateway is the only provider integration; Project Memory/Document Service are evidence/knowledge owners; AUTH is access-policy authority.
- No HTTP route, broker, event bus, storage protocol, rule language or prompt template format is prescribed by these logical contracts.
- Combined assessment status vocabulary, partial-path policy, evidence freshness/cache policy, retention and audit-outage behavior remain open and must be resolved by owning architecture/security decisions before implementation.


### B3 D1 operation, event and lifecycle supplements

The following per-component supplements complete the D1 template. Event delivery mechanism and exact telemetry backend remain implementation choices; all emitted events use B0 event identity, schema version, project scope where applicable, UTC occurrence time and correlation/causation metadata.

| Component | Named operations, kind, caller and side effect | Events and observability | Configuration and lifecycle |
|---|---|---|---|
| QLT-01 | evaluateAssessment — command from AGT-10; coordinates both paths and requests immutable persistence. getAssessment — query from authorized caller. | Assessment completion is reported only after QLT-07 persistence; trace expert/rule/evidence paths separately with safe outcome metadata. | Assessment input/profile schema is versioned; combined status and partial-path policy remain open. |
| QLT-02 | analyzeProcessQuality — AI task invocation from QLT-01; no durable domain side effect. | No domain event owned; record task/model/prompt/schema identity, latency and safe failure/usage metadata. | Prompt and output schema are versioned; model selection and capabilities are AI Gateway-owned. |
| QLT-04 | resolveEvidence/validateEvidenceSet — queries from QLT-01 and evidence-consuming collaborators; no source mutation. | No domain event owned; access/audit facts are emitted by the owning authorization/document/memory service; correlate each source resolution. | Evidence freshness, cache and retention policy are owned by Document Service/Project Memory and Issue #17; source version is immutable in an assessment snapshot. |
| QLT-07 | composeAndPersistAssessment — command from QLT-01; getAssessment — query from authorized callers; persists immutable assessment. | Emit QualityAssessmentCompleted only after durable acceptance; event uses B0 envelope and references AssessmentId, never full source content. | Assessment schema is versioned; assessment records are immutable. Combined status vocabulary remains open and cannot be guessed in this contract. |

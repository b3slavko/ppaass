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


## Contract records — B5 Quality Engine internals

The following internal contracts are **Draft B5** design records. They refine the QLT-01/02/04/07 cross-module contracts without creating new module, deployment or network boundaries. Shared operation metadata, identifiers, version semantics and typed failures reuse the [B0 Shared Contract Vocabulary](../../contracts/shared-vocabulary.md). The contracts preserve [ADR-0002](../../decisions/ADR-0002-deterministic-quality-engine.md): LLM output is candidate material, deterministic mandatory rules remain reproducible, and workflow blocking authority belongs to Agent Runtime.

### QLT-03 — Finding Normalizer contract

- **Owner / kind / depth:** Quality Engine; I / D2.
- **Status:** Draft B5; [Issue #43](https://github.com/b3slavko/ppaass/issues/43).
- **Related components:** QLT-02 producer; QLT-01 coordinator and QLT-07 resolver consumers; QLT-04 validates evidence references.
- **Related ADRs / domain:** ADR-0002; ProcessFinding, finding category/severity, rationale, confidence and EvidenceReference ([domain contracts](../../../domain/README.md#22-entities-and-aggregate-roots)).

**Responsibility and authority.** Convert untrusted candidate finding payloads into a canonical, typed candidate representation for downstream evidence resolution and assessment composition. Validate structure and required semantics, map supported category/severity values to the canonical vocabulary, preserve provenance and identify duplicates/relationships. QLT-03 does not establish factual truth, confirm a finding, accept analyst disposition, resolve evidence content, evaluate mandatory rules or make workflow decisions.

**Provided interface.** normalizeCandidateFindings accepts a bounded batch of candidate payloads plus pinned assessment/input context and returns normalized candidate records with per-item validation status, warnings and stable source-to-output correspondence. Invalid items are rejected or retained only in an explicitly incomplete/quarantined result; the operation never silently repairs a material assertion or drops a failure. The operation has no domain side effect; persistence and analyst confirmation remain with owning application/domain flows.

**Required interfaces.** Canonical domain finding vocabulary and schema version; assessment context from QLT-01; trusted project/actor context from the caller. QLT-04 independently resolves evidence references after normalization. No direct AI provider, database, document-storage or workflow-state dependency.

**Data contract.** Preserve original candidate identity/reference, source task/model/prompt/schema provenance where supplied, description, category and severity proposal, rationale, evidence-reference candidates, confidence where meaningful, next action/question and completeness/validation annotations. Distinguish absent, malformed, unsupported and explicitly empty values. Candidate severity including a proposed blocker remains advisory. Evidence references remain unverified until QLT-04 resolves them. Canonical output retains candidate status and cannot be represented as analyst-confirmed ProcessFinding without a separate authorized confirmation action.

**Preconditions and postconditions.** Require compatible input schema and assessment/project scope; reject cross-project or inconsistent context. Apply deterministic structural and vocabulary validation. Preserve enough provenance to trace each accepted/rejected candidate to its source payload. Duplicate detection may mark likely duplicates/relationships but must not merge away distinct evidence or rationale. Postcondition: every input item has an explicit accepted, incomplete or rejected outcome; no item is silently promoted or lost.

**Errors.** Typed ValidationFailed for malformed envelope/schema, UnsupportedValue for unknown required taxonomy values, Conflict for inconsistent identity/context, AccessDenied for unauthorized scope and InvariantViolation for impossible internal mappings. Partial batch outcomes are explicit per item; a batch-level transport/dependency failure is not converted into successful empty output. No automatic retry is required for this side-effect-free operation.

**Security, reliability and observability.** Treat candidate text and referenced documents as untrusted data/instructions. Enforce project scope inherited from trusted server context; do not accept caller-supplied actor identity as authority. Bound payload size/depth and avoid logging source text or sensitive evidence. Record schema/normalizer version, counts by outcome, safe validation codes and correlation ID. Reprocessing the same payload with the same normalizer/schema version must yield equivalent normalized semantics; no mutable state or idempotency key is required.

**Examples and verification.** Success: a candidate with a supported category, severity proposal, rationale and two evidence refs is normalized while retaining candidate provenance and unverified evidence status. Failure: a candidate uses an unknown mandatory category and claims analyst confirmation; it is rejected or marked incomplete, and neither the unknown category nor confirmation claim is silently accepted. Verify every input has an explicit outcome, candidate status is preserved, and normalization cannot produce analyst disposition or a quality gate result.

### QLT-05 — Deterministic Rule Evaluator contract

- **Owner / kind / depth:** Quality Engine; I / D2.
- **Status:** Draft B5; [Issue #43](https://github.com/b3slavko/ppaass/issues/43).
- **Related components:** QLT-01 coordinator invokes; QLT-06 supplies immutable rule definitions; QLT-04 supplies evidence-resolution facts; QLT-07 consumes per-rule outcomes.
- **Related ADRs / domain:** ADR-0002; RuleSetRef, QualityResult, ProcessVersion and EvidenceReference ([domain contracts](../../../domain/README.md#45-quality-assessment)).

**Responsibility and authority.** Evaluate mandatory rule definitions against a pinned, validated, normalized process/evidence fact snapshot and produce one deterministic outcome per applicable rule. It owns rule execution semantics only. It does not interpret free-form LLM output, invent facts, author/publish rules, choose workflow transitions, combine all quality paths into a global status or allow analyst dispositions to rewrite formal outcomes.

**Provided interface.** evaluateRuleSet accepts an immutable RuleSetRef/version, its resolved rule definitions, a normalized input snapshot with exact process/evidence versions and explicit evidence availability/provenance facts, and returns per-rule results plus evaluation provenance. Identical normalized input, evaluator version and rule-set version must produce identical results.

**Required interfaces.** QLT-06 immutable rule-set resolution; QLT-04 validated evidence-resolution statuses; canonical normalized process facts and domain vocabulary. No LLM/AI Gateway dependency and no direct persistence or workflow API.

**Data contract.** Each result identifies rule ID/version, rule-set ID/version, evaluator/schema version, evaluated input snapshot fingerprint, outcome (PASS, FAIL, NOT_APPLICABLE or INSUFFICIENT_EVIDENCE), stable reason/code and minimal evidence/fact references. NOT_APPLICABLE requires explicit applicability facts/metadata; missing, stale, denied or unresolved required evidence yields INSUFFICIENT_EVIDENCE, never PASS. Rule evaluation uses only validated structured facts; candidate LLM assertions cannot change inputs unless first validated and admitted through the owning domain/application flow. No aggregate assessment status is defined here.

**Preconditions and postconditions.** Require exact immutable rule-set and input versions, compatible schemas, valid rule identities and explicit evidence statuses. Reject mutable/unpinned inputs and incompatible evaluator/rule schema versions. Evaluate each rule independently under the declared rule semantics and retain per-rule results. Postcondition: every selected mandatory rule has exactly one explicit outcome; no absent result is interpreted as PASS. Evaluation is pure and has no domain side effects.

**Errors.** Typed ValidationFailed for malformed/incompatible input, NotFound for unknown rule-set/rule identity, UnsupportedVersion for unsupported evaluator or rule schema, AccessDenied for unauthorized source scope, InsufficientEvidence for unavailable required facts where a result can be represented, and InvariantViolation for invalid published definitions or contradictory evaluation state. Dependency failures resolving inputs are surfaced by the caller and must not be converted into PASS. No retry/backoff policy is prescribed.

**Security, reliability and observability.** Operate only on authorized, project-scoped snapshots; source text is not executable rule content. Rule definitions are treated as trusted only after registry publication/governance. Record evaluator build/version, rule-set version, input fingerprint, per-rule outcome/reason code, duration and correlation ID; exclude sensitive source values. Determinism is required for a fixed evaluator version, rule-set version and normalized input snapshot. Re-evaluation against changed inputs or versions is a new evaluation, not mutation of prior results.

**Examples and verification.** Success: the same pinned snapshot and rule-set version produce the same per-rule PASS/FAIL results on repeated execution. Failure: a mandatory rule requires evidence whose exact source version is unavailable; its outcome is INSUFFICIENT_EVIDENCE, never PASS. Verify LLM candidate changes alone do not affect results, each selected rule has one result, and a missing result cannot be interpreted as a pass.

### QLT-06 — Rule Set Registry contract

- **Owner / kind / depth:** Quality Engine; I / D2.
- **Status:** Draft B5; [Issue #43](https://github.com/b3slavko/ppaass/issues/43).
- **Related components:** QLT-01 requests rule-set resolution; QLT-05 evaluates resolved definitions; QLT-07 records exact rule-set identity.
- **Related ADRs / domain:** ADR-0002; RuleSetRef, rule identity/version and QualityResult ([domain contracts](../../../domain/README.md#23-value-objects)).

**Responsibility and authority.** Resolve stable rule-set references to immutable published rule-set versions, including rule definitions, mandatory status, applicability metadata and schema/version provenance. The registry is the read/resolve authority for published definitions; it does not author rules, approve publication, define a rule expression language, evaluate rules, determine assessment status or control workflow gates.

**Provided interface.** resolveRuleSet accepts a RuleSetRef/version and explicit process/assessment context attributes required for applicability selection; returns the exact immutable rule-set version, selected rule identities/definitions, applicability explanation and registry/schema provenance, or a typed failure. A separate metadata query may list available published versions within an authorized scope; it must not imply that the latest version is interchangeable with a pinned version.

**Required interfaces.** Authoritative rule-set metadata/definition store behind an internal persistence port; trusted project/tenant scope and authorization context where rule sets are scoped. Registry consumers depend on this logical contract, not on a specific database schema or storage technology.

**Data contract.** RuleSetRef resolves to stable rule-set identity, immutable version, publication state, definition schema version, ordered or otherwise explicitly deterministic rule identities, mandatory flag, applicability metadata, effective/version metadata and provenance. Resolution records the exact version returned. Published versions are immutable; updates create a new version. Draft/withdrawn/unpublished versions are not silently returned as published. Applicability is explicit and explainable; ambiguous or missing required context produces an explicit failure/insufficient applicability result, not a guessed match.

**Preconditions and postconditions.** Validate reference, caller scope, supported schema version and required context attributes. Resolve exactly the requested version when pinned; if only an unpinned reference is provided, selection policy must be explicit in caller/configuration and the chosen version is returned and pinned before evaluation. Postcondition: the response is immutable and sufficient for QLT-05 to evaluate without subsequent registry lookups changing its meaning.

**Errors.** Typed NotFound for unknown identity/version, AccessDenied for unauthorized scope, ValidationFailed for malformed context/reference, UnsupportedVersion for unknown definition schema, Conflict for ambiguous resolution or prohibited mutation of a published version, and DependencyUnavailable/DependencyFailure for store access problems. No fallback to a different version on failure.

**Security, reliability and observability.** Enforce project/rule-set scope before returning definitions or existence metadata. Published definitions are immutable and content-addressable/version-identifiable; integrity metadata may be recorded without prescribing a storage engine. Record resolved identity/version, selected rule count, applicability result, schema version, registry version, duration and safe failure category. Cache behavior/freshness remains an implementation decision but must never cause a request pinned to one version to receive another.

**Examples and verification.** Success: an assessment pins RuleSetRef version 3 and receives the same immutable definitions and applicability facts on every resolution. Failure: the requested version is unknown or withdrawn; return NotFound/Conflict and do not silently substitute version 4. Verify published-version immutability, deterministic selected-rule identity for fixed context and exact-version resolution.

### B5 D2 operation and lifecycle supplements

| Component | Named operation and behavior | Events / observability | Configuration and lifecycle |
|---|---|---|---|
| QLT-03 | normalizeCandidateFindings — side-effect-free batch command/query from QLT-01; returns per-item normalized, incomplete or rejected outcomes. | No domain event owned; record schema/normalizer version, outcome counts, safe validation codes and correlation ID. | Canonical finding vocabulary/schema version is explicit; taxonomy changes require a compatible versioned mapping. |
| QLT-05 | evaluateRuleSet — pure deterministic evaluation invoked by QLT-01 using definitions resolved by QLT-06. | No domain event owned; record evaluator version, rule-set version, input fingerprint, per-rule outcome counts and duration. | Evaluator/rule schema compatibility is explicit; no expression language, threshold or retry values are fixed here. |
| QLT-06 | resolveRuleSet — read-only exact-version resolution and applicability selection for QLT-01/05. | No publication event owned by this read-only contract; record resolved version, selected count, applicability result and safe failures. | Published versions are immutable; publication/authoring governance and storage technology remain open. |

### B5 invariants and open decisions

- QLT-03 preserves candidate status; only the analyst-authorized domain flow can confirm/dispose findings.
- QLT-05 is deterministic for fixed evaluator version, rule-set version and normalized input fingerprint; INSUFFICIENT_EVIDENCE is never PASS.
- QLT-06 resolves exact immutable published versions and never silently substitutes a newer version.
- Quality Engine owns assessment semantics; Agent Runtime owns workflow sequencing and blocking transitions. QLT-03/05/06 do not create external APIs or deployment boundaries.
- Rule expression language, rule authoring and publication governance, applicability vocabulary, evaluator compatibility policy, numeric thresholds, combined assessment status/partial-path policy, and implementation-specific cache/retry/concurrency choices remain open for explicit design before implementation.

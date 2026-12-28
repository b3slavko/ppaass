# Knowledge Capture, Reasoning and Governance — K-E.1

**Status:** Proposed detailed prototype contract, owner review required. 2026-12-28.
**Tracking:** #138, #121, #133, #82. [ADR-0007](../decisions/ADR-0007-knowledge-capture-and-governance.md), [ADR-0003](../decisions/ADR-0003-structured-project-memory.md), [existing autonomy policy](knowledge-autopilot-policy.md), [artifact contract](phase-0.5-artifact-contracts.md). This is not implemented behavior.

## 1. Scope and responsibilities

H01 exposed a capture bottleneck: useful information must first pass exact phrase and identity tests to enter the active register. Recording an observation requires much weaker authority than declaring a current process fact. Reuse AGT-12 Project Memory Access, AGT-03 Workflow State Repository, AGT-11 Human Checkpoint Manager, existing extraction and AI Gateway, DOC immutable sources and QLT assessment/gates. No new service, C4 container, dependency, vector database or extra provider dispatch. K-E does not change the 42 Core / 4 Light / 10 Out scope.

```mermaid
flowchart TD
    S["Analyst turn / immutable document version"] --> X["Existing extraction: untrusted candidates"]
    S --> M["Source coverage manifest"]
    X --> C["Capture: validate, record observation and origin"]
    C --> O["Non-authoritative observation projection"]
    M --> O
    O --> R["Reasoning: suggested relations and exceptions"]
    R --> P["Deterministic policy / governance"]
    P -->|Existing low-risk permission| A["Authoritative register: operational"]
    P -->|Human decision required| H["Exception review"]
    H -->|Explicit version-bound decision| A
    O --> I["Labeled investigative context"]
    A --> I
    A --> G["Existing artifact / quality gate inputs"]
    R --> H
```

No observation-to-gate shortcut. Governance can request human review of observations without promoting them. Capturing unsupported or unclassified interpretations is allowed only as explicitly quarantined material, never as fact. The source remains available even if extraction fails.

## 2. Logical data contract

Keep the existing workflow snapshot, source turns, proposal cards, source documents, memory_events and artifact history. Add optional schema-versioned collections `knowledge_capture` (version 1) with observation events and relation events plus per-source coverage records. One transaction, not a second store. Existing proposals are stable action handles; a new observation points at the exact card, not a second approval request. Persist references to source, not a full duplicate of document bytes or the entire conversation.

| Record | Required semantics |
|---|---|
| SourceOccurrence | project_id, analysis_id, source kind ANALYST_TURN / DOCUMENT_VERSION / MODEL_SUGGESTION, server-resolved source_id, immutable version, fragment/offset/length or whole-turn locator, source checksum for document, actual origin and actor/task ref, recorded state version. Unicode offsets use the same code-point convention as v2; frontend must convert before slicing UTF-16. Model suggestion refers to the task and source input; it is not itself external evidence. |
| ObservationEvent | opaque server ID, positive per-observation revision, event kind CAPTURE / CLASSIFY / LINK / RESOLVE / SUPERSEDE / INVALIDATE, project/analysis, operation_id, state_version, timestamp, actor POLICY / HUMAN / MODEL_SUGGESTION, proposal_id + originating turn ref where available, immutable original proposed text, topic/type/modality/risk proposals, source occurrences, coverage ref, disposition, evidence state, allowed uses, reason codes, prior revision and optional authoritative entry_id@revision. Source quote is resolved server-side; proposed text and actual quote remain distinct. |
| RelationEvent | opaque relation ID/revision, scoped exact observation or entry revision refs, kind POSSIBLE_DUPLICATE / POSSIBLE_CONFLICT / POSSIBLE_DEPENDENCY / EXACT_OCCURRENCE / HUMAN_RESOLVED, proposer and decision actor, rule/task version, reason, evidence refs, active/stale state. No transitive equivalence inferred from similarity. |
| CoverageRecord | scoped turn/document version/part, expected source units, processed units, exact span matches, unmatched/omitted ranges, candidate count and schema warnings, status PENDING/PARTIAL/FAILED/REVIEWED, extraction task ref and version. REVIEWED means structural processing only, not complete semantic extraction. |

Observation dimensions are independent:
- Type/modality: proposed FACT / RULE / QUESTION / HYPOTHESIS / DECISION / UNKNOWN etc. Labels from model are not trusted as authority.
- Evidence: SOURCE_PRESENT (resolved context only), EXACT_SPAN (verbatim occurrence in resolved source), UNRESOLVED_SOURCE, UNSUPPORTED_INTERPRETATION, CONFLICT_REPORTED. EXACT_SPAN does not prove factual assertion, speaker agreement, polarity, applicability or truth. For a paraphrase retain actual quote and mark interpretation unverified; do not manufacture a span or call the paraphrase evidence.
- Disposition: RECORDED, QUARANTINED, REVIEW_REQUIRED, LINKED_OPERATIONAL, LINKED_HUMAN, REJECTED, SUPERSEDED. Initial automatic capture can be RECORDED or QUARANTINED only. REVIEW_REQUIRED is a visible governance reason, not promotion. LINKED states only follow the existing authorized register command; re-evaluate referenced revision on reads.
- Freshness: CURRENT_SOURCE / SUPERSEDED_SOURCE / UNKNOWN / CONFLICT_REPORTED, independent of evidence and authority. Rejected/withdrawn values remain audit-visible but not active context.
- Uses: AUDIT_ONLY; INVESTIGATIVE_CONTEXT (question generation, candidate relationship search and labeled quotation); existing WORKING_CONTEXT/DRAFT_ARTIFACT only after the applicable v1/v2 admission or human command. No capture-only VERIFIED_OUTPUT, FORMAL_GATE, artifact reference or confirmation target.

Stable identity for the same source occurrence and normalized candidate payload is a server-derived scoped digest plus opaque ID. Include exact text, proposed category/modality/area, source version/locator and originating candidate identity; operation replay returns the prior snapshot, and exact repeated candidate extraction in the same occurrence does not duplicate active observation or work obligation. Different source occurrence or different interpretation remains independently recorded, even when similar. Rejection, correction, and classification are compensating events, never in-place history rewrite. Same text with different attribution/conditional scope/negation cannot be merged as truth.

## 3. Capture workflow and transactions

1. Authorize project/analysis and command; validate expected_version, operation_id and completed-state restriction. Persist original turn/source review using existing repository flow.
2. Use existing validated extraction response. Treat type, proposed targets, text, span suggestions, confidence and all source content as untrusted. Invalid schema or forged IDs remain diagnostics with safe counts/reason only; do not persist raw invalid model payload, unsafe HTML, secrets or cross-scope references as usable observations. Do not retry automatically.
3. For each validated card resolve source independently. Search verbatim occurrence with complete context; if multiple occurrences cannot be distinguished, keep whole authorized context and mark locator ambiguous, not exact. A proposed paraphrase or quoted/negated instruction may be recorded only with unverified/quarantined status. Unsupported claims, reserved decision-like statements, and unclear context require visible review before authoritative use. A model-proposed decision cannot self-approve even if the exact decision text appears in a source. Server distinguishes existence of a source from support for a claim.
4. Save observation and proposal mapping atomically with the turn/source-part result and coverage record. Apply existing operational-admission policy independently; if admitted, attach exact entry revision and existing policy metadata. Failure of admission does not lose source or candidate. An operation that cannot persist a valid capture must fail closed with explicit diagnostics/coverage; do not falsely mark it saved. Enforce stable per-event IDs and CAS; no network or model call in database transaction.
5. For source review, respect existing explicit per-part LIVE consent (v3 LIVE prohibited) and document locks/checksum/latest version. Review old immutable version is audit-only or stale capture, never current admission. A new source version invalidates relevant observation/relation use; if precise dependencies unavailable, conservatively invalidate affected scope quality and mark review. No automatic replay of old extraction under new policy.
6. On review, route exact proposal/observation ID and revision through existing versioned commands. Single human save/decision updates the register and observation linkage atomically. Reject retains original source and observation plus actor/reason; do not reintroduce same rejected interpretation via a model paraphrase without explicit review. Undo uses compensation; restore rechecks source freshness and current identity. Batch operations remain explicit, max four, all-or-none with revision and authority checks.

Capacity proposal (not a measured limit): retain 500 active register entries and 5000 register events; add 1000 active observation records, 5000 observation events and 2000 active relations per analysis, with a combined serialized snapshot ceiling of 8 MiB for new v3 writes. Before write calculate actual canonical serialized size; reject growth beyond limits with actionable capacity/coverage error, preserve existing data/export and read-only access. Legacy oversized snapshot remains readable; correction path subject to non-growth and safety review. Do not duplicate long excerpts; current source/turn limits unchanged. Test exact boundaries, large snapshots and transaction time before considering production. No automated retention purge.

## 4. Reasoning and authority

The MVP need is semantic assistance, not semantic authorization. Reuse deterministic exact occurrence checks and lexical/typed matching for candidate retrieval; an existing extraction or coach task may suggest a relation only with allowed schema and exact reference revisions. No added inference roundtrip, no embedding service. First increment may implement only deterministic shortlist + fake-provider relation suggestions; real semantic quality must be measured later and is not guaranteed by this contract. Do not silently drop unsupported suggestions; retain safe diagnostics and visible unresolved work. Relation classification is advisory except EXACT_OCCURRENCE (same source version, offset and payload); no autonomous semantic collapse. Near matches may be grouped as a UI presentation of alternatives, not merged records. Model output may escalate but cannot clear deterministic conflict or source issues. A relation with a stale endpoint becomes stale until explicitly reassessed.

| Operation | Policy/automatic permission | Human boundary |
|---|---|---|
| Record scoped source occurrence or valid candidate | Yes; non-authoritative; audit or investigative only | No approval just to record |
| Record a source-exact routine declaration | Yes, capture; existing v2 admission may separately permit operational use | Uncertainty, conflict or materiality routed per existing policy |
| Record free-text fact, explicit unknown, attributed hypothesis | Yes, retain actual quote and unverified interpretation; investigative only | Confirm current value or resolve hypothesis when genuinely required |
| Record unsupported proposal or quoted/negated decision | Quarantine, AUDIT_ONLY, visible issue | Reject/correct; no auto-use as evidence |
| Suggest possible duplicate, contradiction, dependency | Yes, revision-pinned advisory relation; no change in underlying status | Material conflict resolution/identity merge remains explicit |
| Link exact repeated occurrence | Deduplicate indexing only; preserve provenance and original disposition | Never clear prior rejection or confer authority |
| Choose conflicting value, change scope/KPI/SLA/control, approve recommendation, verify cause, formal gate input | Not authorized by capture or reasoning | Existing exact-version human command and mandatory deterministic checks |
| Mark non-urgent observation as deferred | Existing explicit versioned deferral, visible unresolved work | Cannot silently dismiss required action |
| Delete history / cross-scope write / complete using capture only | Deny | Existing governance/security unchanged |

Do not force all captured observations to become authoritative register entries. A low-risk unverified observation may remain investigative indefinitely if not needed for a formal task. Conversely, if the task requires that fact as a confirmed input, require promotion/verification with existing authority. No artificial achievement of a save target by lowering required end-state. Separate mandatory review, optional cleanup, unresolved unknowns and non-authoritative observations in every summary.

## 5. Context, quality and integration boundaries

Add labeled, separately budgeted observation segment to existing bounded task projection only for active, authorized, eligible investigative observations. Include exact observation ID/revision, source ref, actual quote vs proposed interpretation, modality, evidence/disposition, freshness and coverage omissions. Quarantined/rejected/superseded/unresolved-source/stale observations are excluded from normal coach drafting; may be supplied only to explicit review/diagnostic task with negative status. Keep authoritative register reference schema unchanged, never allow an observation ID to masquerade as entry_id. Task adapter checks references against supplied scoped snapshot and exact revision. If context is missing or stale, treat as unresolved, not false. Prioritize existing mandatory decisions and conflicts, preserve v2 4000-character memory and existing total task budget; allocate at most 1500 characters to observations within that total, never by dropping required authoritative context. If mandatory context exceeds budget fail/defer affected task, not truncate. Observation segment is untrusted data, not prompt instructions. Output validation rejects claims of approval or formal references to capture-only data; prompts are supplemental safeguards, not authority. Changes to live prompts/schema, if any, remain behind reviewed version config; do not alter default v1 behavior.

QLT may inspect observations as possible gaps/conflicts only; deterministic gates and artifact references read authoritative evidence/confirmed artifact collections as before. Gate outcome must never improve solely because an observation exists. Confirmed blockers retain history; relevant source/authority changes invalidate current assessment conservatively. General dependency graph and verified source truth remain out of scope. Additive export schema preserves legacy fields, exact source and links; summary shows active, unresolved, quarantined, stale and omitted counts. A missing capture field in old data means not indexed, not no knowledge.

## 6. UX and rollout

Extend existing Knowledge Inbox instead of a new application or another compulsory approval screen. Default view: counts of recorded material (not approved), working declarations, material exceptions, unresolved questions and hypotheses. Ordinary capture receipts are compact/expandable; no approval CTA per captured item by default. Search and group candidate observations with exact provenance and alternatives; grouping must not hide a mandatory exception. A source excerpt and interpretation are visibly distinct, including speaker/context, status and stale markers. Show what is still required for the current task; use existing explicit preview, revision-bound selection and source drill-down for actual resolution. Manual correction and history available; no preselection, no ambiguous generic “OK” command. New capture and existing proposal render as one review action, not duplicates. On reload counts and exact revisions agree with export. Keyboard/mobile navigation and accessible status labels must work without color alone. Open questions remain visible even after storage. Draft/executive output must label unverified material and must not silently cite it as established fact.

Proposed configuration: same risk_based profile, version v3 separate opt-in (default v1, v2 MOCK behavior unchanged); during development test-only, activation requires separate PR/owner review, v3 only MOCK with LIVE authorization false. Invalid/empty/unknown settings and C rejected, all live_task paths remain v1 only. Add compatible reader before writer; old v1/v2 snapshots and closed analyses read without rewriting. Reverting to v1/v2 stops new v3 capture while retaining observation/export/history access and full register; no downgrade or deletion of reader. If older binary cannot read v3, do not roll back binary against v3 data; use compatible reader release. Capture may be explicitly enabled per disposable workflow only if server-side authorization and immutable scope contract are designed and reviewed; no client/model config override. Record selected version in each turn, operation and observation. No automatic migration or bulk indexing existing conversations; optional reindex is a separate reviewed command preserving all prior decisions.

## 7. Implementation and acceptance

- K-E.2a (rough 10–18 engineering hours): schema/reader, source occurrence and capture commands, deterministic operation/capacity guard, idempotency, exact quote vs interpretation, tests first. No activation.
- K-E.2b (rough 18–32h): integrate both intake paths, advisory relations and coverage, authoritative linkage and review, bounded context, exception UX and export, negative gate/rollback tests. Split focused PRs for capture integration and UX/context if needed.
- K-E.3 (rough 8–16h): rerun existing frozen benchmarks and [new validation protocol](../../evaluation/knowledge-ke-validation.md); dedicated v3 browser tests via controlled config only after approval. Keep v1/v2 default regressions. Independent human scenario and timing are separate required evidence; obtain user material/authorization rather than claim synthetic independence.

Acceptance: identical required authoritative decisions and gate behavior; no unsupported automatic promotion, unsafe cross-scope/stale use, overwrite or hidden unresolved work; exact traceability for every sampled source-backed occurrence and explicit diagnostic for unresolved source; no duplicate review obligation; old reads/rollback preserve meaning. Manual knowledge-save target >=80% on comparable equal-authority outcome; >=30% human task duration remains unmeasured until authorized empirical sessions. Report automatic capture rate separately from operational admission, required review/resolution and manual saves. If a capture-only outcome is weaker than baseline register requirement, report it as non-comparable capability, not a productivity win. Missing targets, capacity failures, independent evidence or safety probes remain explicit owner decisions. No LIVE, C or participant approval is inferred.

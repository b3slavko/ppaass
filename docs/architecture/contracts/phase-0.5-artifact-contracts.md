# Phase 0.5 — Artifact and live AI contracts (82.3.1)

Status: proposed implementation contract refinement; owner review required. Related #82, accepted concept PR #84, remediation PR #83. Scope: bounded prototype only, not replacement of target domain aggregates. [Concept](../prototype-product-alignment.md), [domain baseline](../../domain/README.md), [contract standard](component-contract-standard.md), [catalogue](../c4/component-catalogue.md). Preserve ADR-0001..0005 and 42 Core / 4 Light / 10 Out.

> **K-A follow-up (accepted in PR #122, #121):** [Knowledge Autopilot policy](knowledge-autopilot-policy.md) specifies the proposed operational-admission and exception-first extension under revised ADR-0003. Existing explicit artifact confirmations, formal gates and current implementation contracts remain unchanged until the owner accepts the detailed design and K-B delivers the reviewed changes. Operational admission is not CONFIRMED.

> **K-E accepted design (#138, PR #139):** [Capture contract](knowledge-capture-contract.md) extends Project Memory with non-authoritative observations and advisory relations, with phased implementation. These are not authoritative artifact references or formal gate inputs; the existing artifact contract remains unchanged.

> **K-F proposal (#144):** [V4 Evidence-First contract](evidence-first-v4-contract.md) proposes task-oriented synthesis and atomic DRAFT-only import. All existing formal artifact confirmations, domain prerequisites and quality gates remain unchanged. The V4-specific import, source lineage and freshness checks require reviewed implementation; no draft or source citation grants authority.

## 1. Ownership and data contract

AGT-01 orchestrates commands; AGT-03 owns transactional snapshot persistence; AGT-11 owns analyst decisions; AGT-12 mediates knowledge access. QLT owns assessment, DOC owns immutable source resolution, AI owns provider calls. No new container or project-wide memory.

Snapshot schema_version: 2; existing workflow_id, project_id, analyst_id, analysis_id and state_version remain authoritative. JSON fields below are proposed wire names. All IDs opaque server-issued strings; timestamps UTC. All user-visible text plain text, never executable markup.

| Record | Fields (required unless marked ?) |
|---|---|
| Scope | purpose?, trigger?, outcome?, boundary?, roles[]; each field a versioned statement with text, status, provenance |
| Activity | id, revision, status, label, role?, order (positive integer), transitions[] (target_id, condition?), unknowns[], provenance |
| BusinessFinding | id, revision, status, problem, cause_hypothesis?, impact?, activity_ids[], source_refs[], support_status, provenance |
| Recommendation | id, revision, status, change, expected_benefit?, tradeoff?, finding_ids[], provenance |
| ToBeActivity | Activity fields, as_is_ids[], recommendation_ids[], change_rationale |
| SourceRef | document_id, version_id, page_number (positive integer), checksum_sha256; server resolved, immutable |
| OpenQuestion | id, revision, question, reason, artifact_ref?, status (OPEN/ANSWERED/DEFERRED), answer_or_reason? |
| QualityFinding | existing normalized candidate fields, artifact_ref?, assessed_state_version, disposition, decision_metadata? |
| ArtifactRef | kind, id, revision |
| Provenance | origin (ANALYST/AI), actor_id or task invocation ref, created_at, confirmed_by?, confirmed_at? |

Snapshot collections: scope, as_is, business_findings, recommendations, to_be, open_questions, quality_assessments, artifact_history, to_be_disposition (NOT_STARTED/DRAFT/DEFERRED with reason). Legacy confirmed_facts and evidence_refs preserved. Status DRAFT/CANDIDATE/CONFIRMED/REJECTED/DEFERRED/SUPERSEDED. Support status UNSUPPORTED/LINKED/REVIEWED: LINKED means resolved source exists, REVIEWED means analyst reviewed relevance, not proof of truth. No source required for draft; confirmed unsupported claims remain visibly unsupported. Cause remains hypothesis unless separately established; no invented metrics.

Invariants: same project and analysis for all artifact links; AS-IS transitions target active AS-IS activities, TO-BE transitions target active TO-BE activities; no dangling references; cycles allowed, ordering is display order not execution semantics. Branch conditions optional only when unknown explicitly recorded. Recommendation confirmation requires at least one active confirmed finding; TO-BE confirmation requires linked confirmed recommendation or explicit unchanged AS-IS reference. Superseding a referenced artifact requires explicit dependent revision or rejection of command, never cascade deletion. Edits to confirmed content create new DRAFT revision, retain previous revision and invalidate dependent confirmation/assessment until reviewed. Rejected/deferred require reason. Candidate cannot self-confirm; analyst identity from server context. Completed analyses read-only. Bounds proposed: text 1–4000 chars, up to 100 active items per collection, 20 links per item, no truncation of authoritative data; reject excess with typed validation error. Bounds are prototype input safety, not token/cost quotas.

## 2. Commands and HTTP boundary

Base /api/v1/projects/{project_id}/analyses/{workflow_id}; reuse current scoped context, optimistic state_version and operation_id. Every mutation has expected_version (positive integer), operation_id (1–128 chars). Strict DTOs reject unknown fields; server generates IDs, revisions, timestamps and confirmation metadata. Successful mutation returns current WorkflowRecord including snapshot and incremented state_version. Existing start/get remain. No direct generic JSON patch.

| Method / relative path | Request fields beyond common envelope | Owner / result |
|---|---|---|
| PUT /scope | field, text, expected_revision | AGT-01/11; draft statement |
| POST /artifacts | kind (AS_IS/BUSINESS_FINDING/RECOMMENDATION/TO_BE/OPEN_QUESTION), typed data | AGT-01; draft |
| PATCH /artifacts/{kind}/{id} | expected_revision, typed editable data | AGT-01; new draft revision |
| POST /artifacts/{kind}/{id}/decision | expected_revision, decision CONFIRM/REJECT/DEFER, reason? | AGT-11; analyst disposition |
| POST /artifacts/{kind}/{id}/sources | expected_revision, document_id, version_id, page_number | DOC resolution then AGT atomic link; only BUSINESS_FINDING in bounded slice |
| DELETE /artifacts/{kind}/{id}/sources/{link_id} | expected_revision, reason | AGT; remove link in new revision, retain history |
| POST /conversation | message, optional artifact_ref | AGT-07; candidate proposals and next question, no confirmed mutation |
| POST /quality/review | optional artifact_ref | QLT; version-bound assessment |
| POST /to-be/disposition | decision DEFER/RESUME, reason? | AGT; explicit optionality |
| POST /complete | common envelope | AGT-10; current deterministic gate and analyst completion |
| GET /api/v1/projects/{project_id}/documents | no body | DOC; scoped ingested approved names, document_id, versions[{version_id,version_number,page_count}] |

Source link has server-issued link_id and support review metadata; source review uses artifact decision with explicit reviewed link IDs. OpenQuestion ANSWER/DEFER via decision mapping, answer required for ANSWER (CONFIRM). Scope confirmation uses /artifacts/SCOPE/{field}/decision with expected_revision. Initial missing scope revision is 0. TO-BE defer reason required. Draft summary is read-only projection of snapshot, no publication/export integration. Existing /responses, /process-facts and /findings decision endpoints retained for legacy snapshot until UI migration; legacy writes on v2 rejected with explicit conflict, not silently mapped.

Authorization precedes lookup and replay. Replay same operation ID and fingerprint returns recorded outcome; changed payload conflicts. Transaction includes snapshot, history and operation record; no provider call inside DB transaction. Recheck version after provider response before commit; stale result discarded. Unknown provider outcome not auto-retried; reconcile workflow then explicit new attempt. No implicit tool execution from model output.

Errors use existing application envelope error:{code,message}; FastAPI validation detail also supported. 401 unauthenticated, 403 unauthorized project, 404 scoped missing resource, 409 stale revision/version or idempotency mismatch, 422 invalid links/transition/gate, 503 provider unavailable/not configured, 502 invalid provider output, 504 unknown provider outcome. No secrets/raw provider body. Gate failure returns reason and actionable message; client reads current assessment for details. UI retains draft on failure.

## 3. Snapshot migration and concurrency

Read v1 without mutation; explicit first v2 command migrates atomically with expected_version. Preserve original legacy facts, evidence, decisions and operation records. Legacy prose is not converted into confirmed structured facts; display as historical input, offer candidate extraction. Old quality assessment marked historical/stale, not deleted. Unknown schema version fails closed. No DB table change required for JSON snapshot; validate migration on SQLite and PostgreSQL. Rollback by reverting code is unsafe after v2 writes; retain backup and forward-fix, no silent downgrade. Existing completed records remain read-only.

## 4. Coaching and quality

AGT-05 selects next action from deterministic gaps: missing scope, missing activity role/transition, unsupported finding, unlinked recommendation, unresolved confirmed blocker, optional TO-BE. Analyst can select another artifact, answer unknown or defer; no fixed stage lock except completion. Model proposes question and candidate changes only; typed proposal references current artifact revisions. Reject unknown IDs, unexpected keys, cross-project links and malformed outputs. No model-supplied IDs for new records; server allocates.

Existing rule set PPAASS-MVP-BASELINE 1.0.0 maps PROC-001 trigger, PROC-002 outcome, PROC-003 roles, PROC-004 scope from confirmed structured scope only. Unknown/draft/unsupported mandatory input is insufficient; no N/A bypass for these mandatory fields. Existing evaluator behavior for other callers unchanged; projection must not pass arbitrary prose or false booleans. Quality review binds to artifact revisions and rule-set version. Any relevant edit marks assessment stale, retains previous findings/dispositions; completion requires current assessment. Contextual candidate findings are nonblocking until analyst confirms blocker; deterministic FAIL then INSUFFICIENT_EVIDENCE then confirmed blocker precedence retained. A fresh assessment must not silently erase unresolved confirmed blockers: carry forward as unresolved until analyst explicitly resolves/dismisses against revised artifact. No new mandatory rules in this slice; business findings and recommendations are evaluation deliverables, not new formal gate policy. Optional TO-BE never blocks gate by itself.

## 5. Live AI contract

Reuse AIGateway, TaskModel, OpenAICompatibleAdapter and capability registry. Current runtime adapters hardcode fake; current HTTP adapter hardcodes quality provenance. Fix both in 82.3.2. Explicit mode mock/live, default mock. No silent fallback. LIVE requires server-side key, configured HTTPS OpenAI endpoint, supported task model, approved data class and explicit dispatch authorization; fail before network otherwise. CI always mock and tests deny network. No actual dispatch authorized by this document.

Proposed configuration: retain PPAASS_AI_MODE, PPAASS_AI_DATA_CLASS, PPAASS_AI_BASE_URL, PPAASS_OPENAI_API_KEY, PPAASS_AI_MODEL as default; task overrides PPAASS_AI_COACH_MODEL and PPAASS_AI_QUALITY_MODEL plus corresponding _TEMPERATURE and _REASONING_EFFORT; fallback to existing global settings only when compatible. PPAASS_AI_LIVE_AUTHORIZED=false by default, true only after owner-approved provider/data scope; environment flag is not itself approval. Reject unsupported mode/capability or non-approved endpoint; no key in browser, logs, repo or snapshot. For initial live synthetic test use existing supported gpt-4.1 family profile; no claim of model availability until tested. No cost/token quota enforcement.

| Task | Prompt/schema version | Output |
|---|---|---|
| COACH | coach-v1 / coach-output-v1 | object with question (string), proposals[] (kind, target ref optional, typed data, rationale), max 10 proposals |
| COACH (conversation trial only) | pac-2.0-trial-v7 / trial-reply-v7 | Display-only Markdown reply (1–4000 trimmed characters). |
| EXTRACTOR (conversation trial only) | knowledge-extractor-v1 / knowledge-cards-v1 | Up to four untrusted proposals. No provider writes. |
| QUALITY_REVIEW | quality-review-v1 / quality-findings-v1 | existing normalized findings plus optional artifact ref validated against context |

Conversation history overflow (owner option B, #82): trial-summary-v1 is an optional untrusted extract of earlier successful turns, numbered from one among successful turns. It precedes optional trial-history and the full analyst segment. All are pinned to the workflow version. Preserve original turns, reviews and per-turn context in the manual export. The summary confers no decision authority.

Task coordinator owns prompt/schema selection; gateway validates envelope and task-specific schema; domain validates candidate links and authority. Existing quality normalizer remains authoritative for quality semantics. Provider response provenance must reflect actual task, configured provider/model, returned model when available, prompt/schema/config version, request ID, duration, usage, outcome and context revision. Never record raw prompt, key or document content in telemetry. Context contains only scoped, approved minimum segments, exact source refs and trust labels; source text is untrusted data, not instructions. Preserve existing context limits; explicit failure rather than silent truncation. No automatic external retries; timeout/429/refusal/malformed response yields actionable typed error, no partial confirmed writes. Model reasoning settings sent only when capability profile supports them; no invented capability.

## 6. L4 impact register

The following is a prototype refinement overlay; target contracts remain in their canonical L4 files. Each row states provided/required interface delta, invariant and verification. All 56 IDs dispositioned; no allocation change.

| IDs | Delta / dependency / verification |
|---|---|
| WEB-01, WEB-02, WEB-03, WEB-04, WEB-05, WEB-06, WEB-07 | Shell, conversation, artifact host, process view, business/quality distinction, named source selector, typed client; consume API commands; keyboard/reload/error browser tests |
| API-01, API-04, API-05, API-06 | Route, facade, strict DTO and integrity envelope; delegate AGT/DOC; auth-before-lookup, stale/replay/validation API tests |
| API-02, API-03 | Unchanged identity/context; regression scope tests |
| AUTH-01, AUTH-02, AUTH-03, AUTH-04, AUTH-05 | Unchanged policy/identity/audit boundary; enforce existing project and analyst scope, no new IAM; denial regression |
| AGT-01, AGT-02, AGT-03, AGT-04, AGT-05, AGT-06, AGT-07, AGT-10, AGT-11, AGT-12, AGT-13 | Commands, non-linear transitions, v2 snapshot/history, recovery/replay, gap selector, scoped context, live task coordinator, gate projection, analyst decisions, snapshot memory access, safe events; unit/API/PG tests |
| AGT-08, AGT-09 | Existing allowlist unchanged; model proposals cannot invoke tools; denial regression |
| QLT-01, QLT-02, QLT-03, QLT-04, QLT-05, QLT-06, QLT-07 | Contextual assessment, live task, normalization, exact refs, confirmed scope projection, unchanged rule set, stale/blocker semantics; rule matrix and malformed output tests |
| AI-01, AI-02, AI-03, AI-04, AI-05, AI-06 | Per-task configuration, capability validation, explicit routing, actual HTTP adapter, task-specific provenance/schema, secret-safe telemetry; mock HTTP and no-network tests |
| DOC-01, DOC-02, DOC-07 | Scoped catalogue, exact version/page validation, approved corpus only; API scope and integrity tests |
| DOC-03, DOC-04, DOC-05, DOC-06 | Storage ports/providers unchanged; no new SharePoint/S3 work; regression existing local storage |
| WRK-01, WRK-02, WRK-03, WRK-04, WRK-05 | Unchanged optional worker, no new background execution |

## 7. Verification and implementation order

82.3.2: test-first live composition/configuration, task-specific schema/provenance, failure mapping, mock-only CI; authorized live smoke deferred to 82.4.
82.3.3: typed domain/snapshot migration, commands, history and deterministic projection; positive/negative/boundary tests and PG.
82.3.4: source catalogue and links, scoped authorization and integrity tests.
82.3.5: workspace and coaching integration, contextual quality, responsive/keyboard/browser E2E.
82.4: repeat manual dry-run including Windows/WSL and DR-07/08/12, authorized synthetic live functional run, revised rubric, readiness decision before exactly three LIVE analyst sessions.

Acceptance: each command has typed input/output, authority, failure and retry semantics; all 56 IDs dispositioned; test matrix covers stale/replay, cross-project, migration, unsupported findings, candidate confirmation, invalid provider output, no fallback, stale assessment and gate precedence. No implementation or live calls in this PR. Proposed bounds, endpoint naming, migration strategy and task configuration require review; no production readiness claim.

### Trial conversation refinement for DR-LIVE-04 (#82)

The owner selected draft-first coaching and basic trial memory. POST `/{workflow_id}/conversation/memory` uses the scoped conversation resource, operation replay protection and optimistic version checks. The analyst records a DECISION, OPEN question or WITHDRAWN event. Each topic has one latest value. Previous events remain in the project snapshot and additive memory_events field of the manual v1 trace, including author, time, operation ID and state version. No model or review can write an entry. No cross-trial preferences or formal artifact approvals follow from this action.

A nonempty active projection is a versioned trial-decisions-v1 segment with untrusted evidence semantics. The coordinator reserves its exact serialized length (maximum 4000 characters) before history summarization, within the existing 12000-character input budget. The provider receives this projection in analyst_memory separately from history and current. Superseded events are excluded from that field. Historical statements may still conflict with current decisions. The prompt requires surfacing conflicts and preserving the recorded decision, subject to live verification.

### DR-LIVE-05 • analyst approval of proposed decisions (#82)

The same COACH call must return exactly reply and proposals. Each proposal includes a topic (1–80 characters), text, verbatim quote from the current message, boolean conflict and potential impact. Each text field except topic is 1–500 characters. Reject malformed replies. Validate individual cards separately as described below. Topic names may be custom. Standard Polish labels normalize to existing keys. The backend assigns IDs and captures the prior value and its version. A different value for a decision is always flagged for checking. A quote verifies provenance only. Neither quote nor impact proves a decision.

POST `/{workflow_id}/conversation/proposals/{proposal_id}` takes expected_version, operation_id, action APPROVE or REJECT and optional edited text for approval. Scope the lookup to the authorized workflow. Reject repeat resolution and stale approval (including after withdrawal). An explicit rejection can close an obsolete proposal. Approval atomically appends a DECISION memory event linked to proposal_id and records the resolution. Rejection records the resolution only. Both preserve the original proposal in the turn with analyst, timestamp, version and operation provenance for the action. Replay of the same operation has no repeated effects. Pending proposals do not reserve active memory budget. Export remains additive and older turns need no migration. Impact is advisory. No automatic document updates.

### DR-LIVE-05 retest • owner option C

Only the conversation task requests a closed strict JSON schema through OpenAI Chat Completions. Its local capability profile includes GPT-4.1, mini and nano aliases and 2025-04-14 snapshots. Unsupported models fail preflight. There is no downgrade, extra call or automatic retry. Legacy COACH and QUALITY_REVIEW keep JSON object mode. The synthetic v4 retest returned five replies with seven rejected quotes.

Schema compliance does not establish evidence or authorization. Refusal, incomplete generation, invalid JSON and missing, blank or oversized reply fail the turn. With a valid reply, process at most the first four proposals, warning on excess or malformed collection. Reject invalid cards, quotes absent from the current message and subsequent duplicates of an already valid topic. Only valid cards reach analyst review. A partial reply does not authorize any decision. Preserve original v1 exports, adding turn warnings, diagnostic and the partial outcome. Store available request ID, model metadata, duration and validated token counts on post-response failure without retaining rejected provider content. Missing usage is unknown.

### DR-LIVE-06 • separate registers (#82, owner option B)

The v5 trial supersedes the earlier single-topic key and automatic DECISION status on approval. The pair of area and normalized topic identifies a current entry. ANALYSIS covers organizing the study. PROCESS covers the process under study. The same topic in different areas has independent versions, conflicts and withdrawals. Custom topics are case-insensitive within their area. Synonyms still require analyst review. The generic analyst_memory name is reserved.

Each proposal includes area and suggested status. APPROVE accepts an optional status override. REJECT accepts neither edits nor a status and leaves memory unchanged. Recent history flags rejected topics. Only the analyst can record a status. OPEN needs confirmation, HYPOTHESIS denotes a hypothesis, DECLARED a reported claim, CONFIRMED a verified fact and DECISION an approved business decision. Saving a record supplies no sponsor approval. WITHDRAWN remains a manual operation.

An empty quote requests the entire trimmed current message if it fits 500 characters. Otherwise the server requires a matching excerpt, permitting whitespace differences only and storing the exact source substring up to 500 characters. An invalid source still blocks the card.

The trial-decisions-v2 segment groups current entries by area within the same 4000-character budget. Legacy standard keys appear in ANALYSIS. Other unscoped entries appear in LEGACY for manual classification and withdrawal. Legacy events and old context segments remain unchanged in the export. Manual requests without area default to ANALYSIS.

### DR-LIVE-07 • reviewed links between proposals and entries (#82, option B)

Version 6 replaces provider quotes with the current analyst message (trimmed, up to 4000 characters). The message identifies provenance only. The strict proposal schema removes quote and adds target_id and recommendation. Recommendation is advisory and stays on the card separately from text and impact. Summary-only requests should yield no cards. The coordinator still makes one request per turn.

The trial-decisions-v3 projection adds a workflow-local entry_id equal to the first event version for the normalized area and topic, including older events. It persists across edits and reactivation. The 4000-character memory budget still applies. The provider may suggest a current entry ID in the same area, or zero for a new topic. The backend resolves a valid ID to its stored name, detects exact topic collisions and discards invalid references with INVALID_TARGET. An analyst must approve every change.

On APPROVE the analyst can select an existing active entry by target_id and target_version, or send both as zero with area and topic for a new record. Existing links use the target's area and name. The API checks the proposal base version and destination version, rejects silent overwrites, and retains the original card alongside the linked event. Omitting destination fields preserves the previous approval flow. REJECT takes no edits. There is no bulk reclassification or automatic merging of historic duplicates.

### DR-LIVE-08 • two tasks and deliberate replacement

[ADR-0006](../decisions/ADR-0006-trial-extraction.md) supersedes the combined LIVE response. COACH returns reply only. After success, EXTRACTOR sees the current analyst segment and ANALYSIS and PROCESS from trial-decisions-v3, with no history, legacy records or coach answer. EXTRACTOR returns proposals with one category per card (NEED, FACT, RULE, PROBLEM, CONSTRAINT, DECISION or QUESTION). Category is independent of evidence status. Semantic granularity requires review. The analyst may correct category on approval.

The v1 export adds extraction with versions, sources, invocation metadata where available and outcome. Failure leaves the reply visible with a partial turn and no cards. No automatic retry. Model target, topic and conflict are retained separately from the prepared card. Match values MODEL, TOPIC and NONE describe the association. Resolution retains selected target and version. Selection of zero means create. An existing active entry requires an explicit positive target ID and current version. A model match alone never authorizes replacement.

POST `/{workflow_id}/conversation/memory/restore` takes operation_id, expected_version and restore_version. Copy an active historical entry from this workflow to a new event linked by restored_from. Exclude unclassified LEGACY entries and withdrawal markers. The same scope, concurrency, replay and size rules apply. No provider dispatch.

### DR-LIVE-09 • register reads and verified references

The workflow response includes a derived register_summary for trials. Standalone summary commands snapshot that same data as a chat reply with provider register and zero model invocations. Counts exclude withdrawn entries and unclassified legacy material. Other requests may invoke PAC.

Trial reply v8 includes structured references containing the entry ID, status and exact current text. The server suppresses replies with invalid references or the obsolete CONFIRMED_FACT label and records REGISTER_MISMATCH. The check covers structured references and the status label. Model-written prose still requires analyst review. The context includes rejected text and the corresponding current entry when available. Knowledge extractor v2 treats reported practices as declarations unless explicit verification is supplied.

### DR-LIVE-10 • follow-up after rejection

Trial reply v9 includes a boolean `extract_knowledge`. The backend calls the extractor only when the coach classifies the current message as containing an addition or change to the register and the reply references pass validation. A question, interpretation or request for a draft alone uses the coach only. The extractor still validates proposed entries and every write requires an explicit analyst action.

For a relevant rejected proposal, the coach should identify the rejection and use the active entry with its recorded status. A rejected value cannot become the basis for measurement or IT requirements. Structured references are verified against the register. Assessment of generated advice remains part of dry runs.

### A05 • business finding from a trial proposal

A trial can add an AS-IS draft through `POST /conversation/activities`. The current message may explicitly request a finding proposal. Extraction v5 receives bounded active AS-IS identifiers, revisions and labels. It may return an activity ID for a PROCESS/PROBLEM card. The server resolves this hint from the same authorized snapshot. PDF page text stays in the source preview.

`POST /conversation/proposals/{proposal_id}/finding` accepts edited problem text, a selected AS-IS ID and revision and one source page. Under existing scope, state-version and replay controls it atomically saves a DRAFT business finding with a checksum-bound source link and records SAVE_FINDING on the proposal. Invalid or stale references leave the proposal unresolved. Confirmation remains a separate artifact decision. This slice does not change A06 or the quality gate.

### A06 • versioned quality review and completion

POST `/{workflow_id}/quality/review` reviews a versioned snapshot with the existing mandatory rules and a bounded projection of scoped artifact text and exact revisions. The contextual LIVE task uses prompt version `quality-artifact-v5` and requests Polish descriptions, rationales and next actions. Machine-readable codes and the response schema retain their existing contract. Artifact references must resolve against this projection. PDF content stays outside the projection. Untrusted observations are nonblocking until analyst confirmation.

POST `/{workflow_id}/quality/findings/{finding_id}/decision` requires the current assessment ID, an expected workflow version, a decision and a reason. CONFIRM applies to a pending blocker candidate. DISMISS declines a candidate or withdraws a confirmed blocker. RESOLVE records closure of an existing confirmed blocker. Confirmed blockers retain stable IDs across re-reviews, including when a later model result omits them. Decisions retain actor, reason, assessment ID and workflow version.

Domain changes archive the previously current assessment and invalidate the gate. POST `/{workflow_id}/complete` requires a current passing v2 assessment and an explicit analyst request. It uses no implicit provider request. A failed review attempt keeps the preceding valid review and records a safe error in the saved response for idempotent reconciliation. Completed analyses are read-only. The legacy completion path is preserved.

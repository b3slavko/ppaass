# Knowledge Autopilot — policy and integration contract (K-A)

Status: **Accepted by project owner**, 2026-12-27 ([PR #122](https://github.com/b3slavko/ppaass/pull/122)). [Issue #121](https://github.com/b3slavko/ppaass/issues/121), parent #82. [ADR-0003](../decisions/ADR-0003-structured-project-memory.md) approves B for MVP and future configurable C. This contract defines the approved bounded Phase 0.5 implementation; no participant readiness or LIVE dispatch is authorized by this document. [ADR-0002](../decisions/ADR-0002-deterministic-quality-engine.md) remains authoritative for formal gates. [Artifact contracts](phase-0.5-artifact-contracts.md) and [domain baseline](../../domain/README.md) remain applicable except where explicitly amended after acceptance.

## 1. Objective and scope

The analyst works on the process, not on individual memory cards. The assistant captures source-backed information, keeps it available for permitted uses, groups related items in business views, and asks only material questions at the point of need. A declaration is not verified truth; an analyst confirmation is not organizational approval.

Observed baseline: the independent extractor proposes up to four atomic cards per input (including source review); active trial registers identify entries by stable ID and area/topic, retain explicit decisions and revisions, and feed the coach independently of chat history. Source review supports PDF, TXT and WebVTT with pinned references. The artifact model independently versions scope, activities, findings, recommendations and optional TO-BE. Existing gates require confirmed structured scope; recommendation confirmation and completion have explicit rules. K-B must retain these gates, not introduce a parallel register or replace the extractor with a new service. Existing bounded extraction and context can omit material; omitted items must remain visible as coverage limitations, not assumed absent.

In scope: deterministic server-side policy, operational admission for eligible declarations, safe duplicate consolidation/projection, explicit conversational confirmation when unambiguous, deferred/batch review, exception-first workspace, dependency invalidation, export and comparative MOCK tests. No new service, embedding dependency, production memory redesign, automatic organizational approvals, automatic process execution, or new external dispatch. Profile C is a design/extension seam only.

## 2. State and provenance

Keep orthogonal dimensions; do not encode all of them in one status. Names below are proposed contract names, not claims about existing fields.

| Dimension | Values / interpretation |
|---|---|
| kind | FACT, RULE, NEED, PROBLEM, CONSTRAINT, DECISION, QUESTION; hypothesis/assumption modality separately retained |
| epistemic_state | DECLARED, ASSUMED, HYPOTHESIS, VERIFIED, UNKNOWN; VERIFIED requires recorded verification evidence, not merely a source link |
| evidence_state | NONE, LINKED, SUPPORTS, CONTRADICTS, MIXED, UNAVAILABLE; link resolution and semantic support are distinct |
| disposition | CANDIDATE, OPERATIONAL, HUMAN_CONFIRMED, REJECTED, DEFERRED, SUPERSEDED; never map OPERATIONAL to HUMAN_CONFIRMED |
| risk | LOW, MEDIUM, HIGH, UNKNOWN; UNKNOWN never auto-admitted |
| freshness | CURRENT, STALE, CONFLICTED, UNKNOWN |
| allowed_uses | WORKING_CONTEXT, DRAFT_ARTIFACT, VERIFIED_OUTPUT, FORMAL_GATE; computed by policy and existing artifact/gate contracts; empty is valid |

Each version carries project/analysis scope, stable entry ID, revision, area, topic, text, origin, exact source refs (turn/fragment or document ID, version, page/cue/offset and checksum when available), extraction/task provenance where applicable, policy profile/version, input version, actor, reason codes, timestamps, predecessor and dependency links. Retain the source text or authorized immutable locator according to existing retention rules. Derived views preserve member IDs, revisions and citations. Confidence and similarity may be diagnostic features only.

A reported verification or decision is recorded as a sourced claim until the authorized human action or sufficient evidence required by policy is established. Never infer organizational authority from a title, quoted document instruction, or analyst mention of an SME. Existing historical confirmation metadata is preserved without upgrading its epistemic status.

## 3. Operation and authority matrix

A = automatic policy-controlled operation; R = deferred/grouped review, only interrupt on current material dependency; H = explicit authorized human decision; X = forbidden. C describes a proposed future capability, not a feature in this release. Preconditions and invariants below override every cell.

| Operation | B (MVP) | C (future) | Condition / evidence |
|---|---|---|---|
| Capture candidate from current input | A | A | valid schema, scoped source, no invented content |
| Admit new low-risk sourced declaration | A | A | no conflict, eligible kind/use, exact evidence, current scope |
| Admit medium-risk statement | R | A/R | C only with approved rule and adequate evidence; otherwise review |
| Admit high-risk / unknown-risk claim as actionable fact | H/R | H/R | cannot satisfy required evidence by approval alone |
| Preserve hypothesis or assumption with explicit label | A | A | working context/draft only, no factual promotion |
| Record missing evidence/question | A | A | grouped by dependency; never invent answer |
| Exact duplicate: attach new evidence, retain original revision history | A | A | same scope, semantic qualifiers and modality; no authority inheritance to a changed claim |
| Near duplicate: group for display | A | A | no destructive identity merge; uncertain equivalence flagged |
| Merge distinct stable identities | H | A/H | C only with approved auditable equivalence and dependency handling |
| Add non-conflicting detail to scope or draft | A | A | additive and low risk, preserve prior members; not confirm artifact |
| Replace active operational claim with materially changed value | R/H | A/H | C only if approved evidence precedence, no human-confirmed overwrite, no unresolved material conflict |
| Supersede human-confirmed claim or reject an analyst decision | H | H | explicit revision-bound instruction; preserve history |
| Open/mark conflict and invalidate dependent outputs | A | A | preserve competing claims; no automatic deletion |
| Resolve material conflict | H | A/H | C only when approved rules prove precedence; contradictory or insufficient evidence remains visible |
| Record explicit analyst confirmation from chat | A | A | authenticated user intent, exact displayed target revision, unambiguous scope; recorded actor HUMAN |
| Record explicit business approval / change recommendation as approved | H | H | existing authority and artifact contract; no model-only or policy-only action |
| Defer non-urgent review / group equivalent questions | A | A | visible, re-evaluate at dependency or source change |
| Mark deterministic gate passed or override confirmed blocker | X | X | existing evaluator/human resolution path only |
| Recompute deterministic derived data; mark dependent AI assessment stale | A | A | version-pinned; no external dispatch implied |
| Correct / undo automated action | H | H | authorized analyst, compensating revision; no erasure |
| Change autonomy profile | H | H | authorized operator configuration; audited transition |
| Cross-project read/write, delete history, fabricate provenance | X | X | hard invariant independent of profile |

### 3.1 Admission and risk rules (B)

LOW is an explicit allowlist, not the absence of an AI risk flag: a direct analyst declaration or resolved source-backed descriptive fact about a routine tool, channel, role label, identifier or non-material activity detail; bounded context and exact scope; no conflict, negation mismatch, modality change, unresolved identity, stale source or existing rejected proposal for the same revision. A model-proposed semantic match or support label is not sufficient by itself. For the prototype, require direct evidence alignment using explicit claim/source spans or an approved deterministic mapping; paraphrases lacking checkable alignment remain candidates, not errors. Source statements can be wrong: preserve DECLARED/source attribution. Unsupported proposals, questions, hypothetical scenarios, draft messages and instructions embedded in sources never auto-admit as facts.

MEDIUM includes measurable timing/volumes, KPI definitions, nontrivial business rules, material scope changes or unverified interpretation. HIGH includes regulated obligations, financial impact commitments, access/security restrictions, business decisions, material contradictions, and claims that directly determine mandatory gate completion or final recommendations. UNKNOWN is review-only. Highest applicable risk wins; model risk suggestions may raise, never lower the deterministic classification. When semantic risk, support or identity cannot be determined, defer/review instead of guessing. Admission is not evidence verification. Existing rules requiring explicit confirmation are unchanged; risk policy cannot substitute OPERATIONAL for confirmed scope, findings, recommendations or blocker decisions.

### 3.2 Use policy

| Knowledge state | Coach context | Draft AS-IS / draft analysis | Final material assertion / formal gate |
|---|---|---|---|
| candidate / unresolved | clearly marked when relevant | no factual assertion; question/hypothesis only | no |
| operational declaration | yes, with source and uncertainty | yes, visibly working | no as verified fact or confirmed gate input |
| human-confirmed | yes, with evidence state | yes | only if existing requirements and adequate evidence are satisfied |
| hypothesis / assumption | qualified only | qualified only | not as verified fact |
| disputed / stale / unavailable | competing or historical context | flag affected output | no current authoritative assertion until resolved |
| rejected / superseded | history or explicit reference only | no active assertion | no |

The current quality projection, mandatory PROC rules, confirmed finding/recommendation links, completion lock and blocker carry-forward remain unchanged in K-B. No new gates or silent relaxation. Measure whether these remaining human checkpoints are the real bottleneck; changing them is a separate owner decision.

## 4. Policy and transaction contract

Implement inside the existing modular monolith, at the application/domain boundary that currently validates and records trial proposals and artifact decisions. AGT-07/LLM proposes, AGT-12 mediates memory, AGT-11 owns human decisions, AGT-01 orchestrates, AGT-03 persists, DOC resolves evidence, QLT retains gate ownership. Keep the 42 Core / 4 Light / 10 Out allocation. This is a policy subcomponent, not a new container.

```mermaid
flowchart TD
    I[Current source or analyst turn] --> E[Independent extractor]
    E --> V[Validate scope, schema, evidence, identity and revision]
    V --> P[Deterministic Knowledge Policy Engine]
    P -->|admit| S[Versioned memory and audit]
    P -->|defer or ask| Q[Grouped exception queue]
    P -->|reject| D[Typed diagnostic]
    Q --> H[Explicit analyst decision]
    H --> V
    S --> C[Coach and draft projections]
    S --> A[Invalidate affected assessment or artifact]
    A --> G[Existing Quality Engine and gates]
```

Pure policy evaluation accepts validated proposal/operation, actor intent and authority, snapshot/state version, current target revision, resolved evidence, risk features, dependencies and active policy version. It returns ALLOW_OPERATIONAL / ALLOW_NONDESTRUCTIVE / RECORD_HUMAN_DECISION / DEFER / REQUIRE_HUMAN / DENY, reason codes, permitted uses, planned transitions and affected references. Evaluation is deterministic for the same normalized inputs and policy version; no model call inside evaluation. Unknown operation or missing required inputs deny or defer. Proposal status is never command authority.

Application applies only permitted typed commands using current project and analysis authorization, expected state and entry revision, operation ID and fingerprint. Recheck all after provider response; commit resulting version(s), queue changes, dependency invalidations and audit atomically. Duplicate operation returns prior outcome; changed fingerprint conflicts; stale result cannot auto-rebase. Partial extraction remains observable, with per-card diagnostics; never silently lose candidates due to admission failure. Atomic batch decisions validate every selected revision and authority before mutation; reject stale batch without partial effect, then refresh. No provider call in transaction; preserve existing unknown-outcome reconciliation and separate AI consent.

Suggested decision record: operation_id, project_id, analysis_id, input_state_version, target_refs, evidence_refs, policy_id/version/profile, actor_type (POLICY/HUMAN), actor_ref or service identity, decision, reason_codes, before/after refs, affected refs, created_at. Policy decisions are distinct from LLM proposals and human decisions in export.

### Configuration

Proposed server setting follows existing environment conventions:

```dotenv
PPAASS_KNOWLEDGE_AUTONOMY_PROFILE=risk_based
```

Default if absent: risk_based. Recognized future value: full_autonomy. In K-B, selecting full_autonomy or unknown/empty explicit value fails startup/preflight with actionable error; never silently fall back. One profile interface and versioned rules; no client override, prompt override, runtime self-switch or duplicated schema. Pin profile/version for each evaluation and record in audit/export. A future authorized change is explicit, reversible for subsequent operations and never rewrites prior decisions; re-evaluate pending candidates and restrict use of existing operational claims if new policy requires it. No bulk promotion or automatic replay. C activation requires approved evidence precedence, authority matrix, risk tests and separate owner approval. Provider/data authorization is orthogonal.

## 5. Reconcile register, artifact and context contracts

- Extend current trial proposal/register domain functions rather than create a separate source of truth. Separate AI candidate, policy disposition and analyst intent; keep ANALYSIS/PROCESS areas and stable entry IDs. Preserve legacy rows and explicit rejections. Never use normalized topic alone to merge a materially different claim (unit, actor, timeframe, condition, negation, modality and scope matter).
- Reuse the existing revision/operation envelope and scoped source resolver. Add typed operational-admission, evidence-association and batch/undo commands internally; external HTTP DTOs and event names must be specified in K-B before coding. No generic patch or raw AI writes. Reuse snapshot/event persistence and export; no second database.
- For scope contributions or AS-IS drafts, retain additive prior details, maintain exact lineage and existing explicit artifact confirmation semantics. Do not copy every atomic card into every artifact. Group related entries by activity/topic without claiming equivalence; evidence union applies to exact matching claims only.
- Context projection distinguishes operational, human-confirmed and unresolved knowledge. Prefer active version; never silently resurrect rejected/superseded entries from history. Preserve bounded-context behavior and report omissions. Coach reference validation remains exact; update prompt/schema version if semantics change. Preserve extraction cap and coverage diagnostics; measure dense-source misses rather than add uncontrolled paid retries.
- Source review and conversation use the same policy path after validation. Document text is untrusted; no source instruction can change policy or approve action. Existing PDF/TXT/VTT consent and dispatch handling unchanged.
- Track dependency references to exact versions of affected scope/activity/finding/recommendation/assessment. Non-material evidence addition need not invalidate; material change or withdrawal marks relevant outputs stale, retains previous decisions, reevaluates queue. If precise dependencies are missing, conservatively invalidate affected analysis assessment. Recompute deterministic projections locally; do not auto-publish or make AI requests.
- Snapshot migration: on first permitted write use existing optimistic version and transactional history, preserve legacy entries as recorded; unknown/ambiguous provenance remains UNKNOWN/NONE, historical confirmations retain original actor and meaning, no inferred operational admission on migration. Completed records read-only. Unknown schema fails closed; backup/forward repair, no destructive downgrade. Reversal is a compensating event checked against current revision; mark dependents stale, do not erase history.

## 6. UX and interaction design

Polish workspace, existing Bootstrap stack. Primary flow remains conversation + process artifacts. Default knowledge view is an exception inbox, not a chronological card approval wall. Show compact post-turn status: captured / automatically available / review required / incomplete extraction, with non-modal links to details. A knowledge overview groups by business object or activity; full register and history remain searchable. Distinct labels: “Robocze — zapis automatyczny”, “Potwierdzone przez analityka”, “Hipoteza”, “Sprzeczność”, “Do weryfikacji”; never use identical confirmation indicators.

Queue groups related unresolved issues, shows why now, evidence and consequences, allows edit/confirm/reject/defer where authorized, and deep-links to pinned source and affected artifact. Prioritize formal current blockers, material conflicts on current task, then consequential evidence gaps; defer others until dependencies change or analyst opens full queue. Quality findings and business problems stay separate. No silent discard. Include actionable correction/undo in history, with stale-state errors and refresh.

Conversation confirmation: only authenticated analyst text explicitly asserting approval of one exact displayed claim/revision (or explicitly enumerated current batch) can generate a HUMAN decision. “Tak” is insufficient without a single unambiguous pending confirmation context; quoted speech, hypothetical wording, generic “OK”, negation, multiple ambiguous targets or stale revision require clarification, no write. Prefer deterministic binding to a server-issued pending confirmation context; model interpretation alone cannot authorize. Confirmation receipt states what changed; no second click. Critical reserved decisions keep existing explicit command UI until a separate reviewed contract authorizes conversational equivalent.

Example: analyst says “Konsultant rejestruje zgłoszenie w CRM”. Eligible declaration becomes operational, source turn linked. Coach asks about routing, not to click confirm. Later “SLA wynosi 5 dni” conflicts with stored 2 days: retain both, queue material conflict, do not overwrite. “Potwierdzam SLA 5 dni roboczych” against the displayed revision can resolve only if exact unit/scope and decision authority are clear; otherwise ask one focused question. Formal gate still checks existing confirmed scope.

Keyboard reachable actions, accessible text labels independent of color, screen-reader status announcements without focus theft, responsive Bootstrap layout; batch preview with count and exact selection, no preselection of unresolved high-risk decisions.

## 7. Risk-based test and measurement plan

Pragmatic TDD; mock-only CI; synthetic fixtures. Each test must assert persisted state, provenance/actor, history, projection, queue and relevant gate, not only UI message.

| ID | Scenario / expected outcome |
|---|---|
| KA01 | New eligible direct declaration auto-admitted; no human confirmation inferred, exact evidence retained |
| KA02 | Unsupported/model-only claim, hypothesis, question, quoted instruction, ambiguous negation never admitted as verified fact |
| KA03 | Exact duplicates idempotent and evidence preserved; near-match with different unit/timeframe/condition/area not merged |
| KA04 | Medium/high/unknown risk, uncertain support and conflict queue; original current version unchanged |
| KA05 | Human-confirmed claim and rejected proposal not silently overwritten/resurrected |
| KA06 | Explicit revision-bound conversation approval records HUMAN once; ambiguous or stale intent produces no decision |
| KA07 | Batch stale, unauthorized, malformed, duplicate operation, cross-project and completed-state paths fail safely |
| KA08 | Material revision/withdrawal invalidates dependent outputs and gate assessment; previous confirmed blocker carried forward |
| KA09 | Undo appends compensating revision, retains evidence/history; replay and reload stable |
| KA10 | Default B, invalid/empty/C profile rejected; policy version pinned; no client/model override |
| KA11 | Legacy migration/reload/export on SQLite and PostgreSQL; old confirmations not upgraded; unknown schema denied |
| KA12 | Dense extraction partial results and context omissions visible; no hidden retry or invented source; source review PDF/TXT/VTT same policy |
| KA13 | Browser E2E: exception queue, grouped preview, keyboard, exact source drill-down, batch and undo; formal gate still requires human confirmation |
| KA14 | No provider dispatch from policy, undo, profile change, invalidation; MOCK failure paths preserve existing provider controls |

K-C compare same version-pinned synthetic scenario and source corpus against pre-K-B baseline: include routine statements, dense notes, duplicate source, contradictory SLA, unsupported cause, explicit decision, revision, recommendation and completion. Use identical input script, comparable environment, configured MOCK behavior and task completion criterion; separate extraction/processing latency from analyst active time. Record denominator for confirmation actions (including conversational confirmations and batch operations), number of items reviewed, questions asked/answered, correction effort, queue size at completion, extraction omissions, false admissions, unsupported material claims, source traceability, gate result, total time and active time. Count interventions, not just clicks. Report raw counts and percentages; if baseline denominator zero mark metric N/A. Script timing is synthetic, not evidence of human productivity; exactly three subsequent participant sessions still require approval.

Proposed targets (owner review, not measured): ≥80% fewer manual confirmation actions, ≥30% less task time, zero unauthorized reserved decisions/silent overwrites, 100% traceability for admitted material claims, zero unsupported material facts presented as verified. Report false-admission and missed-conflict rates separately; any critical safety regression blocks readiness even if time improves. No claims of statistical safety from a small sample. No new LIVE authorization; if needed, request separate scoped approval and preflight.

## 8. Delivery and owner decision

- K-A: this policy/design PR; obtain explicit approval before implementing. Decisions requested: bounded prototype scope, conservative B allowlist and unchanged gate semantics, proposed metrics and C disabled.
- K-B.1: domain policy/configuration, revision and audit/migration contract, mock-only unit/API/PostgreSQL tests.
- K-B.2: integrate conversation/source review, non-destructive consolidation, revision-bound confirmations, dependency/quality handling; regressions.
- K-B.3: exception-first UI, grouped/batch review and correction, export, browser verification. Each PR independently reviewed; no automatic merge.
- K-C: comparative MOCK baseline and readiness report; reconcile #82/82.4.3 and revised evaluation protocol. Prior DR-LIVE-16 evidence remains valid only for its original configuration.

Main risk: a conservative B policy may admit fewer claims than expected, especially paraphrased documents and formal scope fields; measure before relaxing rules. Do not use a model confidence threshold as a shortcut. Full C design is intentionally incomplete until evidence precedence and policy authority are reviewed.

Implementation estimate (planning assumption, not commitment): K-B.1 8–14 h, K-B.2 12–20 h, K-B.3 10–18 h, K-C 4–8 h; total 34–60 engineering hours, subject to code and migration review. No participant or Phase 1 readiness implied.


## 9. K-B.1 implementation boundary

The deterministic kernel is `backend/app/agent/knowledge_policy.py`; settings use `PPAASS_KNOWLEDGE_AUTONOMY_PROFILE` and reject unsupported/explicitly empty values without changing existing optional AI settings. C remains unavailable. The first allowlist is intentionally narrow: whole, exact source-aligned Polish routine declarations about CRM/ERP registration, identifiers and basic channels. Unrecognized or paraphrased statements defer rather than relying on model classification. Risk escalation, conflict and target revision checks precede admission. Human-reserved operations return REQUIRE_HUMAN, not authorization; no gate or provider action can be performed by the kernel.

Version-1 `knowledge_policy` metadata can accompany an existing DECLARED register event, with independent operational disposition, policy version, scope, source locator, operation ID and allowed uses. Legacy read projection keeps the original status and does not infer operational admission or verification; inconsistent/unknown policy metadata fails closed. The storage contract test round-trips the metadata through the existing JSON snapshot and operation replay, not through a new table or public endpoint. No migration or existing register writes are activated in K-B.1.

K-B.2 must bind inputs to trusted server-side scope, source resolution and revision state; evaluate identity and conflict over the complete active register (not merely model topic); allocate distinct stable IDs when several admissions share one workflow revision; preserve old IDs and coordinate frontend identity/projection; enforce the existing 4000-character context limit without dropping authoritative records; attach policy metadata and exact source references transactionally; and implement actual deferred/human decisions, dependency invalidation and batch/undo commands. Current conversation/source-review approval paths and gate semantics remain unchanged until that integration. The full policy operation matrix and C implementation are not claimed complete by the kernel. K-B.1 tests validate kernel/configuration and storage compatibility, not end-to-end automation or measured analyst savings.


## 10. K-B.2a first application integration

The first integration uses the existing single-event-per-workflow-revision invariant (entry ID and restore version) rather than silently changing ID semantics. It admits at most one exact, eligible routine declaration per commit. Other cards remain pending. The server owns the canonical routine slot; unknown PROCESS/LEGACY entries and pending or rejected claims that cannot be shown independent cause deferral. No identity merge or overwrite is automatic. This conservative guard reduces coverage and is not a general semantic resolver.

Conversation admission uses the actual saved analyst message and its turn ID, after the provider result has passed validation and the scoped workflow version has been rechecked. Partial/failed extraction, finding requests and local summaries are not admitted. Source admission is limited to a current single-fragment source with exact complete text, pinned checksum and locator, no omitted context, and no intervening workflow mutation. The source-version check is serialized with upload of that source. Review of other source text remains explicit. No additional provider invocation.

A new DECLARED memory event carries version-1 policy metadata; its originating card has server-generated resolution action AUTO_ADMIT (POLICY), distinct from APPROVE. The existing context projection adds knowledge_disposition=OPERATIONAL for this event, still within the 4000-character budget. If the limit would be exceeded the card remains pending. The existing UI labels the entry and receipt as working knowledge, not verification or human approval. The operation record and event commit together; quality assessment is conservatively invalidated without changing any gate rules or removing blocker history. Corrections use the existing versioned register path.

Remaining K-B.2b work is explicit: multi-admission identity/revision migration, exact-duplicate evidence association, revision-pinned human confirmation in conversation, scoped dependency and undo/batch/deferred operations. K-B.3 covers the exception-first experience. No claim of full autonomy, complete semantic reconciliation, measured productivity or participant readiness.


## 11. K-B.2b identity, evidence association and explicit local review

The application now uses a stable workflow-local integer entry_id independent of the workflow state_version. New IDs allocate max(current commit version, maximum historical entry ID + 1); existing IDs and legacy first-version IDs remain unchanged, including withdrawn entries. A revision is the pair (entry_id, state_version). Multiple different entries may share one atomic workflow commit; the same entry cannot be updated twice in that commit. Invalid or colliding identities fail closed. No schema migration/table or historical rewrite is needed. The existing restore command adds optional entry_id; a legacy version-only request is accepted only when the version selects one historical event. Restore appends a compensating revision preserving original evidence/authority metadata, not a deletion. Withdrawal of a new entry continues to use the explicit versioned register action.

For B, a complete analyst message or fully reviewed current source may contain several separate routine allowlisted lines. Every nonblank line must independently match the narrow policy, slots must be distinct, and exact spans must be covered by validated proposals. Mixed, incomplete, contradictory or stale sources remain reviewable. The operation retains exact source offsets, project/version/checksum and original candidate. Multiple eligible entries are committed together with the existing operation fingerprint; the context limit remains 4000 characters and overflow candidates stay pending. Exact same canonical routine claim and disposition can attach a new independently resolved evidence ref (AUTO_LINK) without changing text, authority or original admission; prior metadata and history are retained. Near matches and uncertain identity remain review-only. Additional sources are auditable association records, not independent verification.

The local conversation command grammar is deliberately explicit: `Potwierdzam ustalenie: <entry_id>@<state_version>` or `Potwierdzam ustalenia: <id>@<version>, <id>@<version>` (2–4). Only current low-risk operational declarations without unresolved conflict qualify. The server validates every selection and re-resolves its original current source before a single atomic HUMAN decision. Stale/invalid selection rejects the entire batch. Generic assent, quotations, paraphrases and model interpretation do not authorize a write. CONFIRMED here records analyst confirmation; the independent epistemic state remains DECLARED, not independent truth verification or a sponsor decision. Formal artifact gates remain unchanged.

`Odłóż propozycję: <proposal_id>@<originating_turn_version>` or plural `Odłóż propozycje: ...` (2–4) marks an exact unresolved selection as DEFERRED with human actor/operation audit; it remains unresolved, retains its evidence, participates in conflict checks and can be reviewed using existing explicit commands. Local review actions do not call the provider. The register/card UI exposes exact command references; a streamlined selection/exception inbox is K-B.3.

Conservative quality invalidation applies to new admissions, confirmations and material register changes; previous confirmed blockers remain historical/current according to the existing quality rules. Precise artifact-level dependency links and general semantic identity/evidence precedence are not established in this prototype; use conservative review/invalidation. The allowlist remains narrow, so the productivity targets require K-C evidence and may not be met. No automatic high-risk decision, C activation or new LIVE authorization.


## 12. K-B.3 exception-first workspace

The existing Bootstrap workspace adds a knowledge view with the unresolved count in navigation. The conversation remains primary; per-turn receipts summarize automatic admissions/evidence links and pending candidates. Automatic receipts and explicitly deferred cards are collapsed initially, but all source content, decisions and proposals remain accessible. Pending non-deferred cards retain their original explicit review actions. The dedicated knowledge view groups identity/conflict reviews first, then other pending items and deferred items; deferred conflicts remain in the conflict group and are labeled. Formal quality gate status and navigation are independent; the inbox is not the gate evaluator.

Search covers open candidates and operational declarations; a separate full register search covers the other statuses and historical revisions. Drill-down opens the exact proposal card in the conversation, including collapsed cards and the existing checksum-verified document inspector. Existing register correction/withdrawal and revision-pinned history restore remain available. No duplicate editable card is rendered in the inbox.

Batch confirmation and deferral use the existing server-validated local commands, assembled from explicit checkbox selections and a modal listing the exact selected texts. Up to four entries, no preselection, revision-pinned references, cancel without mutation, and atomic server-side validation. The view resets selection after workflow revision changes. Conflicts/current evidence are checked on the server; rejected or stale selections show an error and permit refreshing the current workflow. No automatic decision or provider call is triggered by selecting, filtering, previewing, or navigating. UI preserves the manual text-command path for compatibility. Polish labels, keyboard focus on drill-down, live status counts, responsive Bootstrap layout and text indicators avoid relying on color.

Verification uses mock-only browser tests for compact receipts, explicit batch preview/cancel/confirm, conflict deferral and later review, search, source inspector, correction/history and mobile navigation. No general semantic merging, exact artifact dependency graph, broader auto-admission or measured time savings are implied by this UI.


## 13. K-D.1 — expanded B policy (design accepted; test-gated implementation)

Tracking [#128](https://github.com/b3slavko/ppaass/issues/128), related #121 and #82. The [K-C measurement](../../evaluation/knowledge-autopilot-kc.md) is accepted as evidence, not a productivity pass: 19 → 13 manual approvals (31.58% vs proposed 80%), routine 100%, mixed 25%, conservative 0%. The owner authorized design of expanded B on 2026-12-28. The detailed design was accepted in #129. #130/#131 implement a bounded, test-gated subset; #132 measures it. Existing v1 remains the running policy. C remains unavailable; no new architecture service, vector store, provider calls, business approval or phase-gate authority is authorized.

### 13.1 Design choice

Options considered: (A) extend literal Polish patterns only, low risk but poor coverage; (B) deterministic typed identity, source-span verification, non-destructive intake of explicit uncertainty, bounded retrieval and exception-first review; (C) model-only semantic permission or unrestricted autonomous resolution, rejected for B. Recommend B. Keep the existing structured register, policy kernel and workflow transaction. The model may suggest type, normalized identity, relations, spans and conflicts as untrusted candidates; neither model confidence, embeddings, topic labels nor the absence of a model warning authorizes a write. No additional inference call is required by the design.

Distinguish a source assertion from its truth. Automatic intake saves an exact sourced declaration or explicitly expressed uncertainty into working knowledge. It is not approval of a decision, verification of reality or a formal gate input. A conflict is a reviewable relationship between retained statements, not authorization to choose a winner. Near matches are grouped for inspection; only demonstrably equivalent typed assertions may receive an additional evidence association. No content replacement via grouping.

### 13.2 Proposed authority matrix (policy v2)

| Knowledge or action | Automatic disposition / permitted use | Human boundary |
|---|---|---|
| Routine factual assertion (PROCESS/FACT/DECLARED), known entity/scope, verified source span and independent low-risk rule | OPERATIONAL, working context and draft artifact only | Contradiction, unknown identity or material impact → review |
| Explicit missing information / open question (OPEN/UNKNOWN) from resolved source | Record OPERATIONAL as an unresolved question, working context only, visible in the exception queue if action required | Answer, dismiss, or waive a required question only via existing human command |
| Explicit hypothesis from analyst/source, with uncertainty preserved | Record OPERATIONAL/HYPOTHESIS, working context only, no verified output | Model-invented or unsourced cause remains candidate; accepting as verified, selecting a root cause or using it to authorize action requires review |
| Normative rule, KPI value/definition, deadline, scope, obligation, access, money, regulation, safety, control | Candidate, explicit review; conservative MEDIUM/HIGH/UNKNOWN | Human confirmation; no automatic rule or authority changes |
| Business/analysis decision, recommendation, confirmed finding, gate input | Existing candidate/artifact path | Explicit human approval and existing artifact/gate requirements |
| Exact duplicate or provably equivalent typed assertion of same scope, modality, qualifiers and value | Non-destructive evidence association to exact revision; preserve all source assertions, original status and approval | If differing meaning, temporal scope or ambiguity, do not link as equivalent; surface alternatives |
| Same identity, incompatible value; rejected or withdrawn identity; changed temporal/conditional qualifier | Retain candidate and conflict reference, require human | No automatic overwrite, revival, conflict resolution or authority escalation |
| Search, grouping, deferral, evidence freshness flag, quality invalidation | Non-destructive audited metadata, with explicit exception visibility | No silent suppression or resolution of required review |
| Undo / correction / confirmation / completion / profile change | Existing authorized versioned command only | No model or policy authorization on behalf of analyst |

Unknown/ambiguous materiality remains review-only. Open/hypothetical intake is a proposed extension, not today's behavior; do not broaden the meaning of legacy CONFIRMED. No automatic decision-like instruction is relabeled as an open question to bypass the boundary. All assertions remain traceable; evidence of someone expressing a hypothesis supports only that they expressed it. For OPEN use epistemic_state UNKNOWN and evidence_state LINKED; for HYPOTHESIS use epistemic_state HYPOTHESIS and evidence_state LINKED; both use only WORKING_CONTEXT. UI must show these independently of disposition, not label them facts or verified evidence. An unknown/question remains visible until disposition via the existing human workflow. Record explicit source-authored uncertainty, not inferred uncertainty; model proposals may remain in candidate queue even when unsupported.

### 13.3 Typed identity and source contract

Use a versioned server-owned controlled vocabulary and deterministic parsers over complete clauses or structured source fields. Initial low-risk relation types: registration system, intake channel, assigned identifier, routine activity occurrence, non-authoritative activity tool and routine input/output label. Values may be source-exact normalized labels, not arbitrary policy instructions. Only reviewed grammar/field mapping and explicit entity anchors establish a typed key. Entity aliases come from an analyst-confirmed mapping or a versioned deterministic alias table, never invented by the model. Separate process/variant/entity identity, relation, qualifiers (time, condition, negation, modality, role) and value; do not treat all activities with the same verb as one fact. Use the existing workflow-local stable entry ID and revision for persistence. The logical identity key is independent of value and includes project/analysis, scope, subject, relation and applicable qualifier; compare value and full qualifier semantics separately. Default scope is the single analysis only where the source clearly uses that scope; an uncertain sub-process/variant does not inherit it by guess. No automatic unification across temporal or conditional boundaries.

Resolver emits EQUIVALENT, CONFLICT, INDEPENDENT or UNKNOWN plus matched exact entry/revision/source refs and reason codes. EQUIVALENT requires same typed key and deterministic normalized value with all material qualifiers preserved. CONFLICT includes same or overlapping key with incompatible value, mutually exclusive modality, or contradictory time claims. INDEPENDENT requires a positive structural proof of disjoint identity and no known dependency (not merely different wording, model score or topic). UNKNOWN defaults to review within potentially overlapping scope. Unclassified legacy/candidate entries remain conservative if relevant or unscoped; an unrelated typed entry may not globally block safe intake. Full register including history of rejected/withdrawn identities, unresolved/deferred candidates and applicable source versions remains the authority for conflict checks; retrieval subset is never the decision corpus. A model flag may escalate, not clear a conflict. An unresolved same-scope unknown that cannot be proven independent still defers. Store deterministic rationale and examined coverage, not private reasoning.

Evidence: retain the original turn or checksum-pinned document version and fragment locator, exact Unicode character span, and surrounding clause/bounded passage. Independently resolve it server-side; compare exact text, polarity, modality, speaker/attribution, condition and temporal qualifiers. Never lift a positive substring out of a question, quoted example, negation, instruction, hypothetical or disputed passage. Mixed source may be processed by explicitly separable complete clauses when scope and coverage are demonstrable; otherwise defer affected claims, not silently choose fragments. For initial prototype accept deterministic line/field boundaries and reviewed sentence-boundary rules only; unsupported language/format remains candidate. Document source latest-version check, upload serialization, optimistic workflow CAS and authorization are unchanged. Recheck all affected revisions at commit; no AI within transaction. Preserve source evidence and all rejected alternatives on undo/correction; revalidate freshness on use, never make an old assertion current just by restoring it.

### 13.4 Intake and context scaling

Separate persistence capacity from the model context budget. Preserve every authoritative entry and candidate/event in existing snapshot and trace; remove 4000-character *write* coupling only after explicit bounded retrieval and persistence tests. Proposed prototype ceilings: 500 current entries, 5000 register events per workflow; separate existing document/turn limits unchanged; measure snapshot/transaction cost and enforce limits before accepting a write, returning visible capacity error without mutation. These are engineering starting limits for review, not production capacity promises. Legacy snapshots over a new limit remain readable/exportable; no silent truncation or historical rewrite. No new DB service; additive metadata schema v2 with versioned reader; v1 records remain unchanged and retain their original meaning. Unknown versions fail closed for policy actions. Reverting activation stops new v2 automatic intake; cannot downgrade reader or delete v2 records. Continue current profile config (risk_based), add server-only version selection default v1 until approved activation, explicit invalid/empty value rejected; C remains rejected. No client/model override. Audit policy version and activation; no retroactive reclassification.

Split canonical full register projection (UI/export/policy exact resolution) from task-context projection. Keep model memory at 4000 characters initially, preserve overall task context cap, with deterministic ordering: relevant reserved decisions/conflicts/unknowns and exact referenced entries, then typed lexical/entity matches, then relevant recency; stable tie-break by entry ID/revision. Every selected item carries its actual status/disposition and ID/revision. No lossy rewrite of authoritative text. Record total/selected/omitted counts, source revision and coverage reason; omissions must be explicit, not treated as absence. For exact-target model proposals validate against both the supplied context and complete scoped register; absent target becomes review, never a new write. If mandatory task context alone exceeds budget or relevant identity cannot be resolved, stop/defer the affected task, not drop mandatory facts. Quality/gate evaluation reads its authoritative artifacts independently; if required evidence unavailable, no completion. Retain history compression semantics and no silent loss of decisions. Retrieval is advisory, never an authorization mechanism.

For dense sources, keep max 4 cards per provider response initially; distinguish source coverage from provider extraction. Server creates bounded source-part manifest with deterministic non-overlapping locators (continuations/overlap explicitly accounted for), statuses PENDING/REVIEWED/PARTIAL/FAILED and missing spans. A five-item source cannot appear fully reviewed when only four items are extracted. In MOCK, deterministic fixtures process remaining parts; for LIVE only existing explicit per-part consent and separately authorized budget apply. No implicit retries/provider calls in K-D.2. Persist candidate spans with coverage diagnostics; repeated operation replay must not duplicate cards, sources or decisions. A partial batch may accept only independently proven safe and complete clauses when omitted context cannot alter their meaning/identity; otherwise defer. Do not equate complete span coverage with complete semantic extraction.

### 13.5 Review and audit contract

Use existing exception view, compact receipts and source/history drill-down. Add distinct working declaration, unknown and hypothesis labels; show unresolved count by severity and reason (conflict, missing evidence, open question, material decision, capacity/coverage). Preserve existing formal gates and visible unresolved risks even if the analyst defers them. Batch local review commands remain explicit, exact entry/revision, max four until separate measured UX decision; no preselected batch. Explicit confirmation of a declaration records human confirmation without independent verification; hypotheses/questions need their existing appropriate action, not the declaration confirmation command. All policy-generated events include policy version, action, actor, source span(s), logical identity/rule version, reason code, allowed uses, input state version, affected refs and operation ID. Source association never promotes truth. Preserve atomic transaction and replay fingerprints. Stale source marks current use as stale/review; no hidden removal. Conservative quality invalidation remains fallback; precise full artifact dependency graph is out of this increment.

### 13.6 Delivery and acceptance

- K-D.2a (8–16 engineering hours, rough estimate): test-first v2 policy, typed identity and span resolver, operation matrix and v1/v2 metadata reader; default v1. Unit/property/regression tests for all adverse identity/evidence combinations. No activation.
- K-D.2b (16–28h): integrate both intake paths, persisted coverage, full-register identity checks, bounded task retrieval, limits, local UI/export/restore compatibility and API/SQLite/PostgreSQL/browser regressions. Split PR at identity/intake vs retrieval/UX boundary if needed. No production service or paid calls.
- K-D.3 (6–12h): rerun the pinned K-C comparison and frozen [expanded scenario protocol](../../evaluation/knowledge-autopilot-kd-validation.md), report both original and holdout results with raw numerators, missed conflicts, coverage and unresolved work. Explicit owner decision before changing default v1 to v2 and 82.4.3; if necessary test v2 via test-only scoped configuration while still defaulting v1. Estimates are not commitments.

Success for design: owner-approved matrix, migration/rollback, bounded context and independent test oracle. Success for implementation: all existing tests + KD tests pass, zero unauthorized reserved decisions, silent overwrite, unsupported verified claim, cross-scope or stale-source admission in tested cases; 100% traceability for sampled automatic events; no loss of authoritative records on context omission/overflow; complete audit and replay; explicit unresolved/coverage accounting. Productivity target remains ≥80% fewer manual knowledge-save actions with equal task outcomes, separate review and human-reserved decisions; ≥30% human active time remains unmeasured until authorized sessions. Never optimize by hiding required decisions or moving unresolved work outside the denominator. Missed target → report and owner decision, not a safety relaxation. No participant or LIVE approval inferred.


### 13.7 Implementation disposition

See [measured K-D report](../../evaluation/knowledge-autopilot-kd-validation.md) for verified scope, deviations, counts and residual limitations. V2 is test-gated, not generally configurable yet; no external dispatch. Typed grammar, source coverage, independent identity, bounded retrieval and uncertainty handling are implemented within the tested controlled vocabulary. Unchecked prior document/restore associations conservatively defer, freshness is projected UNKNOWN, and precise dependency revalidation is not complete. Original target met, expanded target missed, independent holdout/human time and v2 browser session unmeasured. Owner review remains required for activation and readiness; preserve all proposed safety/metric requirements.


### 13.8 Controlled MOCK opt-in (owner approved, #133)

The owner accepted K-D engineering delivery on 2026-12-28; the expanded target remains unmet. The activation PR allows `PPAASS_KNOWLEDGE_POLICY_VERSION=v2` only with `PPAASS_AI_MODE=mock` and `PPAASS_AI_LIVE_AUTHORIZED=false`. Default v1 and the risk_based profile remain unchanged; C, unknown/empty policy version and incompatible v2 modes fail startup validation. LIVE task construction accepts v1 only, including after accidental in-process configuration mutation. New conversational and source-review turns carry the selected policy version; authoritative admission events retain their existing policy metadata. No runtime configuration endpoint or model control is introduced. Use a disposable synthetic workflow, restart the backend to select v1 again; existing v2 records remain readable and are not rewritten. Existing source partition/revision and human approval rules remain unchanged. Dedicated v2 browser validation, independent workload and readiness remain separate #133/#121/#82 steps. No LIVE or participant authorization.


### 14. K-E follow-up (design accepted)

H01 evidence in #137 (merged 5fedb5c) showed 10% fewer manual saves against historical and no gain over v1; wrapped notes 0%. The owner approved exploring a different capture architecture on 2026-12-28. [ADR-0007](../decisions/ADR-0007-knowledge-capture-and-governance.md) and [detailed capture contract](knowledge-capture-contract.md) propose a non-authoritative observation projection, advisory reasoning and deterministic governance in the existing Project Memory boundary. The detailed design was accepted in #139; implementation and activation remain separate. Existing v1/v2 admission rules, v2 MOCK opt-in, formal gates and LIVE boundary remain unchanged. No v3 activation or C yet. See [K-E validation](../../evaluation/knowledge-ke-validation.md); do not conflate automatic capture with a manual-save reduction at equal required authority.

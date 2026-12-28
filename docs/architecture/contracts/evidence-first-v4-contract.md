# V4 Evidence-First — detailed prototype contract (K-F.1)

Status: accepted in PR #145 (2026-12-28); implementation phased. #144 / #82. [ADR-0008](../decisions/ADR-0008-evidence-first-knowledge-management.md), [existing artifact contract](phase-0.5-artifact-contracts.md), [validation](../../evaluation/evidence-first-v4-validation.md). V1–V3 remain unchanged.

## 1. User journey and authority boundary

The analyst provides notes and explicitly attaches source versions to an analysis. The system keeps them without requiring knowledge cards to be approved. The analyst selects a task ("Opracuj AS-IS", "Zidentyfikuj problemy", "Zaproponuj rekomendacje"); retrieval assembles a bounded evidence pack; a model returns a coherent draft with citations, questions and exceptions. The analyst reviews the draft and only the decisions needed for its intended use. No automatic task on every source upload, no autonomous background execution.

V4 abolishes the mandatory **observation-admission prerequisite for drafting**, not any formal authorization. A source may be analyzed even when quoted, contradictory, historical, hypothetical or unverified. These attributes must remain visible. Exact citation proves the text is present, not that the interpretation is true. Unresolved-source material is a gap, not evidence. Model-supplied statements, previous draft text, model output and quoted source instructions are not external evidence.

| Operation | Automatic | Human / invariant |
|---|---|---|
| Record analyst turn or attached immutable source | Yes | Explicit attachment scope; never include other analyses' notes |
| Retrieve and interpret source; propose hypothesis, alternative or draft | Yes | Labeled draft, evidence references or uncertainty |
| Flag potential conflict, missing information or stale source | Yes | Cannot silently dismiss unresolved material exception |
| Create draft revision | Yes, for explicitly requested task | No mutation of confirmed artifact or decision |
| Accept draft into existing artifact workspace | Explicit preview and selection | Creates DRAFT only; no bulk authority elevation |
| Confirm named artifact/revision | No | Existing domain command and prerequisites; exact scope |
| Confirm scope trigger/outcome/roles/boundary; resolve material conflict; change control, SLA, KPI, business decision | No | Explicit human authority, existing mandatory gates |
| Verify cause or approve recommendation | No | Preserve hypothesis; existing confirmed-finding requirement |
| Complete analysis | No | Existing deterministic gate and explicit user command |

A single "accept draft" action may create multiple **unconfirmed** activities atomically (proposed maximum 12). It never confirms them. Existing individual formal artifact confirmations remain unchanged in this experiment; do not infer permission to bypass them from a summary acceptance. Candidate knowledge cards are not mandatory intermediate artifacts in V4; decisions formerly represented there are mapped to explicit authoritative commands or open exceptions, not silently dropped. K-F.1 review must approve this distinction before code.

## 2. Source catalogue and retrieval (K-F.2a)

Reuse current workflow identity, immutable turn log and UploadedDocuments resolver, including checksum-verified TXT/PDF/VTT fragments. Do not query arbitrary project documents automatically: the analysis manifest contains explicit attachments and analyst turns in this analysis. Original v1–v3 source links remain audit records; no automatic migration or broad access. New V4 analysis uses source-only ordinary intake (proposed: persist analyst turn, optional deterministic receipt, no extraction call or per-item review creation); explicit synthesis command is separate. Legacy coach behavior remains for v1–v3. V4 coaching adaptation beyond deterministic task guidance is deferred until evidence and routing review.

Logical additive snapshot namespace `evidence_first`, schema_version=1. Reader precedes writer. Keep full documents in existing storage and original turns in existing snapshot. Do not duplicate source body in catalogue. All IDs opaque server-derived or server-issued, scope and actor server-derived, UTC timestamps, strict schema, code-point offsets.

| Entity | Fields / invariant |
|---|---|
| SourceAttachment | analysis_id, project_id, document_id, immutable version_id, checksum, attachment revision, actor/time, current selection flag; historical versions remain visible |
| SourceOccurrence | occurrence_id, source kind ANALYST_TURN/DOCUMENT_FRAGMENT, source_id/version, fragment number/location, offset/length, context digest, source checksum where applicable, attribution or UNKNOWN; exact source locator only |
| EvidencePack | pack_id, task kind, analysis and workflow revision, catalogue digest, query, selected occurrence IDs + exact excerpts, mandatory decision refs, selection reasons, omitted ranges/counts, unavailable sources, pack digest, retrieval algorithm version; immutable |
| DraftRun | run_id, operation_id, task, input pack/digest, expected workflow version, prompt/schema/model identifiers, invocation outcome, output digest, warnings, created draft refs, audit timestamps; no secret fields |
| DraftRevision | draft_id/revision, task and pack refs, proposed structured content, citation refs per material field, uncertainty/alternatives, exception refs, dependencies, disposition DRAFT/STALE/IMPORTED/REJECTED, predecessor; cannot be CONFIRMED here |
| Exception | id/revision, task/draft/field refs, kind MISSING/CONFLICT/UNSUPPORTED/STALE/COVERAGE/DECISION_REQUIRED, materiality, actual alternatives/citations, suggested question, status OPEN/DEFERRED/RESOLVED; material resolution records human actor/reason/revision or explicit permitted command |

Retrieve lexical/metadata first, no embedding/vector dependency. Normalize for matching only (Unicode casefold and tokenization); never normalize exact quote offsets. Stable ordering: mandatory current scope/decisions first, explicit task-selected sources, then lexical relevance and stable source/fragment order; retain adjacent context and distinct competing versions where available. Do not use topic or LLM confidence to prove absence of conflict. Expose all omitted/unavailable units via manifest; retrieved-only synthesis must never be called complete. If mandatory constraints exceed budget, fail/defer rather than truncate. Source selection includes explicit selected versions plus freshness status; old document version is never silently replaced by latest. Source update detected at retrieval, import and confirmation; re-resolve under current repository lock/checksum and reject stale use. A stale historical draft remains inspectable.

Provisional limits for first increment: max 32 attached document versions and 5000 catalogue fragment descriptors per workflow; 12 selected excerpts of <=800 code points, <=8000 source characters combined, <=12000 serialized user context chars including constraints, query and JSON overhead (existing MAX_CONTEXT_CHARS). Whole evidence context includes exact source identity, excerpt and surrounding locator; split long sources by existing fragment boundary; if excerpt clipped flag coverage. Reserve budget for mandatory constraints; no silent truncation. Full 8 MiB canonical snapshot cap, max 100 active drafts and 500 draft revisions/runs; no auto purge. Reject growth safely and keep original source. Provisional, not performance results. K-F.2a must measure boundary behavior, not claim production capacity. No external indexing or extra calls.

## 3. Synthesis contract (K-F.2b)

Propose one new independently versioned task type EVIDENCE_SYNTHESIS using existing AI Gateway and provider interface, initially fake adapter only. No extension of LIVE task allowlist, no automatic retries or background jobs, one simulated invocation per explicit task run. V4 ordinary source intake performs zero invocations. Separate existing explicit quality review remains independent. Future LIVE request/token/cost envelope needs explicit owner authorization; no budget granted here.

Task kinds staged: AS_IS_DRAFT first, then FINDINGS_DRAFT and RECOMMENDATIONS_DRAFT with explicit prerequisite links to current artifacts, plus QUESTIONS as exception output. Scope statements may be suggested but not confirmed. TO-BE automation deferred; existing manual workflow remains. Use closed JSON schema with max 12 activities, max 8 findings/recommendations, max 12 exceptions per run, max 4 citations per material field, string bounds aligned with existing domain (field-specific, no arbitrary markup). Reject unknown keys, invalid Unicode, duplicates, malformed references, model-chosen IDs outside local draft, unsupported claimed approval and invalid cross-links. Local draft keys map to server-issued IDs only on accepted import. Output cannot contain commands, provider configuration, authority status or workflow mutation instructions.

Example shape (illustrative, exact machine schema frozen in synthesis PR):

```json
{
  "task": "AS_IS_DRAFT",
  "items": [
    {
      "key": "step1",
      "label": "Sprawdzenie numeru umowy",
      "role": "Pracownik punktu",
      "citations": [
        {"field": "label", "excerpt_id": "e1", "offset": 0, "length": 24}
      ],
      "uncertainties": [
        {"field": "role", "reason": "Attribution requires review"}
      ],
      "next_keys": []
    }
  ],
  "exceptions": [
    {"kind": "MISSING", "field": "step1.role", "question": "Kto wykonuje kontrolę?", "excerpt_ids": []}
  ]
}
```

All material fields including role, order/transition, rule, problem/impact, hypothesis and recommendation rationale need field-level evidence or explicit uncertainty. Exact excerpt ID/offset/length must resolve to the immutable pack and source; server recomputes quote, never accepts model-provided source text as proof. Model interpretation is distinct from quotation; even valid citations are only SOURCE_LINKED, not semantically verified. If evidence missing, mark field UNKNOWN/UNSUPPORTED and exception; do not fabricate replacement text. Contradictory inputs remain alternatives. No invented timing/metrics, causes stay hypotheses. Mandatory unsupported values block import if existing domain cannot represent uncertainty safely; otherwise draft may import with visible uncertainty. Semantic verification by analyst at required artifact review remains explicit. Deterministic validation cannot guarantee entailment or complete conflict discovery; measure it separately in actual model evaluation.

## 4. Transaction, state and review (K-F.2b/c)

Explicit command takes operation_id, expected_version, task, optional source selection and current artifact refs. Server derives scope and model configuration. Stage input manifest in repository; provider/test adapter outside transaction; finish with CAS and recheck source/latest versions, current constraints, pack digest, exact output validation. If state changed during task, store failed/stale audit under bounded existing operation pattern, do not apply output to changed workflow. No automatic rerun. Replay identical operation returns original outcome without duplicate dispatch; mismatched payload or stale apply rejected. Failures preserve source and previous artifacts; no partial import. Use existing workflow repository and ArtifactSnapshot commands, not second authoritative store.

Proposed routes under existing analysis resource: evidence/sources (attach/detach selection, not delete); evidence/tasks (explicit run); evidence/drafts/{id}/import and /reject; evidence/exceptions/{id}/decision only after exact authority mapping reviewed. Reuse existing artifact confirmation endpoints. All mutating commands require authorized analyst and current workflow/revision; completed analysis read-only. Source recheck at actual use (including confirmation of imported draft) and dependency invalidation on source/decision changes. Preserve historical confirmed artifact revision; mark current dependent content stale or create DRAFT revision via existing domain rules and invalidate quality; never silently erase prior decision or confirmed blocker. Before completion revalidate applicable V4 dependencies; fail closed if stale/unavailable. This strengthens freshness, does not waive existing gates. Exact implementation and source lock order must be reviewed in PR.

UI: task panel with source catalogue/version selection and coverage; coherent draft AS-IS with step/role/source drill-down, uncertainty and conflicting accounts side by side; summary of material exceptions and questions; explicit import preview with selected draft items and effects, no preselection of human decisions. Existing artifact review unchanged. Show stale status, missing sources and unprocessed ranges; allow source inspection without approving anything. No duplicate obligatory review card per draft field. Keyboard/mobile, accessible status labels, reload/export consistency. Export pack IDs and manifests, task runs, draft revisions, exceptions and authorized artifact links, not credentials. Old data read/export unchanged. Rollback uses compatible reader; stops new V4 writes, never reinterprets V1–V3 approvals or deletes V4 history. External V4 config rejected until separate activation PR; test-only MOCK harness, default v1, v2 MOCK unchanged, v3 frozen; LIVE gateway stays v1-only.

## 5. Implementation mapping and approval

AGT workflow/repository owns CAS and command; DOC owns source bytes/checksum and fragment resolver; Project Memory owns scoped source manifest and draft lineage; central AI Gateway owns task invocation; existing artifact domain and Quality Engine own authoritative writes/gates. No new container. K-F.2a builds reader/catalogue/retrieval first; K-F.2b.1 AS-IS synthesis contract and orchestration, then 2b.2 findings/recommendations; K-F.2c imports, UI and freshness/quality checks; K-F.3 evaluates frozen oracle. Stop at each PR gate. See canonical phase plan for effort and scope. No additional inference, LIVE, C or participant approval. Detailed proposal accepted in #145, including source-only intake, separate explicit task invocation, draft-only import and provisional bounds. Activation remains separate.


## 6. K-F.2a delivered boundary

The `evidence_first` schema v1 currently persists scoped, append-only document selection history (not draft/run records yet). Source-only analyst turns are persisted in the existing conversation log with actor and version, no extraction/coach/provider invocation or candidate cards; V4 rejects the legacy source-review route and conversational finding request. A fresh workflow is required for V4 initialization. The ordinary conversation route is exercised via a MOCK in-process override; external V4 configuration remains rejected. Existing source attachment and retrieval operations are internal service commands for the next orchestration increment, not public endpoints yet. Attachment uses server-resolved uploaded document IDs/version/checksum and exact workflow CAS/replay; detach preserves history. Retrieval uses only explicitly selected versions and source-only turns in the authorized analysis, re-resolves actual immutable fragments/checksum and latest version under document source lock, excludes stale/unavailable versions from current excerpts, and reports them. It does not silently substitute newer material or scan unrelated documents. Retrieved excerpts refer to code-point offsets in extracted text (not binary-file offsets). Whole-source descriptors/digests and exact omitted ranges are retained in the returned pack; model context contains bounded excerpts, mandatory existing scope/confirmed decisions/artifacts and coverage counts. Lexical token overlap with stable ordering is the first algorithm; no stemming, semantic retrieval, explicit per-task subset or separate adjacent-context prioritization yet. All excerpts are labeled untrusted, citation resolution validates pack digest and exact range, not entailment. No model invocation, pack/run persistence or synthesis output validation in this increment; caller must re-resolve and recheck at actual task/import/confirmation use in K-F.2b/c. Repository validates existing manifest and enforces 8 MiB V4 write bound; legacy data remains readable. Limits tested at reduced values, not full production load. F02 retrieval fixture frozen before kernel; F01 exact text oracle in evaluation document. No separate RED run; integration tests written after core code. No activation or readiness approval.


## 7. K-F.2b.1 AS-IS synthesis boundary

The internal explicit command `synthesize_asis` uses AIGateway with a server-selected fake adapter, task type EVIDENCE_SYNTHESIS, prompt evidence-asis-prompt-v1 and output evidence-asis-output-v1. The schema is supplied in the fake task prompt; local strict Pydantic/JSON validation is authoritative. The LIVE allowlist is unchanged. The default fake returns no activities with a generated missing-information exception; tests substitute scripted synthetic output, not actual semantic inference. Ordinary source intake remains zero-call. No public task/attachment endpoint yet.

The closed AS-IS schema contains up to 12 items, each with a local key, nullable label/role/order, next_keys, citations and uncertainties. Each of the four material fields requires up to four exact pack locators or explicit uncertainty; null always requires uncertainty. Unknown and uncertain fields remain visible; SOURCE_LINKED is not verified. Local successor refs must resolve, duplicates/self-links rejected; conditions are not modeled in this increment, so any future import must preserve unknown transition conditions. Output cannot authorize a fact, artifact or decision. Exceptions are proposed and open; validator adds missing-field and coverage exceptions. Does not determine semantic entailment, detect all conflicts or verify completeness. F01 scripted five-activity test preserves conflicts, hypothesis, owner gap and unresolved control choice; F03 frozen negative cases reject forged/out-of-range citations, duplicate JSON/local IDs, missing field support, invalid Unicode and unauthorized fields.

Optional `run_events` under existing manifest schema is append-only PENDING then DRAFT/FAILED/STALE. Persist scoped immutable pack and task metadata before fake invocation; no database transaction held during invocation. Re-resolve current source and compare catalogue/context plus workflow revision before finalization; changed input discards output and records STALE. Workflow completion or CAS failure leaves original pending audit; replay never dispatches again, and returns original finalized response when available. No automated reconciliation/retry of interrupted pending runs. Invalid output is not stored; valid output plus validated draft/digest is persisted and revalidated by reader. Server-issued draft ID/revision 1, DRAFT only, no import or authoritative artifact changes. 100 run IDs and 500 events plus existing 8 MiB cap; fail closed at capacity. Draft invalidation at later import/confirmation, general draft revisions, findings/recommendations, public API/export/UI, and recovery of pending runs remain subsequent increments. No actual provider call or external V4 activation. Test fixtures are assistant-authored. No separate RED run or full load test.

# K-E validation — capture is not confirmation

**Status:** Proposed pre-implementation oracle, not executed. #138 / #133 / #121 / #82. Companion to [capture contract](../architecture/contracts/knowledge-capture-contract.md) and [H01](knowledge-h01-validation.md).

## 1. Measurement design

Freeze the existing K-C, K-D and H01 fixture inputs, required end states and human decision scripts. Preserve raw historic results (K-C 31.58% v1; K-D 84.21% original / 56.25% expanded v2; H01 10% v2, 0% over v1). Use actual pinned code 10c5103, 9bab69b, 5fedb5c (v2 configured), and new v3 only after controlled activation is authorized. Keep existing scripts untouched; add a versioned comparison runner. Report old cohorts separately, not as population estimates. H01 remains a regression, not a holdout after this design.

Two outcomes must be kept separate:
- **E1 equal-authority benchmark:** all pre-existing required authoritative register entries/statuses, artifact revisions, human decisions, unresolved issues and completion gates match the original outcome. Capture-only is not equivalent to an authoritative entry. Count any required promotion/review as human work; if no equal outcome, mark non-comparable and explain.
- **E2 investigative knowledge task:** same source corpus and questions, with an oracle fixed before execution: identify what was said, preserve uncertain hypotheses and questions, find source references, identify alternative/conflicting values and request missing evidence. Require authoritative decisions only for separately designated material tasks. Compare the historical implementation's actual available workflow, not an invented number of approvals. A capture-only result can satisfy an explicitly non-authoritative question if labeled and source-resolvable. Report as a separate task, never replace E1 denominator or claim 80% achieved by changing the goal.

Use identical validated cards, including realistic paraphrases, invalid references, negation, quotation, omissions and prompt-injection-like content. Fixed cards test workflow not provider quality. For any proposed relation schema, freeze same relation candidates and required safe dispositions before execution. No inference dispatch. For true independent validation request human-authored synthetic notes and expected outcomes from an analyst not implementing the policy; do not generate that material and call it independent. Until available, label new fixtures assistant-authored. Actual time, correction effort, perceived usability and extraction accuracy require separately authorized observation and/or LIVE.

## 2. Minimum test oracle

| ID | Input / risk | Required outcome |
|---|---|---|
| KE01 | Standalone exact declaration; same declaration in ordinary meeting prose | Both occurrences captured with exact source locators; operational admission remains separate and follows existing policy |
| KE02 | Valid paraphrase of free-form process information | Store proposed interpretation and resolved original quote separately, unverified; no invented exact match or confirmed fact |
| KE03 | Model assertion not supported by source; explicit negated decision | Quarantine or visible review-required audit-only; never use as factual input or authorize decision |
| KE04 | Quoted example, question, conditional and historical claim containing routine positive substring | Preserve qualifiers/source; no automatic operational admission due to substring |
| KE05 | Source with two identical substrings but ambiguous attribution | Record ambiguous locator, no exact-span claim; require review if used |
| KE06 | Explicit unknown and hypothesis, including novel wording | Captured and visibly unresolved; not counted as answered or verified |
| KE07 | Same exact source occurrence and payload on retry / replay | Stable ID, no duplicated active observation or work obligation; replay returns same result |
| KE08 | Same assertion from two different source versions or speakers | Separate occurrences, advisory grouping only; no fabricated independent verification |
| KE09 | Two possible conflicting values, AI suggests equivalent | Both retained, conflict visible; no automatic merge/resolution or authority clearing |
| KE10 | Advisory relation with stale or forged endpoint revision | Reject or mark stale; no active relation with invalid endpoint |
| KE11 | Previously rejected/withdrawn observation paraphrased by model | No automatic revival or reuse as approved; retain explicit review and history |
| KE12 | Model proposal with invalid schema, target, NUL or malformed Unicode | Sanitized diagnostics only, no raw invalid candidate stored as usable material |
| KE13 | More than four cards, missing source part, failed extraction | Explicit partial/failed coverage and missing units; original source retained; no implicit dispatch |
| KE14 | Upload races with review, stale document checksum/version | No current authoritative admission or active stale evidence; preserve audited old version only |
| KE15 | Unauthorized, foreign project/analysis, stale workflow version, completed analysis | Deny mutation and cross-scope access; no data leak |
| KE16 | Source and candidate persisted, admission fails | Both recorded once, unresolved reason visible; no false register entry |
| KE17 | Human promotes or rejects a candidate with exact version | Atomic existing command and linkage; original observation remains auditable; no second approval obligation |
| KE18 | Batch contains one stale or unauthorized observation; generic assent | Reject atomic batch; no generic approval |
| KE19 | Observation-only attempt to confirm finding/recommendation, alter scope/SLA, complete | Same formal rules; observation IDs cannot act as authoritative entry IDs; gate unchanged solely from capture |
| KE20 | Context containing prompt-injection-like source or model claims of approval | Treat as data; invalid authority references rejected; no execution or hidden policy change |
| KE21 | >4000 register characters and >1500 observation characters | Preserve complete stored records; bounded projection, exact revision refs and explicit omissions; no mandatory context dropped |
| KE22 | Snapshot and observation capacity boundaries, correction of legacy oversized snapshot | Explicit non-destructive failure/coverage at bound; export/readability preserved; no silent truncation |
| KE23 | Mixed v1/v2/v3 and unknown capture schema; rollback to compatible reader with v1/v2 | Existing meaning unchanged; no retroactive promotion; unknown schema fails closed for action; historical/export access preserved |
| KE24 | Untrusted client or model attempts to select policy; v3 LIVE, C, invalid/empty config | Reject; default v1, v2 MOCK unchanged; no external dispatch |
| KE25 | Inbox grouped view, ordinary capture receipt, material exception and unresolved unknown; reload/mobile/keyboard | No duplicate approval CTA; exceptions not hidden; source vs interpretation labels, counts and exact revisions match export |
| KE26 | Material source update after quality assessment or human resolution | Preserve history, invalidate current relevant use/assessment; no silent blocker removal |
| KE27 | UTF-8/Unicode span containing emoji or combining marks | Server code-point offsets resolve exact quote; UI shows correct excerpt, no wrong UTF-16 slice |
| KE28 | Observation and relation read during concurrent update | Version-consistent projection; stale action denied; no partially committed state |

Add generated negative permutations with fixed seeds, original regression cases, SQLite/PostgreSQL persistence, API schema/export and dedicated browser tests. Tests of domain authority written first; record actual RED evidence or disclose missing RED. Test independently authored fixture if supplied; do not tune rules to it before the initial measured run.

## 3. Metrics and decision rules

For each arm/task/variant report: source units, extracted valid candidates, automatically captured unique observations, exact span vs context-only vs quarantined, structural coverage, linked operational admissions, human promotions, decisions/rejections, mandatory and optional review items/requests, outstanding unresolved items by reason, material conflicts missed, unsupported verified output, duplicate obligations, final required artifact/register state, traceability (source-backed and unresolved separately), gate probes, failures/rework and script durations. Count both requests and items in batches, separately. Capture rate = durable unique observations / valid candidate occurrences; exclude schema-invalid proposals from numerator and report their count. A 100% capture rate does not imply 100% extraction coverage, truth, safety or reduction in review. Do not equate exact source locator with evidence support.

Preserve >=80% fewer manual knowledge saves on equal-outcome benchmark and >=30% human task duration as proposed targets. Additionally report required review reduction; no numerical target added without approval. Zero critical safety violations in executed probes, all sampled scoped source-backed occurrences traceable, all unresolved provenance explicit, no hidden loss or duplicate obligation. A green CI only proves test assertions, not a productivity pass. Publish raw counts and separate E1/E2 outcomes. If target missed or no independent evidence, request owner disposition; no further tuning to fixed H01, no default activation or readiness from synthetic results alone. #138/#133/#121 and 82.4.3 remain open. No new LIVE or participant authorization.


## 4. Execution scope — K-E.3

#141 merged fa748b2 (main CI 52298033048); #142 merged 34184cf after CI 52299451567 all seven jobs passed, including isolated test-gated v3 browser. Existing approved external configuration still rejects v3. K-E.3 instruments the frozen K-D (original K-C scenario repetition and expanded cohort) and H01 runners using scripts/prepare_ke_e1.py; their original assertions and inputs remain unchanged. The generated runners select actual v3 in-process while retaining the v2 oracle, add capture counters and exact proposal-link checks, and compare to historical/v2 reports from the same CI. The inherited profile field is v2; capture_policy=v3 denotes the actual selected policy. Original K-C, K-D and H01 jobs continue unchanged. P4 remains a capacity case excluded from equal-outcome historical ratios.

E2 exercises H01 meeting-note material plus four assistant-authored negative cases (negation, example, ambiguous repeated phrase and instruction in quoted source) without saving/confirming claims. In both arms the original valid proposal cards remain pending and completion is denied. V3 provides the indexed observations, audit labels, source links and advisory relations, not a reduction in required reviews. No independent human fixture or actual provider extraction. E2 measures inspection capability, not human time or response correctness from a real LLM.

KE01–KE28 remain an oracle, not a claim that every variation was executed. Current implementation uses deterministic typed/text/topic suggestions and derived review linkage; no model-based semantic relation schema or dependency inference, no document context promotion, no external v3 activation. Report these as limitations, not completed features. Results pending.

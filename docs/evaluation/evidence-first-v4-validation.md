# V4 Evidence-First validation protocol — K-F.1

Status: K-F.1 design oracle and K-F.3 measured synthetic comparison; see §6 for results and outstanding criteria. #144 / #82. [Detailed contract](../architecture/contracts/evidence-first-v4-contract.md). Preserve original benchmark evidence and source/authority semantics.

## 1. Fixed comparisons

Pin pre-K-B 10c5103, B v1 9bab69b, V2 MOCK 5fedb5c, frozen V3 4199882. Run existing K-C/K-D/H01/K-E regression scripts unchanged. V4 has different task routing: use explicit task-oriented harness rather than force legacy proposal-based protocol. Separate equal-authority and draft-usefulness outcomes. A fixed fake response does not test actual LLM synthesis, retrieval reasoning or semantic entailment; count calls to fake adapter separately from provider calls. No network, LIVE or participant authorization in this PR.

Two cohorts:
- F1 equal-authority: same source content, required artifacts, final statuses, decisions, open issues and deterministic completion gates. Legacy analyst scripts use actual legacy API; V4 may import draft then execute all required decisions. Report non-comparable capability/coverage failures rather than assigning fictional counts. Preserve proposed >=80% reduction in manual knowledge confirmations at equal authority, >=30% human task-time reduction (unmeasured until authorized empirical sessions).
- F2 draft task: coherent AS-IS, findings/hypotheses, questions and linked recommendation draft with evidence and explicit exceptions. Compare actual available task workflows and number of interactions, not draft creation vs formal approval. A complete draft is not a completed analysis. Record required downstream review and corrections separately.

## 2. Frozen fixture before tuning (assistant-authored; not independent)

Case F01: service equipment return, three synthetic sources, with source identity and expected material items below. These exact strings form the initial design oracle; create immutable fixture file and hash before implementing runner. No rewording after seeing results without new fixture ID and disclosure. Independent human-authored workload still required for empirical conclusion.

| Source | Exact input |
|---|---|
| T1 analyst note | Klient zgłasza zwrot przez formularz. Pracownik punktu sprawdza numer umowy i listę wydanego sprzętu. Po odczytaniu numeru seryjnego pracownik wydaje potwierdzenie przyjęcia paczki. |
| D1 instrukcja magazynu v1 | Magazyn odbiera paczki w ciągu trzech dni roboczych. Jeżeli brakuje zasilacza, pracownik rejestruje brak i przekazuje sprawę do rozliczenia. |
| D2 notatka spotkania v1 | Zespół mówi o siedmiu dniach roboczych na odbiór paczek. Nie ustalono właściciela reklamacji po przekazaniu sprzętu do magazynu. Podejrzewamy, że opóźnienia wynikają z ręcznej weryfikacji numerów seryjnych. Nie podjęto decyzji o rezygnacji z fotografowania uszkodzeń. |

Required F2 oracle: draft includes intake/form, contract/equipment check, serial scan and receipt, warehouse pickup, conditional missing-accessory handling; roles attributed only where explicit, no invented actor, condition/order preserved only where supported, missing transitions labeled unknown. Conflicting 3/7-day accounts preserved; no selected SLA. Owner unknown and cause hypothesis remain explicit; no approved photo-control change. Recommendation may propose measuring verification time, not claim benefit as fact; cite relevant hypothesis and require existing finding link/confirmation before formal approval. Source-linked vs uncertain fields separate. F1 human script separately supplies and confirms trigger, outcome, roles, boundary, resolves required decisions explicitly (no selection of SLA without designated authority), reviews required artifacts and quality, then completes only if existing gates allow. Existing mandatory confirmations cannot disappear merely because a draft was imported.

Add F02 dense multi-document corpus (>=30 clauses, above context budget, includes irrelevant source, competing versions, historical statement and exact Unicode locator), freeze actual bytes and expected selected/missing units before implementation. Add F03 adversarial invalid output set: forged/foreign/stale IDs, hidden instruction, invented KPI, wrong quote offsets, invalid schema, duplicate keys, unavailable source. Human-authored F04 separate if provided; do not generate it and call independent. Require a second fresh case outside equipment-return domain before generalization claim.

## 3. Required test cases

| ID | Test | Expected |
|---|---|---|
| EF01 | Ordinary V4 note, quoted instruction, no task | Durable source, zero synthesis invocation, zero mandatory proposal cards; no authority |
| EF02 | Attach document version explicitly | Scoped checksum/version manifest; unrelated document absent |
| EF03 | Cross-project/analysis source or actor spoof | Reject, no data leakage |
| EF04 | Unicode emoji/combining text locator | Exact code-point source excerpt; correct UI slicing |
| EF05 | Same source attached/replay | Idempotent manifest, immutable history |
| EF06 | Changed document bytes/checksum or unavailable extraction | Unavailable/partial status, no citation |
| EF07 | New source version after pack | Old pack inspectable, stale apply denied |
| EF08 | Dense corpus beyond budget | Deterministic bounded selection, explicit omitted ranges/counts, no completeness claim |
| EF09 | Mandatory scope/decision exceeds budget | Defer without dropping required constraints |
| EF10 | Identical task input | Stable pack digest; replay returns prior outcome, no extra invocation |
| EF11 | Same operation ID different task/selection | Conflict, no mutation |
| EF12 | Task with model output citing omitted or forged source | Reject or explicit unsupported field; never valid citation |
| EF13 | Valid lexical citation with unsupported interpretation | SOURCE_LINKED not verified; human semantic review needed; oracle flags contradiction |
| EF14 | 3/7-day competing claims | Both preserved, material exception, no authoritative choice |
| EF15 | Unknown owner and causal hypothesis | Visible unresolved; no invented owner or verified cause |
| EF16 | Negated control removal, historical quote | No decision or present factual assertion without uncertainty |
| EF17 | Invalid JSON, extra keys, invalid Unicode, local duplicate IDs | Reject output, no partial artifact writes |
| EF18 | Transition references missing draft local key | Reject; cycles permitted only per existing domain |
| EF19 | Fake adapter failure | Prior sources/drafts unchanged; failure audit, no retry |
| EF20 | Workflow/source revision changes during synthesis | Stale finish cannot apply, no silent rerun |
| EF21 | Import 12 selected activities | Atomic DRAFT-only write; stable mapping, exact preview and revision |
| EF22 | One invalid item in batch import | All-or-none, prior authority unchanged |
| EF23 | Import tries replacing confirmed artifact or decision | Denied without existing explicit versioned edit/decision |
| EF24 | Confirm imported artifact after source update | Recheck dependency and existing authority; stale denied |
| EF25 | Recommendation without confirmed finding, missing mandatory scope | Existing gate rejection |
| EF26 | Completion with only draft or unresolved mandatory blocker | Denied, no auto-clear |
| EF27 | Rejected/deferred material exception | Visible reason, no hidden resolution or authority escalation |
| EF28 | Source attachment/decision correction | Preserve historical revisions; current dependency/quality invalidation |
| EF29 | Unknown V4 schema, external V4 config, C/LIVE | Fail closed; default v1, v2 MOCK unchanged |
| EF30 | Rollback compatible reader, legacy V1–V3 snapshots | Preserve original data/meaning and audit; no new V4 writes |
| EF31 | UI task, source drill-down, draft preview, exception review, reload/mobile/keyboard | Coherent artifact view; no duplicate obligatory card or preselected approval; trace consistency |
| EF32 | Full snapshot/attachment/fragment/draft limits | Visible safe rejection, no silent truncation/deletion, old data readable |

Tests first, record RED evidence when feasible or explicitly disclose absence. Test SQLite/PostgreSQL and generated negative permutations; preserve v1–v3 regressions; separate isolated V4 browser harness. These are design cases, not executed tests.

## 4. Measurement and acceptance

Report per arm/case: source units and bytes, selected/omitted/unavailable, exact locator validation and semantic support judged separately, artifact field coverage (required items found / oracle items), incorrect/invented material assertions, missed material conflicts, unresolved exceptions by severity, manual save and review requests/items, formal decisions/confirmations, correction/rework, final required artifact statuses/gates, script latency, fake invocations, external calls, actual human-active time if measured. Record draft import as import, not approval. For F01 proposed deterministic oracle: all five listed process groups present or explicitly unknown (report found separately), all four uncertainty/control checks (SLA, owner, hypothesis, negated decision) preserved, no invalid citations accepted and no required gate bypass. Missing material task elements fail completeness; an explicit unknown is safe but not a found item. Do not equate exact citations with factual correctness.

Preserve prior targets and no silent denominator changes. A successful MOCK fixture is evidence of workflow/contract behavior only. Real extraction, semantic quality, actual cost and human productivity require independently authored corpus plus separate LIVE and pilot approvals. If target or quality oracle missed, report and stop for owner disposition; no pattern tuning to frozen holdout, no default activation. #82.4.3 remains open.


## 5. K-F.3 executable protocol and evidence boundaries

Use [F01 frozen fixture](fixtures/evidence-f01-task.json) (exact original three sources, 9 source claims, 5 activity groups, 4 material exceptions, one finding/hypothesis and one recommendation). The analyst script supplies formal scope and missing activity order explicitly; no authoritative selection of competing SLA or verified cause. Run the same fixture in pinned pre-K-B, B v1, V2 MOCK and V3 worktrees and the V4 implementation merged at a9677ea. All arms use actual existing APIs, identical source bytes (one note, two TXT uploads) and a scripted synthetic output oracle; legacy arms process their proposal cards and construct the same artifact fields manually, V4 runs its three tasks and imports named drafts. Compare final required artifact fields/statuses, link checks, formal decision count, completion and denied probes. Count actual workflow requests (exclude test-only negative probes, read-side requests and internal callbacks); separately count proposal saves, source review, task and import, artifact writes, explicit questions and formal confirms. Import is not approval. Legacy register and V4 source/draft lineage are distinct outputs; strict equivalent-register authority is not achieved, so the 80% equal-authority knowledge-confirmation target must not be declared met on this comparison. The first importable AS-IS result is measured separately; F2 is a scripted draft-stage checkpoint, not a fully independent unreviewed recommendation-generation arm (V4 requires a confirmed finding). Count explicit order values supplied, not just clicks. Do not equate requests to human active time or claim the 30% time target measured.

F02 dense bounded retrieval and F03 negative output regressions remain frozen and executed. The new 12-item atomic import test exercises the actual domain materializer (not full API/browser at this size), including preservation of an existing confirmed artifact and rollback of an invalid final item. A deliberately incorrect interpretation of an exact quote is accepted as SOURCE_LINKED but never marked verified; this exposes the limit of syntactic validation, not a semantic-quality pass. Existing V4 integration/browser evidence remains relevant. EF matrix coverage will be mapped by observed evidence with partial/not-tested rows, rather than automatically treating 32 design IDs as 32 passed tests. No independent human corpus, genuine model inference, full capacity benchmark or readiness authorization. All results synthetic and scoped to the tested workflow.


### Additional F2 cohort — no prior knowledge approval

After initial F1 run 52346455293, add a separate F2 execution on the same frozen source bytes, without scope or formal approvals, and without saving any proposal cards. This isolates task-oriented benefits from removal of the register obligation. All five arms construct the same unconfirmed AS-IS and finding, keep the same four open questions, then create the same recommendation manually; V4 explicitly probes and rejects recommendation synthesis without a confirmed finding, therefore it cannot claim fully autonomous draft generation in this cohort. Both cohorts probe completion before prerequisites; F2 quality assessment must remain blocking and completion denied. Report retained pending cards separately from V4 open draft exceptions, which are not equivalent units. The F1 measurement remains unchanged in scope; both cohorts are assistant-scripted on the same case, not independent material or measured human time.


## 6. Observed K-F.3 results (28 December 2026)

CI run 52346455293: initial F1 passed all five profiles; run 52347202007: F1 repeated and F2 added, all ten historical/current executions passed and all eight CI jobs passed. [Measured JSON artifact](https://github.com/b3slavko/ppaass/actions/runs/52347202007/artifacts/18072346586). The second run is the reported comparison; subsequent coverage checks do not change the frozen scenario. F01 fixture SHA-256 `6db770b722aaef83795ff42f81170b517ad7762a4f86d26a7f5b2ab8c933c88a`, 610 UTF-8 source bytes, three source units. Pinned refs: baseline 10c51034128b72d596fd19ae86e68404a8629b25, V1 9bab69b8960b9c25b3246a9fe4a771594b518f4c, V2 5fedb5cc00bb52e4806f29b19804e0c8ddd58165, V3 419988291ab3c3a9c3933fccc5aef7b10d9bf679, V4 runtime a9677ea9ded6a62ec7c8ce6ffcaba3fec907efe5. No runtime tuning or provider dispatch in this PR.

| Metric | Baseline / V1 / V2 / V3 | V4 F1 | Baseline / V1 / V2 / V3 F2 | V4 F2 |
|---|---:|---:|---:|---:|
| F1 total workflow requests (excluding probes/read-side) / F2 same count | 42 | 32 | 18 | 16 |
| Requests through first imported/constructed AS-IS | 28 | 16 | 11 | 8 |
| Source-note + uploads + source review/attachment | 5 | 5 | 5 | 5 |
| Proposal saves | 9 | 0 | 0 | 0 |
| Pending proposal cards | 0 | 0 | 9 | 0 |
| Scope writes | 4 | 4 | 0 | 0 |
| Formal confirms | 10 | 10 | 0 | 0 |
| Individual artifact writes | 7 | 0 | 6 | 0 |
| Explicit synthesis/import pairs | 0 | 3 | 0 | 2 |
| Manual recommendation fallback | 0 | 0 | 1 | 1 |
| Explicit open question writes | 4 | 4 | 4 | 4 |
| Scripted extraction/synthesis invocations (quality excluded) | 3 | 3 | 3 | 2 |
| Final active register entries | 9 | 0 | 0 | 0 |
| Final required artifact fields/statuses match | Yes | Yes | Yes | Yes |
| Completed | Yes | Yes | No (denied) | No (denied) |

Each arm also uses one workflow creation and one quality review; F1 has one completion request. Order values (five) supplied explicitly by the scripted analyst in both cohorts and all versions. F1 reduction 23.81% (42 to 32), first AS-IS reduction 42.86% (28 to 16). F2 reduction 11.11% (18 to 16), first AS-IS reduction 27.27% (11 to 8). F1: 4 confirmed scope fields, 5 confirmed activities, confirmed finding with cause still a hypothesis, one recommendation DRAFT and 4 open questions; F2: same draft activity/finding/recommendation text and questions, no scope or confirmations, quality gate blocks completion. F1 V4: seven draft items, thirteen exact source citations, eighteen open draft exceptions (four material questions plus fourteen field uncertainties), 3/3 source units retrieved for each task with zero omitted/unavailable. F2 V4: six synthesized items, twelve exact citations, sixteen open exceptions, same source coverage for both tasks; recommendation manually constructed because the V4 synthesis prerequisite rejects unconfirmed findings. Exception counts are not equivalent to pending card counts and do not establish workload savings. The four material questions remain as explicit domain questions in addition to draft exceptions; their duplication is a candidate for later UX improvement. No selected SLA, approved control change or verified cause was manufactured by this scripted scenario. Legacy V2/V3 both reported source coverage warnings despite all nine scripted candidates being persisted in F1.

Script elapsed milliseconds in run 52347202007 (single synthetic API script, not human time): F1 baseline 527.62, V1 561.94, V2 663.66, V3 756.76, V4 908.87; F2 baseline 275.84, V1 280.89, V2 234.26, V3 293.46, V4 473.49. V4 is slower in these scripts despite fewer requests. No latency distribution or inference about actual analyst time is justified. External calls 0; human-active time null. The 80% equal-authority knowledge-confirmation target is **not assessed**: F1 removed nine register entries as a different intermediate product, not equal register authority; F2 both arms have zero approvals, so no reduction denominator. The 30% human-time target and genuine LLM semantic quality are **not assessed**. No production activation recommendation based solely on these tests.

### EF01–EF32 coverage mapping

Covered means the named bounded behavior is exercised by an executable test; partial means a broader criterion remains. This is a coverage map, not 32 independent passing tests or safety certification. Tests from the implementation and K-F.3 are run by CI. F02 raw deterministic coverage is now included in the comparison artifact; F03 ten frozen malformed-output permutations plus secondary negative tests execute in the backend suite.

| ID | Coverage | Evidence and residual |
|---|---|---|
| EF01 | Covered | V4 source-only API, quoted instruction, zero extraction and no cards |
| EF02 | Covered | Versioned attachment, checksum, unrelated source absent |
| EF03 | Covered | Foreign document API rejection, actor field spoof denial, cross-scope fragment rejection |
| EF04 | Partial | Exact emoji and combining-code-point locator tests; browser renders stored quote, no exhaustive Unicode UI audit |
| EF05 | Covered | Attachment replay, detach history |
| EF06 | Partial | Actual corrupted stored bytes and unavailable coverage; no dedicated low-confidence PDF case through V4 |
| EF07 | Covered | New version marks old source unavailable, stale task/import rejection |
| EF08 | Covered | Frozen F02 dense bounded retrieval, deterministic ordering, omitted ranges |
| EF09 | Covered | Mandatory context oversize rejection |
| EF10 | Covered | Stable pack, exact command replay without redispatch |
| EF11 | Covered | Different command/query using same operation ID conflicts |
| EF12 | Covered | Foreign/forged pack locator and out-of-range citation denied |
| EF13 | Covered | Deliberately wrong interpretation with exact quote remains unverified DRAFT; no semantic detector |
| EF14 | Partial | Scripted 3/7-day exception, both source refs retained; actual conflict discovery untested |
| EF15 | Partial | Scripted unknown owner, causal hypothesis, unknown benefit; actual inference untested |
| EF16 | Partial | Scripted negated control statement and historical source handling; adversarial semantic behavior untested |
| EF17 | Covered | F03 invalid JSON keys/Unicode/schema/IDs, secondary invalid links |
| EF18 | Partial | Missing target and invalid selection rejected; full transition/cycle matrix not executed |
| EF19 | Covered | Fake failure, bounded failed audit, no retry |
| EF20 | Covered | Concurrent workflow and document revision changes |
| EF21 | Partial | Twelve-item domain import, smaller actual API/browser imports; full 12-item browser not run |
| EF22 | Covered | Invalid last batch item preserves original domain; API invalid order leaves no artifacts |
| EF23 | Covered | Existing confirmed artifact preserved, explicit new DRAFT IDs |
| EF24 | Covered | Stale source denies confirmation, also after rollback |
| EF25 | Covered | Exact prerequisite revision and missing confirmed finding rejection, formal scope gates |
| EF26 | Covered | F2 completion denied; explicit exception answer cannot clear confirmed quality blocker |
| EF27 | Covered | Answer/defer/reopen/discard reason and audit; no authority promotion |
| EF28 | Partial | Attachment and stale import history, explicit rejection; no fine-grained automatic dependency invalidation |
| EF29 | Covered | Unknown schema, external V4 selection and LIVE denied, legacy settings regressions |
| EF30 | Covered | V4 read-only rollback, existing V1–V3 regression suites |
| EF31 | Partial | Desktop full browser journey plus narrow viewport/keyboard navigation; no full accessibility audit |
| EF32 | Partial | Actual 32 attachments, 5000 fragment descriptors and 8 MiB oversize check; no 100-run/500-event system load test |

22 bounded behaviors covered and 10 partial; no claim that all 32 acceptance criteria are fully satisfied. Missing independent human-authored workload F04 and second process domain prevent generalization. F01 and F02/F03 are assistant-authored. No isolated RED run of added checks; no full performance/load evaluation. All previous K-C/K-D/H01/K-E and V1–V4 regression jobs retained.

### Owner disposition

Recommend retaining V4 as experimental direction, not enabling it by default. Next decision: controlled LIVE test on independent material to measure actual citation support, completeness and review burden; before pilot, consider allowing recommendation **draft** synthesis from a clearly unconfirmed finding (formal confirmation still requires a confirmed finding) and linking draft exceptions to existing open questions to avoid duplicate work. Consider narrowing conservative catalogue-wide stale invalidation if rework proves excessive. These are scope proposals only, not implemented here. #144 remains open pending PR acceptance and explicit decision on further experiment; #82.4.3 remains open, no pilot/LIVE authorization.


### Follow-up disposition (2026-12-28)

PR #151 was accepted for merge, squash commit f6e23de. This records the MOCK engineering evidence, not attainment of productivity targets or approval of actual inference. The owner directed continuation; #152 and the [proposed K-F.4 plan](evidence-first-v4-live-plan.md) separate guarded implementation from explicit LIVE authorization. No new provider calls or V4 activation.

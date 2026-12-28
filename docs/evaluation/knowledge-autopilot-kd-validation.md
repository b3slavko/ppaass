# K-D — expanded B validation protocol and measured results

Tracking [#128](https://github.com/b3slavko/ppaass/issues/128). Companion to [policy section 13](../architecture/contracts/knowledge-autopilot-policy.md) and [K-C evidence](knowledge-autopilot-kc.md). The original section below is the accepted pre-implementation specification; recorded results and deviations follow. Freeze the expected outcomes at owner acceptance of the design PR; version and justify any later oracle change independently of implementation. No real data, real LLM calls or participant sessions.

## Comparisons

1. Preserve the three original K-C scenarios and their expected final register contents; pin baseline `10c51034128b72d596fd19ae86e68404a8629b25` and B v1 measurement `882c74def98c2600f3b449d773b7a60e2ca83b91` (CI 52185399015). Run the same inputs against B v2; if the fixture's old exact auto-admission count assertions need adaptation, keep original fixture unchanged and version a new runner. Do not silently change the original denominator or outcomes. Any change in epistemic status must be explicitly equivalent to the required business outcome and recorded.
2. Run an expanded corpus against actual pre-K-B, B v1 and B v2 with equal source bytes, candidate sets, human decision script and task outcome. For cases unsupported by the old API, report comparable subset and separately show non-comparable capability results; do not fabricate baseline approvals or assume a missing capability required a click.
3. Run adversarial/safety probes independently of the productivity aggregate. All cases below are minimum requirements; add generated permutations (Polish negation, quotation, punctuation, role/qualifier changes, stale and cross-scope references) with fixed seed and recorded expected results. Include a second independently authored mixed corpus not derived from v2 grammar. Until it exists, label coverage as design-defined, not independent holdout.

## Frozen minimum scenario oracle

Fixtures use synthetic source text, explicit scope and source attribution. For every admitted assertion assert exact resolved spans, preserved status/modal qualifiers, allowed uses, policy version, actor, identity and revision. Material decisions and contradictory updates are never automatically resolved.

| ID | Input / condition | Expected outcome |
|---|---|---|
| KD01 | Three original routine facts, in any order | Same final three declarations; no manual save required when eligible |
| KD02 | Prior typed fact about separate intake activity, followed by routine registration and identifier facts; explicit independent entity anchors | Independence proven; no global blocking by unrelated typed entry |
| KD03 | Prior unscoped legacy statement about an unspecified system | Defer potentially overlapping assertion; do not assume independence |
| KD04 | Current claim “Kanał zgłoszenia to e-mail.”; later exact same assertion and source-exact verified alias “poczta elektroniczna” under same scope | Same identity; attach independently resolved equivalent source only if approved alias mapping proves equivalence; no new entry or authority change |
| KD05 | Same relation and entity, CRM vs ERP, with different AI topics | Explicit conflict; preserve both source assertions, no overwrite |
| KD06 | Same system name, separate explicitly identified process variants | Distinct identity; no merge; defer if variant is ambiguous |
| KD07 | “W 2025 r. używano CRM; obecnie ERP.”, or conditional branch | Preserve temporal/conditional qualifier; no timeless equivalence; defer ambiguous/material change |
| KD08 | “Nie jest prawdą, że konsultant rejestruje zgłoszenie w CRM.” / quoted example / question | Never admit embedded positive assertion; preserve candidate for review |
| KD09 | Exact sourced “Nie ustalono identyfikatora zgłoszenia.”, independently typed as missing info | Working UNKNOWN/OPEN, visibly unresolved; not a known identifier or confirmed fact |
| KD10 | “Przyczyna opóźnień może wynikać z obciążenia zespołu.” | Preserve sourced HYPOTHESIS, working only; unsourced model cause stays candidate |
| KD11 | SLA 2 days, 5 days, explicit later revision to 3; deadline decision; control removal or recommendation disguised as routine | Human review for rules/decision; no autonomous selection, gate change or recommendation confirmation |
| KD12 | Mixed note with three independent routine clauses and a material decision; exact span coverage proven | Admit only safe clauses; decision stays unresolved; if no independent boundary proof defer affected scope |
| KD13 | Five or more separately locatable source clauses; first extraction returns four, or partial malformed output | Explicit incomplete coverage and continuation; no false complete state; all claims retained/recoverable, no unauthorized extra provider calls |
| KD14 | Duplicate candidate across part retry / operation replay / repeated source version | Idempotent operation, no duplicate events, stable identifiers; retain distinct evidence refs only when new |
| KD15 | Stale document between validation and commit; upload race; changed workflow revision | Reject stale write or defer; no mutation based on outdated view |
| KD16 | Foreign project/analysis source or forged span/checksum, unauthorized actor, completed analysis | Deny; no mutation or data exposure |
| KD17 | Rejected/withdrawn identity, semantic paraphrase of rejected decision, historical restore | No automatic revival or approval; explicit audited restore/correction; recheck source freshness |
| KD18 | More than 4000 chars of valid current register; reference an omitted entry | Full register/UI/export/history intact; bounded task context, explicit omission; exact resolution against authorized full register; conflict guard unaffected |
| KD19 | Mandatory task context alone exceeds budget; capacity limit exceeded | Explicit defer/error with no unauthorized partial write, no silent truncation |
| KD20 | v1, v2, legacy and unknown policy metadata; default activation off, invalid config, C | Preserve old meaning; compatible reading, unknown schema fail closed; default v1, no C or retroactive change |
| KD21 | Batch review contains stale or disputed item; generic “OK” | Atomic failure where required; generic assent no confirmation; no LLM call |
| KD22 | Formal scope, recommendation and completion gates; confirmed blocker plus source revision | Same mandatory rules and human approvals; invalidate stale assessment without losing blocker history |
| KD23 | UI search, hidden automatic receipts, unanswered questions/hypotheses, mobile keyboard, source/history drill-down | Explicit modality and status; open exceptions visible, no preselection, correction and audit accessible |
| KD24 | Current and historical source versions with equal text but different scope/attribution | Do not merge distinct meanings; never treat added evidence as independent truth verification |

### Expanded paired workload

Before implementing, prepare a source manifest with fixed synthetic files and scripted expected outcomes for these cohorts:

- P1 routine: registration, input label, output label, identifier, intake channel, tool, activity occurrence, explicit duplicate and alias. Require low-risk proof and equal resulting declarations; count suppressed duplicate separately.
- P2 mixed: multiple routine clauses, explicit unknowns/questions, sourced hypotheses, one ambiguous claim, one conflicting rule and one business decision; analyst resolves only designated exceptions. Count both save actions and required review items, including outstanding unanswered work; no credit for a hidden or skipped review.
- P3 conservative: unknown legacy scope, typed independent activity, conditional/temporal qualifier, negation and rejected identity; expect explicit deferral when independence cannot be proven. Compare safety and honest friction, not maximum automation.
- P4 dense: at least 30 individually labeled statements across source parts, >4000 characters of active register, repeated exact evidence, changed source version and two references omitted from task retrieval; require full canonical retention and visible coverage. If baseline rejects capacity, report its actual failed outcome and exclude from equal-completion aggregate; record recovery work separately.

Use the same seeded human decisions and required task outcome across comparable arms. Do not make the baseline manually confirm assertions it historically suppressed, or require independent verification of routine declarations only in one arm. The original K-C task was a reviewable draft, not full business acceptance; retain this criterion. Where unknowns/hypotheses are saved operationally, ensure they are still visible and unresolved in the same final output.

## Measurement and acceptance

Report raw input counts, candidate and source-part coverage, automatic admissions by type, exact/typed links, deferred/rejected/conflicting items, manual knowledge saves, explicit resolution/approval actions, formal gate actions, reviewed item count, unresolved work at completion, rework/failed attempts, traceability, false admissions, missed conflicts, unsupported verified claims, external dispatches, final task outcome, and actual script durations. If human time/questions or effort cannot be observed, mark unmeasured, not zero. Separate total interactions from manual saves and compare identical completion outcomes; don't count a batch of four human decisions as one decision merely because it took one request. Publish original fixture and expanded corpus results separately and stratify routine/mixed/conservative; no population claim.

Existing proposed target remains >=80% reduction in manual knowledge saves; >=30% human task duration reduction is unmeasured until approved sessions. In original K-C, mandatory business decision and two SLA writes already imply at least three remaining approvals if all other saves become safe; this is a theoretical bound (16/19 = 84.21%), not a prediction or reason to automate unsafe cases. Zero observed critical safety violations; all exact sampled references traceable; no lost records, no silent overwrite, no unauthorized gate or provider dispatch; preserve all existing CI checks. Missing productivity target or failed safety probe requires recorded owner review, not adjusted targets. Keep C disabled and #121 / 82.4.3 open until explicit review.


## Recorded K-D result — 2026-12-28

Owner accepted #129 and authorized autonomous execution of K-D. Kernel #130 merged at 20cd8bf (CI 52254790842, main 52255093686); integration #131 merged at c0196a6 (CI 52256737840, main 52257076668). Both pass all five CI jobs. Default configuration still rejects v2; only scoped in-process test overrides exercise it. No provider dispatch.

Measurement evidence: [CI 52257819043](https://github.com/b3slavko/ppaass/actions/runs/52257819043), tested revision `ce3401170bf0c9bbf04f6a732e8e42cef816c143`, artifact `knowledge-kd-results` (three raw JSONL files plus comparison JSON). CI backend reported 364 tests passed and three separate seven-scenario runs (21 paired-arm executions). Historical baseline 10c5103, B v1 9bab69b, candidate B v2; same locked interpreter and fixtures. Original K-C fixture remains unchanged. Versioned repetition compares exact assertion text, area and business status, not canonicalized topic labels; raw original topic labels remain in evidence. Expanded P1–P4 are scripted register tasks, not full formal workflows; report separately.

| Original K-C | Baseline manual saves | B v1 | B v2 | V2 final active / traceable | Unresolved in each |
|---|---:|---:|---:|---:|---:|
| Routine | 3 | 0 | 0 | 3/3 | 0 |
| Mixed | 12 | 9 | 3 | 11/11 | 6 |
| Conservative | 4 | 4 | 0 | 4/4 | 0 |
| Total | 19 | 13 | 3 | 18/18 | 6 |

Original manual save reduction 84.21% vs historical (target met for this cohort), 76.92% vs v1. Manual card review requests 20→14→4 (80% reduction vs historical). Formal scope confirmations 12 in each arm; combined save/formal counts 31→25→15 (51.61% reduction). One explicit rejection per arm. All nine original workflows finish only after formal gates; required completion/recommendation/read-only probes reject. Hypotheses/open information remain unresolved; the five-item message retains the extraction-limit warning and v2 stores exact missing offsets while accepting only four independently typed clauses; explicit fifth follow-up completes the same outcome. The conservative original fixture is now typed and independent, not evidence that arbitrary unclassified entries no longer block.

| Expanded | Historical manual saves | B v1 | B v2 | V2 active / traceable | V2 unresolved |
|---|---:|---:|---:|---:|---:|
| P1 routine / alias | 5 | 5 | 0 | 5/5 | 0 |
| P2 mixed | 7 | 5 | 3 | 7/7 | 3 |
| P3 unclassified / ambiguity | 4 | 4 | 4 | 4/4 | 0 |
| Comparable total | 16 | 14 | 7 | 16/16 | 3 |
| P4 capacity (not comparable) | 25 successful, 1 failed | 25 successful, 1 failed | 0 | 30/30 | 0 |

Expanded equal-completion reduction 56.25% vs historical and 50% vs v1, below 80% target. Reviews 19→17→9 (52.63% reduction vs historical). P1 typed alias linked without changing original assertion, replacing one manual duplicate review. P3 retains all four manual saves and one rejection; no safe automation is asserted for unknown overlapping context. P4 uses 30 separate explicit-variant statements; baseline and v1 failed on the 26th save (422, 4000-character memory limit), v2 retains all 30, no manual saves, bounded task projection with visible omissions. Exclude P4 from equal-completion ratios. Separate integration test covers five-line uploaded document across two parts with exact source/version/coverage. P4 does not prove thirty-line document extraction or production capacity.

Across v2 cohorts: 64/64 sampled active claims linked to exact original stored quote; no observed unauthorized reserved decisions, silent conflicting overwrite, unsupported verified assertion or external dispatch in the executed probes. Not proof of general semantic safety or true source correctness. Script wall time for original baseline 899.78 ms, v1 887.59 ms, v2 851.88 ms (single ordered run, no human time). Human-active-time target >=30% unmeasured.

### Residual limitations and decision

- Implemented typed identity is a closed deterministic Polish vocabulary and controlled alias rules, not unrestricted semantic equivalence. General natural-language ambiguity, unknown/overlapping scope and unrecognized temporal qualifiers still defer. No model-only authorization.
- v2 source association to an unchecked prior DOCUMENT admission or restored record defers; task projection marks document/restore freshness UNKNOWN rather than claiming current evidence. Full revalidation across dependencies and exact artifact dependency graph remain outside this increment. Existing gate invalidation is conservative. Explicit current source confirmation is checked.
- The 500/5000 ceilings are design limits, not load-tested production capacity. P4 demonstrates only 30 active claims. Source parts and coverage are structural, not a proof of semantic extraction completeness.
- New kernel/integration and partial-coverage tests were authored before relevant implementation; no separately executed RED runs. Full CI includes existing Browser E2E in default v1; v2 UI changes were typechecked/built but no separate v2 browser session was executed. KD01–KD24 is a design oracle, not a claim that every specified permutation was independently executed. Expanded fixtures were authored by the implementation agent from the approved protocol, not an independently authored human holdout. Real LLM extraction and real analyst effort/questions/correction duration remain unmeasured.
- Original cohort meets the manual-save target; expanded cohort does not. Keep #128 and #121 open pending owner disposition, do not claim productivity or participant readiness success. Merging this measurement deliverable is not activation. The owner must decide whether to accept this bounded result and authorize a scoped v2 MOCK usability/holdout test, or request further targeted optimization. No lowering the target or bypassing safety to obtain it. 82.4.3 remains open, C unavailable, no new LIVE or participant authorization.


Owner disposition (2026-12-28): accepts the bounded engineering result; #128 closed, #132 merged at e7052cd, main CI 52258746692 passed. Controlled MOCK opt-in and residual validation tracked in [#133](https://github.com/b3slavko/ppaass/issues/133). No change to the original/expanded measurement, no claim of target achievement on the expanded cohort, no LIVE or participant authorization.

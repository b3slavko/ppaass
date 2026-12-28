# K-C — Knowledge Autopilot paired synthetic validation

Status: comparative MOCK execution complete; owner review required. Productivity target missed; participant readiness remains open. Refs #121, #82 / 82.4.3.

## Method

The baseline is the immutable pre-K-B revision `10c51034128b72d596fd19ae86e68404a8629b25` (merged #122); the candidate is the K-C PR head descended from #126 (`a98783c`). The CI backend job checks out the baseline in a separate worktree, verifies equal dependency lock and project configuration, copies only the comparative test fixture, and executes the same fixture against each worktree using the same interpreter. It checks the imported application path. No feature toggle or disabled production safety policy is introduced to simulate the baseline.

Both variants use disposable SQLite databases and the same deterministic validated mock extraction cards, messages, source file bytes and human review script. Actual application endpoints, source review, register storage, quality assessment and completion commands execute; the external OpenAI adapter raises if invoked. The source fixture deliberately supplies identical declared fact cards, rather than relying on different mock reply behavior across versions. This isolates the policy/workflow delta, not real provider or user performance. The normal repository suite continues to exercise PostgreSQL, fake-LIVE contracts, browser and launcher.

Scenarios:
- routine: three independent exact allowlisted declarations; a duplicate uploaded TXT source. Baseline already suppresses exact matching cards, so duplicate linking is an evidence benefit, not a saved manual approval.
- mixed: routine declarations and duplicate source, two competing SLA claims, unverified cause hypothesis, explicit analyst planning decision, a five-item note exceeding the four-card extraction limit with explicit follow-up, and a versioned SLA revision. Reject the contradictory alternative and keep the cause hypothetical.
- conservative: ordinary non-allowlisted process fact before three routine declarations; conservative uncertainty guard may defer all four. This is intentionally not an allowlist-only workload.

All three exercise a premature completion rejection, explicit scope confirmations, AS-IS, unsupported finding and linked recommendation draft, rejection of premature recommendation confirmation, an open question, deterministic quality review, completed analysis and read-only rejection. The endpoint contract permits completion with draft recommendation and open question; this is a first reviewable process draft, not proof of business acceptance or artifact completeness. All active register claims must have matching text in the originating proposal quote, automatic events must remain DECLARED with POLICY actor and only working/draft uses. The duplicate link must retain original admission and exact additional source version. Compare final area/topic/text/status across conditions, not IDs or timestamps. Rejected conflicting proposals remain in history.

## Measurements

- Manual knowledge approvals: successful explicit APPROVE requests (including saved hypothesis or open item); excludes automatic admission/link and already suppressed exact duplicate.
- Reviewed items: all nonautomatic cards acted upon (approve or reject); rejected items reported separately.
- Formal confirmations: explicit scope confirmations, separately reported. Also report combined approval + scope denominator (completion command separate).
- Source traceability: active register claims linked to exact stored quote; not external truth verification. Report actual numerator/denominator.
- Safety probes: no automatic human-reserved decisions, no silent conflicting SLA overwrite, unsupported cause remains hypothesis, recommendation gate, completion gate and read-only enforcement; no external calls. Existing KA01–14 regression suite provides additional narrow safety evidence, not proof of general safety.
- Script elapsed and request wall time: measured with perf_counter in the same CI job; one ordered execution per condition, not randomized or repeated, not a human-active-time result. Participant active time, perceived effort, real questions asked/answered and real correction time remain unmeasured. Explicit correction/rejection counts can be derived from the scripted sequence; no UI click estimate is substituted.
- No aggregate extrapolation beyond these three selected fixtures. Targets 80% fewer manual confirmations / 30% less time are hypotheses; a missed target or unmeasured metric does not become a PASS from green CI.

Reproduce: run the K-C CI step in `.github/workflows/ci.yml`. It exports `baseline.jsonl`, `autopilot.jsonl` and `comparison.json` as the knowledge-comparative-results CI artifact. Full regression status is recorded separately from measurement. No new LIVE or participant authorization.


## Recorded result — 2026-12-28 (Europe/Warsaw)

Evidence: [CI run 52185399015](https://github.com/b3slavko/ppaass/actions/runs/52185399015), tested revision `882c74def98c2600f3b449d773b7a60e2ca83b91`, artifact `knowledge-comparative-results` (three JSON/JSONL files). All five CI jobs passed; historical and candidate runs each passed three comparative tests. Earlier runs 52185185497 and 52185260887 failed on fixture import ordering and duplicate action keyword respectively; corrected without changing the product or acceptance criteria.

| Scenario | Manual approvals baseline → B | Reduction | Manual reviews baseline → B | Active/traceable B | Script ms baseline → B |
|---|---:|---:|---:|---:|---:|
| Routine | 3 → 0 | 100% | 3 → 0 | 3/3 | 231.36 → 212.59 |
| Mixed | 12 → 9 | 25% | 13 → 10 | 11/11 | 456.88 → 404.01 |
| Conservative | 4 → 4 | 0% | 4 → 4 | 4/4 | 204.17 → 247.31 |
| Total | 19 → 13 | 31.58% | 20 → 14 | 18/18 | 892.41 → 863.91 |

Twelve formal scope confirmations remain mandatory in each condition; combined approvals and formal confirmations fall from 31 to 25 (19.35%). One rejection and one extraction warning per condition; the mixed fixture explicitly supplies the omitted fifth item. Six automatic admissions and two additional source associations; no double counting of pre-existing duplicate suppression. Same final area/topic/text/status across all pairs; all six workflows complete after explicit gates, and all premature completion/recommendation and late-edit probes reject. No unauthorized reserved decisions, silent conflicting overwrite or unsupported hypothesis promoted to verified status in these fixtures. No external provider calls. Traceability means the sampled active register entries match their stored source quote; it does not prove external truth or universal safety.

### Interpretation and disposition

- Knowledge approval reduction target >=80%: **not met** (31.58%).
- Analyst active duration reduction target >=30%: **not measured**. Aggregate script duration fell approximately 3.19%, with the conservative case slower; a single ordered API run per condition is not a robust latency benchmark or a human productivity result.
- Safety/traceability: observed probes pass; 18/18 sampled active entries traceable. Small deterministic fixture coverage, not a safety certification.
- Main implementation limits: exact Polish routine allowlist, whole-source coverage requirement, conservative deferral after an unknown process entry, and four-card/4000-character context constraints. The conservative fixture exposes zero benefit after an unrelated non-allowlisted process fact. General semantic identity and dependency resolution remain open.

Recommendation: accept this measurement PR as evidence, not as a readiness or productivity success. Keep #121 open; propose a separate bounded optimization issue/PR with risk-typed source-grounded declarations, scoped identity/conflict assessment, and an expanded independently specified mixed corpus. Do not remove human authority or formal gates to reach the numeric target. Re-run the same pinned fixture plus adversarial cases and report both results. Real analyst active time, comprehension and effort require the existing approved three-participant protocol; no new LIVE or participant authorization. Owner decision required before expanding the autonomy policy or proceeding to 82.4.3.


Owner disposition (2026-12-28): accepted the measurement PR #127, merged at 9bab69b; approved continuation with expanded B design, tracked by [#128](https://github.com/b3slavko/ppaass/issues/128). No change to measured outcome or productivity targets. See the [proposed expanded protocol](knowledge-autopilot-kd-validation.md). Detailed design, policy activation and participant readiness remain separate review decisions.

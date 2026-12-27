# K-C — Knowledge Autopilot paired synthetic validation

Status: protocol and executable fixture; results pending CI. Refs #121, #82 / 82.4.3.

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

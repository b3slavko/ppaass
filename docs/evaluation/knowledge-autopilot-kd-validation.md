# K-D — expanded B validation protocol (proposed)

Tracking [#128](https://github.com/b3slavko/ppaass/issues/128). Companion to [policy section 13](../architecture/contracts/knowledge-autopilot-policy.md) and [K-C evidence](knowledge-autopilot-kc.md). This is a pre-implementation test specification, not executed results. Freeze the expected outcomes at owner acceptance of the design PR; version and justify any later oracle change independently of implementation. No real data, real LLM calls or participant sessions.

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

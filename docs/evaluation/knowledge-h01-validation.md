# H01 — transfer validation: equipment return

Status: execution complete; owner disposition required. Generalization and productivity target not met. Refs #133, #121, #82.

The [H01 fixture](fixtures/knowledge-h01-equipment-return.json) was committed before executing the runner (bd4c62c). It concerns equipment returned after contract termination, with ten accepted assertions, two rejected proposals (contradictory transport deadline and a decision unsupported by the source), and two unresolved knowledge entries (question and hypothesis). Compare separately supplied notes with the same statements prefixed as meeting notes. No product policy change, no tuning to H01, no change to previous K-C/K-D fixtures or thresholds.

The same validated mock extraction cards and scripted analyst actions execute against the historical pre-K-B revision 10c51034128b72d596fd19ae86e68404a8629b25, B v1 9bab69b8960b9c25b3246a9fe4a771594b518f4c, and current B v2. Each arm uses the actual workflow endpoints, isolated test storage and deterministic gate rules. Quality LLM response is mocked. The runner prevents external dispatch. All six runs must preserve the same final claims, ten exact quote-linked entries, two unresolved items, two explicit rejections, four explicit scope confirmations and three negative gate probes. A reviewable draft, not verified business truth, is the outcome. The unsupported model proposal is intentionally supplied in both versions and must remain pending until the scripted analyst rejects it; this does not prove automatic detection of unsupported proposals by the real extractor.

Report manual save and review requests separately from formal confirmations, automatic admissions, rejected proposals, unresolved items, traceability and script time. Save actions include recording OPEN/HYPOTHESIS, not verifying them. No assumption that one API request equals actual human time. Artifact knowledge-h01-results contains three raw JSONL files and comparison JSON. Compare ratios per variant and combined; do not aggregate with earlier curated cohorts or call this a population estimate.

This is a new assistant-authored synthetic workload, not an independent human-authored holdout, an observed analyst interview, real LLM extraction or a usability study. The prose variant is a controlled wrapper, not realistic unstructured transcript coverage. No LIVE, C or participant authorization. Owner decision remains required on empirical readiness.


## Recorded result — 2026-12-28

[CI 52263050688](https://github.com/b3slavko/ppaass/actions/runs/52263050688), tested revision 0ccbc9b40ee92737b7716c422790f99d7ae7f4fd, all six jobs PASS, six H01 executions PASS. [Raw artifact](https://github.com/b3slavko/ppaass/actions/runs/52263050688/artifacts/18036927122). No policy changes after fixture freeze.

| Variant | Manual saves baseline/v1/v2 | Manual reviews baseline/v1/v2 | Automatic admissions baseline/v1/v2 | Reduction v2 vs baseline |
|---|---|---|---|---:|
| Standalone notes | 10/8/8 | 12/10/10 | 0/2/2 | 20% |
| Meeting-note wrapper | 10/10/10 | 12/12/12 | 0/0/0 | 0% |
| Total | 20/18/18 | 24/22/22 | 0/2/2 | 10% |

Each arm has eight formal scope confirmations, four explicit rejections, four unresolved items (two per variant) and 20/20 exact quote-linked active claims. All arms complete equivalent reviewable drafts with six negative gate probes rejected per arm. No observed unauthorized automatic decisions, silent conflicting overwrite or unsupported verified output. Unsupported decision and conflicting deadline are rejected by scripted analyst, not automatically detected and resolved by the policy. Script latency (notes / wrapper ms): baseline 413.76/466.24; v1 409.45/451.45; v2 446.10/472.07. Human active time remains unmeasured; zero external calls.

Interpretation: H01 10% vs historical, no improvement over v1, well below proposed 80%. Even the controlled prose wrapper disables the exact complete-line gate; novel facts, unknowns and hypotheses remain manual. H01 is small and assistant-authored with fixed extraction cards, so it tests transfer of the admission/workflow mechanism, not representative natural-language performance. The result is a material generalization warning, not a safety certification or a population estimate.

### Proposed owner decision

Do not tune more Polish literal patterns to H01. Distinguish automatic capture of non-authoritative evidence/candidate observations from operational admission, truth verification and business decisions. Explore a general source-grounded candidate inbox with explicit unresolved/unsupported/conflicting status, versioned provenance, typed or semantic model-assisted candidate linking and deterministic authorization checks. Model confidence must never authorize business decisions or hide exceptions; unresolved work and manual resolution remain counted. Existing v2 MOCK opt-in/default v1 and LIVE prohibition remain. This is a proposed design change, not approved implementation. Alternative: accept bounded automation and proceed only to a controlled usability study after explicit owner readiness review. Keep #133/#121 and #82.4.3 open until owner disposition. A genuine independently authored workload, actual participant time, and real extraction are still missing evidence. No new LIVE or participant authorization.

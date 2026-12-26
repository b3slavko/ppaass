# ADR-0006 • Separate coaching from knowledge extraction in the conversation trial

**Status** Accepted by the project owner for the synthetic prototype, option C after DR-LIVE-07 (#82 / PR #89).

## Context

A two-day process rule displaced the business need in the active register. The combined response obscured whether the model or the application matched the same topic. The previous version remained in the event stream.

## Decision

Use [the central gateway](ADR-0005-central-ai-gateway.md) twice at most per LIVE turn. A validated coach answer precedes one independently versioned extraction task. Extraction sees the current message and active analysis and process entries only. Validate each proposed fact separately. Keep the answer if extraction fails. Record separate diagnostics and usage, model suggestions, backend matching and analyst decisions. Require a deliberate destination selection and confirmation to replace an active entry. Restoration appends a version.

## Alternatives and consequences

Option A focused on UI safeguards. Option B also refined the combined prompt. Both kept a single dispatch but left extraction coupled to the coach's history and instructions. Option C adds latency and potentially another billable request. It enables independent model selection and replay testing with synthetic fixtures. A model may still conflate facts. Neither provider can write an entry. Revisit after measuring extraction quality, latency, costs and correction rates in dry runs. No change to production authorization.

## Amendment — 2026-12-26, DR-LIVE-12 / #82 (owner accepted variant B)

The coach's `extract_knowledge` boolean is advisory telemetry only, never the routing decision. After a structurally valid LIVE coach response, every ordinary analyst message is independently evaluated by the extractor, including advice requests, mixed requests and contradictory statements. A valid empty candidate list is success. Explicit finding requests keep their narrower filter; deterministic register summaries bypass both provider tasks. A failed/unknown coach dispatch is not followed by extraction, and a failed or partial extraction retains the coach answer and separate diagnostics. No changes to explicit analyst decisions or the hard automated request ceiling. At most two sequential provider attempts per ordinary LIVE turn. Higher average latency/cost for advice-only messages is accepted in exchange for coverage. The legacy wire boolean remains for diagnostics; the extractor trace records its value and actual routing. No parallel dispatch or automatic retry.

## Amendment — DR-LIVE-13 / #82 (owner accepted variant C)

ANALYSIS includes the business need that motivates the analysis, its objectives and organization. PROCESS includes the operating process, its current or proposed rules, problems and participant needs distinct from the analysis mandate. The area is contextual, not a universal mapping from category to area. The model remains advisory and a human can choose the destination. No production auto-reclassification. In the fixed synthetic LIVE fixture only, evaluate opening semantic coverage separately from taxonomy. A narrowly approved PROCESS/NEED to ANALYSIS/NEED correction may use the existing explicit new-destination approval API after all opening cards pass evidence/content/state checks. Preserve the original card, selected destination, text/status and approval audit; record the mismatch and correction, never award unconditional PASS. Unknown paraphrases or other unexpected content/classification stop for human review; no additional provider calls or relaxed technical/evidence/quality gates.

# Quality Engine and AI Gateway — prototype implementation

## Scope and status
This implementation is a constrained Phase 0.5 technical prototype, not a production-ready quality or AI service. It implements a small immutable deterministic rule set (PPAASS-MVP-BASELINE 1.0.0), candidate finding normalization, and a provider-neutral gateway with an OpenAI-compatible HTTP adapter.

## Runtime modes
- `PPAASS_AI_MODE=mock` (default): no external calls; deterministic rules remain available.
- `PPAASS_AI_MODE=live`: invokes the configured OpenAI-compatible endpoint using `PPAASS_OPENAI_API_KEY`, `PPAASS_AI_MODEL` and optional task parameters.
- Live provider requests may contain synthetic/test data only. Real/confidential project data remains prohibited until data classification, security, provider and project-owner approvals are recorded.
- Automated tests replace the adapter with fakes or patch HTTP transport. They never make external calls. Credentials must be injected through local environment/secrets and never committed.

## Quality semantics
Rule outcomes are PASS, FAIL, NOT_APPLICABLE and INSUFFICIENT_EVIDENCE. Missing or unknown input yields INSUFFICIENT_EVIDENCE, never PASS. LLM findings remain UNVERIFIED_CANDIDATE and cannot alter deterministic rule outcomes or workflow state. Evidence references must match exact source ID and version supplied with the assessment.

## Deliberate prototype limitations
The rule set is intentionally small and code-defined; no rule authoring UI or persistence is included. Evidence reference validation checks membership in the caller's pinned input set, not live Document Service authorization or source resolution. Assessment results are returned synchronously and are not persisted. Capability profiles are configured rather than discovered. The provider adapter uses the OpenAI-compatible Chat Completions protocol; provider-specific capability/structured-output behavior must be explicitly tested before configuration. No production security, compliance, observability or readiness claim is made.

## DR-LIVE-14 remediation

LIVE Quality Review uses a closed, versioned Structured Outputs contract (`quality-findings-v2`), exact enum values, required nullable optional fields and capability validation before dispatch. The server independently checks types, lengths, confidence and exact pinned reference membership; no unsupported reference is repaired or dropped. Empty references remain valid for candidates with no available evidence, never an assertion of confirmed facts. Failed response validation retains safe fixed diagnostic codes and invocation metadata, not raw model output. In versioned workflows a failed new review preserves previous assessment history but blocks completion and dispositions until a fresh valid review. Formal rules and explicit human blocker decisions remain unchanged. No fallback or automatic retry.

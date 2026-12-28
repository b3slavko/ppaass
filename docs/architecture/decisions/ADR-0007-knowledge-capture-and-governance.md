# ADR-0007: Separate knowledge capture, reasoning and governance

- **Status:** Proposed
- **Date:** 2026-12-28
- **Decision owner:** Project owner
- **Direction:** Owner approved exploration of option B (K-E) after H01; detailed decision awaits acceptance.
- **Related:** [ADR-0003](ADR-0003-structured-project-memory.md), [ADR-0002](ADR-0002-deterministic-quality-engine.md), [ADR-0005](ADR-0005-central-ai-gateway.md), [ADR-0006](ADR-0006-trial-extraction.md), #138 / #121 / #133 / #82.

## Context

K-D v2 improved manual-save counts by 84.21% on the original fixtures and 56.25% on the expanded comparable fixtures. [H01](../../evaluation/knowledge-h01-validation.md) obtained only 10% against the historical implementation, no improvement over v1, and zero reduction when the same statements were prefixed as meeting notes. These are small fixed-card synthetic tests, not measurements of analyst productivity or actual extraction. The bottleneck is architectural: a candidate is normally useful only after admission to the active register, so the policy attempts to establish identity and low-risk semantics before allowing durable working use. More literal patterns will not generalize to free-form analysis.

The system already stores proposals in turns and has a structured register with exact identities and versioned updates. Retaining those candidates is not enough: their review card is still the primary work unit, and model context and register projection treat them differently. The distinction between recording what was said, interpreting its meaning, selecting current working knowledge and authorizing a decision must become explicit.

## Proposed decision

Preserve ADR-0003's authoritative structured register, provenance, scope, human authority and policy-controlled admission. Extend its lifecycle with a durable, explicitly non-authoritative observation projection within the same Project Memory boundary. Separate three responsibilities (not new deployment containers):

1. **Capture** records source occurrences and model-proposed observations, with exact source locators where independently resolvable. A successfully persisted observation asserts only that an input or interpretation was recorded. It does not assert that the interpretation is supported, true or approved. A non-literal interpretation remains visibly unverified; an unresolved reference cannot appear as source support.
2. **Reasoning** proposes associations, clusters, contradiction/gap findings and candidate consolidations. Semantic similarity and LLM assessment are advisory; use existing AI Gateway tasks and supplied evidence, with no additional dispatch in this prototype increment. Store non-destructive, revision-pinned suggestions; grouping cannot erase alternatives or determine authority.
3. **Governance** determines allowed uses and required human decisions. Existing deterministic operational-admission rules may still admit a sourced low-risk item. All other observations can be inspected and used as labeled investigative context only, subject to strict reference and freshness checks. They cannot satisfy artifact confirmation, evidence verification or completion requirements. Preserve mandatory gates and require explicit human authorization for material decisions, resolution of conflicting authoritative values, and any authority increase not permitted by existing policy.

Structured observations and the authoritative register are separate logical collections in the same versioned workflow snapshot and transaction, not two competing authoritative databases. Source bytes and immutable turns remain the evidence record; a normalized observation is an indexable interpretation, not a second version of source truth. The existing proposal is retained as the exact action handle; avoid duplicate obligations for one candidate. Do not equate automatic capture with eliminating a mandatory review. Do not treat observations as a new verified status. No migration that upgrades old approvals or automatically reopens historical rejected proposals.

The current B profile is retained; v1 remains default, v2 MOCK opt-in remains unchanged. Propose a separate version v3 for experimentation only after implementation review, default off and MOCK-only; no C implementation, LIVE dispatch, additional provider calls, new service, external vector store or participant authorization. Detailed contract: [Knowledge Capture and governance](../contracts/knowledge-capture-contract.md).

## Alternatives

| Alternative | Benefit | Cost / risk |
|---|---|---|
| A. Extend v2 pattern list | Minimal code change | H01 shows brittleness and no general semantic transfer |
| B. Capture observations first; advisory reasoning and deterministic governance | General recording without asserting truth; separates storage from real review | More explicit projection, UX and context contracts; possible unresolved queue growth |
| C. LLM authorizes claims and resolves conflicts | Potentially less interaction | Unsupported authority, weak conflict safety, incompatible with approved MVP |
| D. Accept bounded v2 and start usability evaluation | Earlier human evidence | Does not address observed generalization limitation |

Recommend B, contingent on detailed contract approval. D remains a valid fallback if K-E fails to reduce actual required review, not merely storage clicks.

## Consequences and revisit

Preserve existing modular monolith, data and approval boundaries. The additional observation index increases snapshot size and requires capacity, replay, freshness, export and rollback checks. The user must see the difference between recorded material, working declarations, unresolved claims and decisions; avoid inflating apparent knowledge completeness. Model output may suggest but not authorize relations or status. Evaluate equal end-state outcomes, actual required review, missed conflicts, unsupported verified output and source traceability; manual saves alone are insufficient. Revisit before enabling v3 outside MOCK, before pilot readiness, when additional inference/storage is proposed, or before C. Human time and independent human-authored workload remain required evidence.

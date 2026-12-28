# ADR-0008: Evidence-First Knowledge Management (V4)

- **Status:** Proposed detailed architecture; direction explicitly selected by owner on 2026-12-28.
- **Decision owner:** Project owner
- **Tracking:** #144, parent #82; prior experiments #121/#133/#138.
- **Related:** [ADR-0003](ADR-0003-structured-project-memory.md), [ADR-0007](ADR-0007-knowledge-capture-and-governance.md), [ADR-0002](ADR-0002-deterministic-quality-engine.md), [ADR-0005](ADR-0005-central-ai-gateway.md), [ADR-0006](ADR-0006-trial-extraction.md).

## Context and approved direction

[K-E](../../evaluation/knowledge-ke-validation.md) captured 95/95 valid candidates and retained traceability for 84/84 sampled active register claims, but yielded no additional manual-save reduction over v2; E2 quarantined all 16 observations. This is evidence from fixed-card MOCK tests, not actual analyst productivity or semantic LLM performance. Owner closed #138 as an experiment with unmet targets, discontinued further observation-centric development and selected Evidence-First as the sole V4 direction. No parallel V4-A or further v3 optimization.

## Proposed detailed decision

Keep source occurrences and explicit authorized decisions as durable records; derive task-specific working knowledge and versioned draft artifacts from retrieved source material, rather than requiring every interpretation to first enter an approved register. Source attribution establishes what was recorded, not its factual truth or organizational approval. Existing authoritative decisions, confirmed artifacts and deterministic gates retain their meaning.

```mermaid
flowchart TD
    S["Immutable source versions and analyst turns"] --> R["Scoped task retrieval"]
    D["Authorized decisions and constraints"] --> R
    R --> P["Evidence pack: excerpts, alternatives, omissions"]
    P --> L["AI Gateway: task-specific synthesis"]
    L --> V["Schema, citation, authority and revision validation"]
    V --> W["Versioned draft artifact and exception list"]
    W --> H["Explicit human review of results and reserved decisions"]
    H --> G["Existing deterministic Quality Gates"]
    H --> D
    S --> I["Source revision invalidation"]
    I --> W
```

- Source catalogue resolves immutable document versions, locators, checksums and conversation occurrences within project/analysis authorization. Keep unknown attribution explicit. Retrieve bounded task-specific evidence with selected/omitted coverage, competing values and required decisions. Treat source bytes as untrusted data.
- LLM may infer, synthesize, propose process structure, alternatives and questions; output is draft only. Every material factual assertion must carry exact source references or explicit missing/uncertain status. A verified locator is not semantic entailment; contradictory and unsupported synthesis cannot be silently promoted. Do not equate retrieval ranking with evidence quality.
- Persist draft revisions, task/input manifest, model/prompt/schema versions, validated citations, exceptions, dependency/freshness and audit. Do not silently overwrite confirmed artifacts, remove blockers or resolve reserved decisions. Approval applies to a named artifact/revision and defined scope; not blanket confirmation of source statements. Preserve existing required human decisions, artifact contracts and gates. Any change to mandatory confirmation granularity requires explicit review.
- Use existing modular monolith, Project Memory, document pipeline, AI Gateway, Quality Engine and workspace. Reuse v3 provenance/reader/audit code where appropriate, not its capture-as-prerequisite workflow. Initial retrieval recommendation is lexical/metadata with optional approved hybrid retrieval later; do not require new infrastructure or embedding calls. Select synthesis task granularity and dispatch contract during K-F.1; no implicit dispatch, retries or background jobs.
- V4 initially test-gated MOCK; v1 default, v2 MOCK unchanged, v3 test-only and frozen. Compatibility reader/export before writes; old authoritative records and observations remain unchanged. Separate configuration/activation, LIVE budgets and pilot readiness decisions. C remains out of scope.

## Alternatives

A. Further extend v3 observation-centric admission: rejected for this increment by owner. B. Evidence-First task-oriented synthesis: selected direction. C. Full autonomous business decisions: not authorized. D. Parallel A/B implementation: rejected by owner for this increment.

## Consequences and review

Potential benefit is less per-item review and more useful drafts, not proven savings. Risks include hallucinated synthesis, retrieval omissions, missed conflicts, stale artifacts, larger context/cost and overbroad artifact approvals. Mitigate with exact provenance, explicit uncertainty, versioned evidence packs, independent validation, visible exceptions and unchanged formal gates. Test equivalent task outcomes and mandatory decisions; distinguish storage, review, actual resolution, rework and human time. K-F.1 must review detailed source identity, retrieval, authority matrix, AI task/prompt/schema, compatibility and test oracle before implementation. This ADR does not authorize implementation of unreviewed details, activation or real data/provider dispatch.

ADR-0003/0007 remain accepted historical and compatible boundaries; the observation-centric workflow is frozen for V1–V3. Upon detailed V4 approval, explicitly record which lifecycle clauses are superseded for V4 only, without rewriting legacy semantics.


## Detailed proposal for acceptance (K-F.1)

See [V4 contract](../contracts/evidence-first-v4-contract.md) and [validation protocol](../../evaluation/evidence-first-v4-validation.md). Recommend lexical/metadata retrieval, explicitly attached immutable source versions and analyst turns, zero-call source-only ordinary intake, one explicitly requested independently versioned synthesis task using the existing gateway and fake adapter, AS-IS first. Import selected draft items atomically as DRAFT only; preserve existing formal artifact and business decision commands. For V4 only, replace the pre-use observation-admission workflow of ADR-0003/0007 and the automatic extraction routing of ADR-0006 with source intake and explicit task synthesis; do not alter V1–V3 behavior, existing approved entries, human authority or gates. This lifecycle/routing change, provisional budgets, and detailed contract await owner acceptance. No extra LIVE authorization.

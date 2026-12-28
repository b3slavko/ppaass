# Architecture Decision Records

Store consequential architecture decisions in this directory.

Use sequential identifiers and preserve accepted decisions. If a decision is superseded, create a new ADR and link it to the previous one rather than silently rewriting history.

## Decision index

| ADR | Decision | Status |
|---|---|---|
| [ADR-0001](ADR-0001-modular-monolith.md) | Modular monolith as the initial deployment shape | Accepted |
| [ADR-0002](ADR-0002-deterministic-quality-engine.md) | LLM-assisted Process Quality Expert with deterministic gates | Accepted |
| [ADR-0003](ADR-0003-structured-project-memory.md) | Structured, traceable project memory | Accepted |
| [ADR-0004](ADR-0004-postgresql-and-vector-retrieval.md) | PostgreSQL source of truth, pluggable document storage and optional vector search | Accepted |
| [ADR-0005](ADR-0005-central-ai-gateway.md) | Central AI Gateway with OpenAI-compatible provider integration | Accepted |
| [ADR-0006](ADR-0006-trial-extraction.md) | Separate trial coaching and knowledge extraction | Accepted |
| [ADR-0007](ADR-0007-knowledge-capture-and-governance.md) | Separate knowledge capture, reasoning and governance | Accepted |
| [ADR-0008](ADR-0008-evidence-first-knowledge-management.md) | Evidence-First Knowledge Management (V4) | Accepted |

ADR-0001 through ADR-0008 have been explicitly accepted by the project owner.

## Status lifecycle

Use these status values consistently:

- **Proposed** — documented and awaiting review/decision.
- **Accepted** — explicitly approved by the decision owners.
- **Rejected** — reviewed and not selected.
- **Superseded** — replaced by a later ADR; retain the historical record and link to its successor.

Do not change a decision to Accepted merely because it appears in the target architecture. Record approval explicitly in the ADR.

## Creating or changing decisions

- Use the next sequential ADR identifier.
- Include context, decision, alternatives, consequences and revisit conditions.
- Link related diagrams and ADRs where useful.
- When a decision changes, create a successor ADR rather than silently rewriting an accepted historical decision.
- Update this index whenever an ADR is added or its status changes.

See the [Architecture overview](../README.md) for the current target direction.

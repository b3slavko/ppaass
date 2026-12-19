# Architecture Decision Records

Store consequential architecture decisions in this directory.

Use sequential identifiers and preserve accepted decisions. If a decision is superseded, create a new ADR and link it to the previous one rather than silently rewriting history.

## Decision index

| ADR | Decision | Status |
|---|---|---|
| [ADR-0001](ADR-0001-modular-monolith.md) | Modular monolith as the initial deployment shape | Accepted |
| [ADR-0002](ADR-0002-deterministic-quality-engine.md) | LLM-assisted Process Quality Expert with deterministic gates | Proposed (revised) |
| [ADR-0003](ADR-0003-structured-project-memory.md) | Structured, traceable project memory | Proposed |
| [ADR-0004](ADR-0004-postgresql-and-vector-retrieval.md) | PostgreSQL as the source of truth; vector search as an auxiliary capability | Proposed |
| [ADR-0005](ADR-0005-central-ai-gateway.md) | Central AI Gateway and provider adapter | Proposed |

ADR-0001 has been explicitly accepted by the project owner. ADR-0002 has been revised following project-owner feedback and remains Proposed pending explicit acceptance. ADR-0003 through ADR-0005 remain Proposed and require separate review and approval.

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

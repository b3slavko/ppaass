# Architecture Decision Records

Store consequential architecture decisions in this directory.

Use sequential identifiers and preserve accepted decisions. If a decision is superseded, create a new ADR and link it to the previous one rather than silently rewriting history.

Suggested first decisions to record:

- ADR-0001 — Modular monolith as the initial deployment shape.
- ADR-0002 — Deterministic Quality Engine separated from LLM reasoning.
- ADR-0003 — Structured project memory with provenance and lifecycle status.
- ADR-0004 — PostgreSQL as the transactional source of truth; pgvector as a retrieval aid.
- ADR-0005 — Central AI Gateway/provider adapter.

Suggested status values: Proposed, Accepted, Rejected, Superseded.

See [Architecture overview](../README.md) for the current target direction.

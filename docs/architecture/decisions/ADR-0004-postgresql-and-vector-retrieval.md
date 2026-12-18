# ADR-0004: PostgreSQL as the source of truth; vector search as an auxiliary capability

- **Status:** Proposed
- **Date:** 2026-12-18
- **Decision owners:** Project architecture stakeholders
- **Related:** Project Memory, persistence

## Context

The platform stores relational entities such as users, projects, process versions, activities, workflow sessions, decisions, quality assessments and knowledge items. It may also need semantic retrieval over documents and project knowledge.

Using separate transactional and vector databases at the outset would increase operational complexity. At the same time, vector similarity must not become an authority for business facts or workflow state.

## Decision

Use **PostgreSQL** as the primary transactional database and source of truth. Adopt pgvector only when semantic retrieval is needed and operationally justified.

Relational records and constraints govern authoritative application state. Embeddings are derived, rebuildable indexes that point back to source records.

Store original documents and large binary artifacts in S3-compatible object storage; store their metadata, permissions, versions and references in PostgreSQL.

## Alternatives considered

1. **PostgreSQL without vector extension** — viable initial minimum; can be used until semantic retrieval is required.
2. **PostgreSQL + pgvector** — preferred target when retrieval use cases are implemented.
3. **Separate vector database** — deferred until scale or retrieval requirements demonstrate a clear need.
4. **Document database as primary store** — not selected because the domain has strong relationships, transactional workflows and audit requirements.

## Consequences

### Positive

- One transactional source of truth.
- Relational integrity for project and workflow data.
- Lower initial operational burden.
- Vector retrieval can be introduced incrementally.

### Negative / risks

- PostgreSQL requires appropriate indexing, migration and backup practices.
- Vector workloads may compete with transactional workloads at larger scale.
- Embeddings must be regenerated when source content or embedding models change.

## Guardrails

- Never use vector similarity as proof that a fact is true, current or approved.
- Persist source IDs and version references alongside embeddings.
- Treat embeddings as derived data that can be rebuilt.
- Enforce project-level authorization before returning retrieved content.
- Establish backup, restore and migration procedures before production use.

## Revisit when

Measured retrieval volume, latency or scale justifies a dedicated vector service or a different persistence topology.

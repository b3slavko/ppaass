# ADR-0004: PostgreSQL as the source of truth; pluggable document storage and optional vector search

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision owner:** Project owner
- **Approval:** Explicitly approved by the project owner on 2026-12-19, including the three proposed clarifications and the document-storage variants.
- **Related:** Project Memory, persistence, ADR-0003

## Context

The platform stores relational entities such as users, projects, process versions, activities, workflow sessions, decisions, quality assessments and knowledge items. It also needs to manage original process documents and may need semantic retrieval over documents and project knowledge.

Using separate transactional and vector databases at the outset would increase operational complexity. At the same time, vector similarity must not become an authority for business facts or workflow state.

Document storage must support different deployment environments. The MVP should be operable with a local filesystem synchronized with SharePoint, while the target architecture should also allow S3-compatible object storage without coupling domain logic to a particular storage provider.

## Decision

### Transactional database

Use **PostgreSQL** as the primary transactional database and source of truth.

Relational records and constraints govern authoritative application state. PostgreSQL without a vector extension is sufficient for the MVP. Adopt **pgvector** only when a concrete semantic-retrieval use case is implemented and operationally justified. The domain model and persistence boundaries must not depend on pgvector.

### Semantic retrieval

Treat embeddings as derived, rebuildable indexes, never as authoritative knowledge. Each embedding must retain a reference to its source record and exact source version, together with the embedding model identity/version and relevant indexing metadata.

When source content changes or the embedding model changes, affected embeddings must be eligible for re-indexing. Retrieval results must be resolved against authoritative records and their current authorization and lifecycle status.

### Document and binary storage

Provide a **provider-independent document storage abstraction** so that the application can support at least these implementations:

1. **Local filesystem synchronized with SharePoint** — the selected MVP implementation. The application stores and accesses files through a configured local filesystem location; synchronization with SharePoint is handled by the deployment/integration environment.
2. **S3-compatible object storage** — a supported target implementation for deployments where object storage is available and appropriate.

Store document metadata, permissions, versions, checksums and storage references in PostgreSQL. Domain and application logic must use the storage abstraction rather than provider-specific paths, APIs or object identifiers. The implementation must preserve stable document identity and version references across storage providers.

The architecture does not require both storage implementations to be deployed simultaneously. The MVP uses the local-filesystem/SharePoint-synchronization variant; S3-compatible storage remains an available implementation option for later deployment needs.

## Alternatives considered

1. **PostgreSQL without vector extension** — selected as the MVP baseline; sufficient until semantic retrieval is required.
2. **PostgreSQL + pgvector** — selected as the incremental target when retrieval use cases justify it.
3. **Separate vector database** — deferred until measured scale, latency or retrieval requirements demonstrate a clear need.
4. **Single fixed document-storage provider** — rejected because it would couple deployments and application logic to one infrastructure choice.
5. **Local filesystem synchronized with SharePoint** — selected for the MVP document-storage implementation.
6. **S3-compatible object storage** — accepted as an alternative implementation behind the same storage abstraction.
7. **Document database as primary store** — not selected because the domain has strong relationships, transactional workflows and audit requirements.

## Consequences

### Positive

- One transactional source of truth.
- Relational integrity for project and workflow data.
- Lower initial operational burden.
- Vector retrieval can be introduced incrementally.
- Embeddings can be rebuilt and traced to exact source versions.
- Document storage can adapt to deployment constraints without changing domain logic.
- The MVP can use existing local filesystem and SharePoint synchronization capabilities, while retaining an S3-compatible option.

### Negative / risks

- PostgreSQL requires appropriate indexing, migration and backup practices.
- Vector workloads may compete with transactional workloads at larger scale.
- Embeddings must be regenerated when source content or embedding models change.
- Filesystem synchronization introduces operational concerns such as sync failures, conflict handling and consistency between SharePoint and the local copy.
- Storage adapters must preserve identity, versioning, authorization and integrity semantics consistently across providers.

## Guardrails

- Never use vector similarity as proof that a fact is true, current or approved.
- Persist source IDs and exact source-version references alongside embeddings.
- Record embedding model identity/version and indexing metadata; treat embeddings as derived data that can be rebuilt.
- Re-check project authorization before returning retrieved content or allowing access to its source document.
- Enforce authorization at the application boundary regardless of storage provider; do not rely solely on filesystem or object-store permissions.
- Keep provider-specific storage details behind the document-storage abstraction.
- Preserve stable document identity, version references and checksums across storage operations.
- Define and monitor SharePoint synchronization failure, conflict and recovery handling for the MVP.
- Establish backup, restore and migration procedures before production use.

## Revisit when

Revisit the database or retrieval topology when measured retrieval volume, latency or scale justifies a dedicated vector service or a different persistence topology. Revisit the document-storage implementation when deployment, scale, availability, governance or integration requirements make S3-compatible object storage preferable to the MVP filesystem/SharePoint arrangement.

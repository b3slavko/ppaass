# ADR-0006: Provider-neutral file storage abstraction

- **Status:** Proposed
- **Date:** 2026-12-19
- **Decision owners:** Project architecture stakeholders
- **Related:** [ADR-0001 — Modular monolith](ADR-0001-modular-monolith.md), [ADR-0004 — PostgreSQL and vector retrieval](ADR-0004-postgresql-and-vector-retrieval.md), [Architecture overview](../README.md)

## Context

Process Analysis Coach needs to store and retrieve user-provided source documents, generated artifacts, exports and other binary content. The application may be deployed in different environments and may have to work with storage options available under different licensing, infrastructure and network constraints.

The application must not depend directly on a particular storage vendor, API, local path convention or synchronization product. In particular, Microsoft Graph API access cannot be assumed. A usable deployment option is a local directory synchronized to OneDrive or to a SharePoint document library by the Microsoft OneDrive sync client.

That option is not equivalent to a native SharePoint integration or an S3-compatible endpoint. The application sees a local filesystem; synchronization to the remote service is performed asynchronously and independently by the sync client. A successful local write does not prove that the file has been uploaded or is available to other users.

The project also needs to retain the option to use object storage such as MinIO or Amazon S3, or other storage systems, without changing domain and application logic.

## Decision

Introduce a **provider-neutral file storage abstraction** (an application port such as `IStorageProvider`). Domain and application services use this contract and must not call provider-specific SDKs, APIs or filesystem paths directly.

The abstraction must:

- expose stable, provider-neutral operations for writing, reading, deleting and listing or resolving stored objects;
- use opaque storage keys/identifiers rather than leaking provider-specific paths, bucket names, URLs or drive identifiers into domain entities;
- support project-scoped namespaces and validated metadata/content types;
- define consistent error categories for missing objects, access denial, unavailable storage, conflicts and invalid requests;
- support streaming or bounded-memory transfer for larger files;
- make provider-specific capabilities explicit rather than pretending that every backend supports identical semantics (for example, version history, conditional writes, server-side checksums or remote synchronization status);
- be selected and configured outside domain logic, with configuration validated at application startup.

### Initial provider options

The architecture permits multiple implementations. Candidate providers include:

1. **Local filesystem provider** — stores objects below a configured root directory. The root may be an ordinary local directory or a directory synchronized by a desktop sync client.
2. **OneDrive-synchronized SharePoint provider mode** — uses the local filesystem provider pointed at a SharePoint document library synchronized by the OneDrive client. It does not call Microsoft Graph or SharePoint APIs and does not provide direct visibility into cloud synchronization state.
3. **S3-compatible provider** — stores objects in an S3-compatible object store such as MinIO or Amazon S3.
4. **Future providers** — other enterprise document repositories or object stores can be added by implementing the same contract.

The initial deployment may select one provider through configuration. The design must not prevent multiple provider implementations from being registered later. Routing content or projects to different providers may be introduced through an explicit application-level policy when a real requirement exists. Transparent multi-write replication, automatic cross-provider failover and implicit migration between providers are not part of the initial contract.

## Alternatives considered

1. **Bind the application directly to SharePoint/OneDrive APIs** — rejected as the default because API availability, licensing, tenant configuration and permissions cannot be assumed in every target environment. It would also couple the application to one vendor.
2. **Require S3-compatible storage for every deployment** — rejected as a mandatory constraint. S3-compatible storage remains a supported option, but requiring a separately operated service would unnecessarily exclude environments where a synchronized local directory is the practical choice.
3. **Use local filesystem paths throughout the application** — rejected because it leaks deployment details into business logic and makes later provider diversification expensive.
4. **Implement multi-provider replication and failover immediately** — deferred. It introduces consistency, conflict resolution, lifecycle, cost and operational complexity before the product has a demonstrated need.

## Consequences

### Positive

- Storage technology can vary by deployment without changing domain or application services.
- The project can start with a local directory, including a OneDrive-synchronized SharePoint library, and adopt object storage later.
- Provider-specific dependencies remain isolated in infrastructure adapters.
- Contract tests can verify common behavior across implementations.
- The design preserves a path to provider routing for different projects or content classes.

### Negative / risks

- The abstraction must be designed around the true common behavior of providers; overly broad contracts can become leaky or force weak semantics.
- Local filesystem synchronization is eventually consistent from the perspective of remote users and other clients.
- Sync clients may create conflict copies, pause, fail, or leave files unavailable offline.
- A synchronized folder shared by multiple application instances is not automatically a safe distributed storage system. Concurrent writes, file locks and conflict handling require explicit controls.
- Capabilities such as version history, conditional writes, retention policies and cloud-side permissions may differ between providers.

## Guardrails

- Keep provider SDKs, API clients and physical paths inside infrastructure adapters.
- Keep authoritative business metadata, workflow state, permissions and relational records in the application database; file storage holds binary content and associated storage metadata.
- Scope keys by project and generate or validate them server-side. Prevent path traversal and unauthorized cross-project access.
- Use safe write patterns where supported (for example, write to a temporary file and atomically rename on the same filesystem); document that atomic rename is not a universal cross-provider guarantee.
- Define behavior for duplicate names, concurrent updates, deletion and interrupted writes. Do not silently overwrite an existing object when the application requires conflict detection.
- Treat a successful local filesystem operation as local persistence only. Do not report cloud synchronization as complete unless a provider can positively verify it.
- For synchronized-folder deployments, document sync-client prerequisites, offline behavior, conflict-copy handling and operational ownership. Avoid concurrent multi-instance writes to the same synchronized library unless a tested coordination mechanism is provided.
- Run a shared provider contract test suite for each implementation, with additional tests for provider-specific capabilities.
- Do not introduce multi-provider routing, replication or failover until an explicit requirement and consistency policy are approved.

## Revisit when

Revisit this decision when the project needs multi-region or multi-instance storage, provider-specific retention/compliance controls, cross-provider replication or migration, verified cloud synchronization status, or when operational evidence shows that synchronized local folders are insufficient.

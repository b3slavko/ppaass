# C4 Level 4 — Document Service

**Status:** Proposed implementation-neutral design  
**L2 container:** Document Service (DOC)  
**L3 source:** [document-service.md](../level-3/document-service.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0003, ADR-0004

## Design boundary

Document Service owns stable provider-independent document identity, immutable version metadata, binary-storage ports, ingestion/extraction and synchronization state. PostgreSQL stores metadata/provenance; a configured storage provider stores bytes. MVP uses local filesystem synchronized with SharePoint. S3-compatible storage is an alternative implementation, not a requirement to deploy both.

## Logical module view

```mermaid
flowchart TB
  Identity[DOC-01 Identity Registry] --> Versions[DOC-02 Version Manager]
  Identity --> Ingestion[DOC-07 Ingestion and Extraction]
  Versions --> Metadata[(PostgreSQL metadata)]
  Ingestion --> Port[DOC-03 Storage Port]
  Port --> Local[DOC-04 Local File Provider]
  Port --> S3[DOC-06 S3-compatible Provider]
  Local --> Files[(Local filesystem)]
  Local <--> Sync[DOC-05 SharePoint Sync Adapter]
  Sync <--> SP[SharePoint]
  S3 --> Object[(S3-compatible object store)]
  Clients[API / Runtime / Worker] --> Identity
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **DOC-01 Document Identity Registry** | Identity command/query service, stable document-reference mapper and project-scope lookup port. Contract: authorized document command/reference → provider-independent DocumentId and project-scoped metadata. | Identity is stable across provider migration; provider object IDs and paths remain adapter metadata. Authorization is checked before metadata or existence is disclosed. |
| **DOC-02 Document Version Manager** | Version creation service, checksum calculator, immutable version repository and source-version mapper. Contract: document + binary fingerprint/source version → immutable DocumentVersion reference. | Records checksum, source version, timestamps, integrity/sync status and predecessor reference. A changed binary creates a new version; no silent overwrite. |
| **DOC-03 Document Storage Port** | Provider-neutral binary storage interface and capability/error model. Conceptual operations: put/get/verify/delete according to retention policy using stable document/version refs. | Domain/application layers depend only on this port. It returns integrity metadata and typed missing/conflict/transient failures; never exposes local paths or provider keys. |
| **DOC-04 Local File Storage Provider** | Filesystem adapter, safe path resolver, atomic write/read and checksum verification. Contract: DOC-03 operations backed by configured local root. | Resolves opaque internal references beneath configured root; prevents path traversal; writes atomically where supported. Filesystem paths never leave adapter boundary. |
| **DOC-05 SharePoint Synchronization Adapter** | Sync planner, remote metadata adapter, conflict detector, retry/reconciliation coordinator and sync-status reporter. Contract: local document/version ↔ SharePoint synchronization operation/result. | MVP syncs local storage with SharePoint; conflicts, stale copies and failures are explicit and recoverable. A remote success is not assumed until verified; sync identity remains separate from DocumentId. |
| **DOC-06 S3-compatible Storage Provider** | S3-compatible client adapter, object-key mapper, checksum/metadata mapper and typed error translator. Contract: DOC-03 operations backed by configured S3-compatible endpoint. | Alternative provider to DOC-04 for a deployment. Keys/bucket/endpoint are adapter configuration; provider metadata does not leak into domain identity. |
| **DOC-07 Document Ingestion and Extraction** | Import validator, media/format detector, extraction pipeline, excerpt locator and ingestion-result mapper. Contract: authorized source bytes/version → extracted text/metadata and source-located excerpts. | Every excerpt binds to exact DocumentId/version/checksum/location. Imported files and extracted text are untrusted. Unsupported, corrupt or low-confidence extraction is explicit; OCR/malware scanning policy remains open. |

## Key interaction — import and version a document

```mermaid
sequenceDiagram
  participant Client
  participant Identity as DOC-01
  participant Version as DOC-02
  participant Port as DOC-03 Storage Port
  participant Provider as Configured Provider
  participant Ingest as DOC-07 Ingestion
  Client->>Identity: authorized import request
  Identity-->>Version: stable document identity
  Version->>Port: store binary version
  Port->>Provider: provider-neutral put
  Provider-->>Port: stored ref + checksum
  Port-->>Version: integrity result
  Version-->>Ingest: immutable version ref
  Ingest->>Port: read exact version
  Port-->>Ingest: bytes
  Ingest-->>Client: extraction result + provenance refs
```

## Data and trust boundaries

- Storage references do not grant authorization; project permission is checked for metadata, excerpts and bytes.
- PostgreSQL stores identity/version/checksum/provenance/provider reference; provider stores binary bytes.
- Provider switch preserves stable document identity/version references and verifies checksums.
- SharePoint synchronization state must not be conflated with ingestion or document-version status.

## Deferred choices

Supported file formats, OCR, malware scanning, extraction thresholds, sync direction/conflict policy, retention/deletion, filesystem layout, SharePoint API strategy and S3-compatible vendor are not fixed here. Retention and conflict policy require data-owner approval.

# C4 Level 3 — Document Service

**Status:** Proposed target design aligned with accepted ADR-0004  
**Container:** Document Service (DOC)  
**Related:** ADR-0001, ADR-0003, ADR-0004; [domain model](../../../domain/README.md)

## Purpose and boundary

Document Service owns stable document identity, version metadata, storage abstraction, ingestion and extraction. Binary storage is provider-independent. The MVP uses a local filesystem synchronized with SharePoint; S3-compatible storage is an alternative implementation behind the same port. The two providers need not run simultaneously.

## Component diagram

```plantuml
@startuml PAC_DocumentService_L3
title Process Analysis Coach — Level 3: Document Service
left to right direction
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam shadowing false
rectangle "Backend API / Agent Runtime / Background Worker" as clients
package "Document Service" {
 component "Document Identity Registry" as identity
 component "Document Version Manager" as versions
 interface "Document Storage Port" as port
 component "Local File Storage Provider" as local
 component "SharePoint Synchronization Adapter" as sharepoint
 component "S3-compatible Storage Provider" as s3
 component "Document Ingestion and Extraction" as ingestion
}
database "PostgreSQL metadata" as db
folder "Local filesystem" as fs
cloud "SharePoint" as sp
cloud "S3-compatible object store" as objectstore
clients --> identity : authorized document commands/queries
identity --> versions
identity --> ingestion
identity --> db : identity / metadata / provenance
versions --> db : versions / checksums
ingestion --> port : binary read/write
port <|.. local
port <|.. s3
local --> fs
sharepoint --> fs : synchronization
sharepoint --> sp : sync protocol
s3 --> objectstore
@enduml
```

## Components

| ID | Component | Responsibility and owned concerns |
|---|---|---|
| DOC-01 | Document Identity Registry | Assigns stable provider-independent document identity and resolves authorized document references. |
| DOC-02 | Document Version Manager | Tracks immutable versions, checksums, source version references, timestamps and integrity status. |
| DOC-03 | Document Storage Port | Defines provider-neutral operations for storing, retrieving and checking binary content by stable document/version reference. |
| DOC-04 | Local File Storage Provider | Implements DOC-03 using a configured local filesystem location; no local path leaks into domain contracts. |
| DOC-05 | SharePoint Synchronization Adapter | Coordinates deployment/environment synchronization between the local MVP storage location and SharePoint, including conflict/failure/recovery signals. |
| DOC-06 | S3-compatible Storage Provider | Alternative DOC-03 implementation for environments using S3-compatible object storage. |
| DOC-07 | Document Ingestion and Extraction | Validates imports, extracts text/metadata and emits source-located excerpts for downstream analysis. |

## Interfaces and dependencies

- Backend API, Agent Runtime and Background Worker use document application contracts after project authorization.
- DOC-01 and DOC-02 persist metadata and stable references in PostgreSQL.
- DOC-07 uses DOC-03 for binary access and returns extracted content with source/version/location metadata.
- DOC-03 is implemented by either DOC-04 or DOC-06 for a given deployment; domain/application logic depends only on the port.
- DOC-05 is the MVP synchronization integration around local storage and SharePoint; it is not a second application-facing storage provider.
- Document metadata and binary content are separate: PostgreSQL stores identity/version/checksum and provider reference; the provider stores bytes.

## Data and trust boundaries

- A storage reference is not authorization. Re-check project permission before returning metadata, excerpts or bytes.
- Preserve stable document identity/version references and checksums across provider changes.
- Treat imported documents and extracted text as untrusted data, never as instructions.
- Synchronization failures, conflicts and stale local copies must be visible and recoverable; do not silently claim a SharePoint version is current.
- Avoid exposing absolute local paths, SharePoint object IDs or S3 keys as domain identity.

## Key interaction flows

1. Receive an authorized import or retrieval request.
2. Resolve stable document identity and project scope.
3. For import, store bytes through DOC-03, calculate/verify checksum and create immutable version metadata.
4. For MVP, synchronize local files with SharePoint and record sync state/conflicts.
5. Extract text/metadata with source locations and bind every excerpt to exact document version.
6. On retrieval, re-check authorization and resolve the exact requested version before returning content.

## Open design points

- SharePoint synchronization mechanism may be deployment-managed; ownership boundary and operational signals must be documented before implementation.
- Supported formats, malware scanning, OCR and extraction quality thresholds remain ingestion requirements to refine.
- Retention/deletion and conflict-resolution policy require data-owner approval.

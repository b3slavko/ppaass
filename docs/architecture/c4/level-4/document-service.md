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


## Contract records — B6 Document Service

These Draft B6 records define the internal module contracts for all seven DOC components. They refine the approved L3/L4 design and B0 vocabulary; they do not introduce new deployment or network boundaries. The contracts implement ADR-0004: PostgreSQL is the transactional source of truth for identity, version metadata, provenance and synchronization state; binary bytes are stored through a provider-independent port. MVP configures the local filesystem provider and SharePoint synchronization. DOC-06 is an alternative S3-compatible implementation, not a simultaneous MVP deployment requirement.

Shared operation metadata, identifiers, version semantics, typed failures and authorization assumptions reuse the [B0 Shared Contract Vocabulary](../../contracts/shared-vocabulary.md). Cross-module interactions retain the B3 boundaries: callers use stable document/version references and exact-version evidence resolution; Document Service does not own workflow sequencing or Quality Gate decisions.

### DOC-01 — Document Identity Registry contract

- **Owner / kind / depth:** Document Service; I / D2.
- **Status:** Draft B6; [Issue #44](https://github.com/b3slavko/ppaass/issues/44).
- **Related components:** DOC-02 version manager; DOC-07 ingestion; API/Agent Runtime/Quality Engine consumers.
- **Related ADRs / domain:** ADR-0003, ADR-0004; Project, DocumentId, EvidenceReference ([domain contracts](../../../domain/README.md#23-value-objects)).

**Responsibility and authority.** Own stable, provider-independent DocumentId assignment and project-scoped identity lookup. The registry maps an authorized source/import identity to a stable logical document and maintains identity relationships across source/provider changes. It does not own binary storage, version contents, synchronization execution, extraction, or authorization policy itself.

**Provided interface.** registerDocument accepts a trusted project scope, source identity descriptor and idempotency context; returns a stable DocumentId and registration outcome. resolveDocument accepts a DocumentId plus trusted caller context and returns only authorized project-scoped metadata/reference information. findBySourceIdentity resolves a source identity within an explicitly authorized project scope. Registration is idempotent for the same project and canonical source identity; conflicting identity claims return a typed conflict rather than silently merging documents.

**Required interfaces.** Trusted server-established actor/project context and authorization decision from AUTH; PostgreSQL-backed identity repository; source-identity canonicalization supplied by the relevant adapter. It must not depend on provider-specific APIs or paths outside adapter-provided opaque source descriptors.

**Data contract.** DocumentId is stable across provider migration and binary version changes. Identity metadata includes project scope, source-system/type, opaque source identity reference, registration state and provenance. Provider object IDs, SharePoint drive/item IDs, filesystem paths, bucket/key and endpoint details are adapter metadata, never domain identity. A source may have multiple external aliases only where an explicit, auditable association exists.

**Preconditions and postconditions.** Validate non-empty project scope, canonical source identity and caller authorization before lookup or mutation. Enforce uniqueness for the chosen identity key within its declared scope. Postcondition: one stable DocumentId is returned for an idempotent registration; no existence or metadata disclosure occurs before authorization. Identity reassignment/merge semantics are not defined by this contract.

**Errors.** AccessDenied; ValidationFailed; Conflict for a source identity already associated with a different logical document or inconsistent project; NotFound; DependencyUnavailable/DependencyFailure for repository errors; InvariantViolation for impossible identity mappings. A repository timeout after a write may be UNKNOWN_OUTCOME and must be reconciled by idempotency key before replay.

**Security, reliability and observability.** Treat source descriptors as untrusted. Enforce project scope on every read and write, including existence checks. Avoid logging sensitive source names or external identifiers. Record DocumentId, project scope, operation/correlation IDs, outcome and safe error category. Do not expose provider paths/keys in public DTOs. Registration retries reuse the same idempotency key and canonical identity.

**Examples and verification.** Success: importing the same source identity twice in one project returns the same DocumentId. Failure: a caller without project access cannot distinguish an unknown DocumentId from an existing but unauthorized one. Verify provider migration does not change DocumentId and cross-project identity collisions cannot leak metadata.

### DOC-02 — Document Version Manager contract

- **Owner / kind / depth:** Document Service; I / D2.
- **Status:** Draft B6; [Issue #44](https://github.com/b3slavko/ppaass/issues/44).
- **Related components:** DOC-01 identity registry; DOC-03 storage port; DOC-05 synchronization adapter; DOC-07 ingestion; Quality Engine evidence consumers.
- **Related ADRs / domain:** ADR-0003, ADR-0004; DocumentVersion, SourceProvenance, EvidenceReference ([domain contracts](../../../domain/README.md#23-value-objects)).

**Responsibility and authority.** Create and resolve immutable logical document-version records, binding a stable DocumentId to a stored binary reference, content checksum, source-version metadata and provenance. PostgreSQL owns version metadata and lifecycle state; DOC-03 owns binary operations. This component does not overwrite prior versions or decide retention/deletion policy.

**Provided interface.** createDocumentVersion accepts DocumentId, expected current version where applicable, binary storage result, checksum, source version/modified metadata and provenance; returns a new immutable DocumentVersionRef. resolveDocumentVersion returns metadata for an exact version after authorization. getCurrentVersion returns the current logical version only when caller explicitly requests a moving/current reference; evidence consumers must pin the returned exact version. recordSyncObservation records provider synchronization metadata without mutating immutable content identity.

**Required interfaces.** DOC-01 identity resolution; DOC-03 storage result/integrity metadata; trusted authorization context; PostgreSQL version repository. DOC-05 may submit remote version observations through a typed adapter-facing operation.

**Data contract.** Each version records DocumentId, immutable version ID/sequence, content checksum and algorithm, byte length where available, provider-neutral binary reference, source-system version/ETag where available, source provenance, creation time, predecessor reference and integrity/sync observations. Distinguish logical DocumentVersionRef from provider storage locator, remote source version, and derived extraction artifacts. A changed checksum creates a new logical version; metadata-only sync observations do not rewrite content identity. Derived extraction/index artifacts carry their own version and exact source DocumentVersionRef.

**Preconditions and postconditions.** Require an authorized existing DocumentId, verified storage result and checksum, compatible metadata schema and expected version for concurrent update. Use optimistic concurrency (expectedVersion) for current-version changes; reject stale expectations with Conflict. Postcondition: a created version is immutable and points to a verifiable stored binary reference; the prior version remains addressable. No version may be marked content-valid solely because a remote sync status says successful.

**Errors.** AccessDenied; NotFound; ValidationFailed; Conflict for stale expected version or inconsistent checksum/source metadata; IntegrityFailure; UnsupportedVersion; DependencyUnavailable/DependencyFailure; UNKNOWN_OUTCOME for a write whose commit status is uncertain. Reconcile by idempotency key and version identity before retrying.

**Security, reliability and observability.** Authorize before exposing version metadata or existence. Store no secrets or provider credentials in provenance. Record exact version/checksum, source-version token where safe, operation/correlation IDs, concurrency outcome and integrity status. Version records are append-only; corrections create a new record or explicit audited state transition according to future lifecycle policy.

**Examples and verification.** Success: changed source bytes produce a new version while an earlier EvidenceReference still resolves to its original checksum. Failure: two writers use the same expected current version; one succeeds and the other receives Conflict, with no silent overwrite. Verify immutable historical lookup and checksum mismatch detection.

### DOC-03 — Document Storage Port contract

- **Owner / kind / depth:** Document Service; I / D2.
- **Status:** Draft B6; [Issue #44](https://github.com/b3slavko/ppaass/issues/44).
- **Related components:** DOC-04 local provider; DOC-06 S3-compatible provider; DOC-02 version manager; DOC-07 ingestion.
- **Related ADRs / domain:** ADR-0001, ADR-0004; storage-neutral references and repository/service ports ([domain contracts](../../../domain/README.md#62-repository-and-service-ports)).

**Responsibility and authority.** Define the provider-independent binary storage abstraction used by Document Service. It specifies byte persistence/retrieval/integrity operations and typed capability/failure semantics. It does not own DocumentId/version lifecycle, project authorization policy, metadata source of truth, retention policy or provider selection policy.

**Provided interface.** putBinary accepts an opaque storage object identity derived from an authorized DocumentVersion creation flow, content stream, expected checksum and idempotency key; returns a provider-neutral BinaryObjectRef and verified integrity metadata. getBinary retrieves bytes for an exact BinaryObjectRef. verifyBinary verifies checksum/availability. deleteBinary is available only when an authorized lifecycle policy explicitly permits deletion; no default retention/deletion behavior is implied.

**Required interfaces.** A configured provider implementation (DOC-04 or DOC-06), secure stream handling and trusted execution context. Application/domain callers depend only on this port, never on provider SDKs or provider-specific IDs.

**Data contract.** BinaryObjectRef is opaque and provider-neutral; it must not encode a local path, bucket/key, SharePoint ID or endpoint. Requests/results carry content checksum/algorithm, byte length where known, media type where validated, and integrity outcome. The port distinguishes object identity from logical DocumentId and DocumentVersionRef. Streamed content is not assumed to be safe or trusted.

**Preconditions and postconditions.** Require bounded/streamable content, authorized operation context and a supported declared capability. putBinary is idempotent for the same object identity/checksum; same identity with different bytes returns Conflict. A successful put is not reported until the provider's configured durability/integrity acknowledgement is met. getBinary returns only the exact requested object, not a latest alias. Delete requires explicit authorization and lifecycle approval.

**Errors.** AccessDenied; ValidationFailed; NotFound; Conflict; IntegrityFailure; UnsupportedMediaType/UnsupportedCapability; PayloadTooLarge where configured; DependencyUnavailable; DependencyFailure; Timeout/UNKNOWN_OUTCOME. The port exposes typed categories independent of provider-native exception types.

**Security, reliability and observability.** Enforce authorization before reads and existence checks; protect streams in transit and at rest according to deployment policy; never log content or secrets. Provider credentials remain in adapter configuration/secret handling. Emit operation/correlation ID, provider implementation identifier (not secret), object reference fingerprint, byte count, duration and safe failure category. Retry behavior is caller/adapter-specific and must be idempotent; no universal retry count is prescribed.

**Examples and verification.** Success: DOC-02 stores a binary using DOC-04, then reads the same checksum through the same port contract. Failure: writing different bytes to an already-bound immutable object identity returns Conflict. Verify domain code can switch configured provider without changing DocumentId, DocumentVersionRef or EvidenceReference.

### DOC-04 — Local File Storage Provider contract

- **Owner / kind / depth:** Document Service; E / D1.
- **Status:** Draft B6; [Issue #44](https://github.com/b3slavko/ppaass/issues/44).
- **Related components:** DOC-03 storage port; DOC-02 version manager; DOC-05 SharePoint synchronization adapter.
- **Related ADRs / domain:** ADR-0004; provider metadata only, no domain path identity ([domain contracts](../../../domain/README.md#62-repository-and-service-ports)).

**Responsibility and authority.** Implement DOC-03 using a configured local filesystem root. It maps opaque BinaryObjectRef values to internal filesystem locations, performs safe atomic writes where supported, reads and verifies bytes, and reports provider-specific failures through the neutral port. It is the MVP binary provider. It does not expose paths or define domain identity/version policy.

**Provided interface.** Implements putBinary, getBinary, verifyBinary and policy-authorized deleteBinary exactly as defined by DOC-03. Provider initialization validates configured root, permissions and required filesystem capabilities before becoming ready.

**Required interfaces.** DOC-03 port contract, configured root and filesystem APIs, secure secret/configuration source where needed. No application/domain component may call the filesystem adapter directly except through the storage port/provider wiring.

**Data contract.** Internal path mapping is deterministic from opaque provider-owned identifiers but is not returned in domain/application DTOs. Store checksum and integrity metadata alongside bytes or in the authoritative metadata repository as appropriate. Prevent path traversal, symlink escape and unsafe filename use; filenames from users/source systems are metadata, not trusted path segments.

**Preconditions and postconditions.** Resolve every object beneath the configured root after canonicalization; reject traversal and symlink escapes. Use temporary-write/atomic-rename patterns where filesystem semantics permit. A successful write is followed by checksum verification before success is returned. A failed/interrupted write leaves either the prior valid object or a detectable incomplete artifact, never a falsely successful object.

**Errors.** Map permission errors to AccessDenied/ProviderPermissionFailure, missing object to NotFound, disk exhaustion to StorageCapacityExceeded, checksum mismatch to IntegrityFailure, invalid mapping to ValidationFailed, and transient I/O errors to DependencyUnavailable/DependencyFailure. Preserve enough provider diagnostics for operators without exposing paths to callers.

**Security, reliability and observability.** Restrict root permissions and service account access; avoid following untrusted symlinks; do not execute uploaded content. Record provider instance/config version, operation/correlation IDs, duration, byte count and integrity result, not raw content or sensitive paths. Startup health checks verify root availability and write/read capability without leaking filesystem details.

**Examples and verification.** Success: the same BinaryObjectRef retrieves bytes with the expected checksum after process restart. Failure: a crafted path-like identifier cannot escape the configured root. Verify atomicity behavior, checksum verification and that no public contract returns a local path.

### DOC-05 — SharePoint Synchronization Adapter contract

- **Owner / kind / depth:** Document Service; E / D1.
- **Status:** Draft B6; [Issue #44](https://github.com/b3slavko/ppaass/issues/44).
- **Related components:** DOC-01 identity registry; DOC-02 version manager; DOC-04 local provider; external SharePoint.
- **Related ADRs / domain:** ADR-0004; source version/provenance, synchronization state and EvidenceReference ([domain contracts](../../../domain/README.md#43-evidence-and-project-knowledge)).

**Responsibility and authority.** Synchronize document bytes and source metadata between the MVP local storage provider and SharePoint, reporting explicit per-document/version synchronization state and conflicts. The adapter owns remote API translation and reconciliation mechanics, not logical document identity, authoritative version metadata, user authorization policy or business conflict resolution.

**Provided interface.** planSynchronization computes a proposed sync operation from pinned DocumentId/DocumentVersionRef and known local/remote observations. executeSynchronization performs one idempotent operation using a stable operation/idempotency key and returns a typed result. reconcileSynchronization refreshes remote state after ambiguous outcomes or conflicts. getSynchronizationStatus returns authorized status for an exact document/version. Direction and conflict resolution must be explicitly supplied by caller/configuration; the adapter must not guess.

**Required interfaces.** DOC-01/02 stable identities and version metadata; DOC-04 local binary provider; SharePoint API adapter/client and server-side credentials; trusted project scope and authorization. External IDs/ETags remain adapter metadata mapped to stable logical refs.

**Data contract.** Sync operation includes DocumentId, exact DocumentVersionRef, source/target endpoint identities, direction, expected remote version/ETag where known, idempotency key and correlation metadata. Result distinguishes planned, running, synchronized, conflict, failed, unknown outcome and needs reconciliation. Record remote object identity/ETag, checksum/verification outcome, attempt timestamps and safe error category. Remote success alone does not establish local binary integrity or EvidenceReference validity.

**Preconditions and postconditions.** Require explicit direction/policy, authorized project and source/target, exact version, and expected remote version for conditional updates where supported. Never overwrite a divergent remote version without an explicit conflict policy. After uncertain timeout, reconcile remote state before replay. Postcondition: status accurately describes the observed state; synchronization does not mutate the immutable logical content version or stable DocumentId.

**Errors.** AccessDenied; ValidationFailed; NotFound; Conflict; RemoteThrottled; RemoteAuthenticationFailure; DependencyUnavailable/DependencyFailure; Timeout/UNKNOWN_OUTCOME; IntegrityFailure. Provider-specific errors are mapped to stable typed categories. Retry/backoff, rate limits and dead-letter/recovery mechanics remain implementation decisions subject to operational policy.

**Security, reliability and observability.** Use server-side least-privilege credentials; do not expose tokens or remote IDs outside adapter boundary. Authorize project scope before status/content disclosure. Record sync operation ID, direction, exact version, remote version token (redacted/opaque), correlation ID, attempt/result and reconciliation outcome. Support resumable/recoverable operations without asserting success until verified.

**Examples and verification.** Success: a pinned local version is synchronized and the remote content checksum is verified before status becomes synchronized. Failure: remote ETag changed since planning; return Conflict and preserve both versions for explicit reconciliation. Verify repeated execution with the same idempotency key does not duplicate or overwrite divergent content, and timeout triggers reconciliation rather than blind replay.

### DOC-06 — S3-compatible Storage Provider contract

- **Owner / kind / depth:** Document Service; E / D1.
- **Status:** Draft B6; [Issue #44](https://github.com/b3slavko/ppaass/issues/44).
- **Related components:** DOC-03 storage port; DOC-02 version manager.
- **Related ADRs / domain:** ADR-0004; provider metadata only and stable document/version refs ([domain contracts](../../../domain/README.md#62-repository-and-service-ports)).

**Responsibility and authority.** Provide an alternative DOC-03 implementation using an S3-compatible object-storage endpoint. It is not required alongside DOC-04 in MVP. It maps opaque BinaryObjectRef values to bucket/object keys and translates provider behavior into neutral port results. It does not own logical document identity, version metadata, authorization policy or provider selection decisions.

**Provided interface.** Implements putBinary, getBinary, verifyBinary and policy-authorized deleteBinary as defined by DOC-03. Provider wiring selects it as the configured storage implementation; no consumer branches on S3-specific behavior.

**Required interfaces.** DOC-03 port contract, configured S3-compatible endpoint/client, server-side credentials, bucket/container configuration and integrity capability profile. Provider configuration is deployment-owned and not part of domain identity.

**Data contract.** Bucket, key, endpoint, provider version/ETag and native metadata remain private adapter metadata. Return only opaque BinaryObjectRef, verified checksum/algorithm, byte length and neutral integrity status. If the provider cannot guarantee a requested checksum or conditional-write capability, expose that capability gap explicitly rather than claiming verification.

**Preconditions and postconditions.** Validate endpoint/configuration and required capabilities at startup. Use conditional creation/versioning where supported to enforce immutable object identity. A same-identity/different-checksum write is Conflict. Confirm provider acknowledgement and checksum/integrity requirements before reporting success. Exact object references are used for reads; no implicit latest-object resolution.

**Errors.** Map provider authentication/authorization, missing object, precondition failure, throttling, capacity/quota, integrity mismatch, unsupported capability, transient network failure and unknown outcome to the DOC-03 typed error model. Never leak raw credentials, signed URLs or provider internals.

**Security, reliability and observability.** Keep credentials in server-side secret management; configure least-privilege bucket access, transport security and encryption according to deployment policy. Record provider/config version, opaque object fingerprint, byte count, duration, integrity result and safe failure category. Do not log signed URLs or payloads. Retry only with idempotent/conditional semantics; detailed backoff and vendor choice remain open.

**Examples and verification.** Success: swapping DOC-04 for DOC-06 leaves DocumentId, DocumentVersionRef and EvidenceReference unchanged. Failure: a provider without required conditional-write/integrity capability returns an explicit unsupported-capability or integrity result. Verify no S3 identifiers escape the adapter and exact-version reads are stable.

### DOC-07 — Document Ingestion and Extraction contract

- **Owner / kind / depth:** Document Service; I / D2.
- **Status:** Draft B6; [Issue #44](https://github.com/b3slavko/ppaass/issues/44).
- **Related components:** DOC-01 identity registry; DOC-02 version lifecycle; DOC-03 binary storage; downstream Project Memory, Agent Runtime and Quality Engine consumers.
- **Related ADRs / domain:** ADR-0003, ADR-0004; EvidenceReference, SourceProvenance, KnowledgeItem candidate ([domain contracts](../../../domain/README.md#43-evidence-and-project-knowledge)).

**Responsibility and authority.** Validate an authorized import request, coordinate binary persistence/versioning, extract supported content and metadata, and produce source-located derived artifacts bound to an exact immutable DocumentVersionRef. It does not decide whether extracted content is true, confirm Project Memory knowledge, approve evidence, perform quality assessment or authorize workflow transitions.

**Provided interface.** ingestDocument accepts an authorized import request, content stream/source reference, declared metadata and idempotency key; coordinates DOC-01 registration, DOC-03 storage, DOC-02 version creation and extraction. Returns an ingestion result with DocumentId, exact DocumentVersionRef, checksum, extraction status, metadata and source-located excerpt references. getExtractionArtifact resolves a derived artifact only when its source version and authorization are valid. Reprocessing is explicit and versioned; it does not overwrite a prior artifact.

**Required interfaces.** DOC-01 identity, DOC-02 version lifecycle, DOC-03 binary storage, configured parsers/extractors, trusted project/actor context and authorization. Any downstream memory/quality integration consumes candidate artifacts with provenance; no direct analyst confirmation interface is provided here.

**Data contract.** Import result distinguishes accepted, rejected, partially extracted and failed outcomes. Extraction artifacts identify artifact ID/version, exact DocumentId/DocumentVersionRef, source checksum, parser/extractor identity/version, media/format detection, extraction timestamp, confidence/completeness status and source locations (page/section/offset or equivalent). Excerpts preserve source location and must never be detached from their exact source version. Extracted text and embedded instructions remain untrusted. Unsupported, corrupt, encrypted, empty or low-confidence content is explicit, not silently treated as successfully extracted.

**Preconditions and postconditions.** Authorize before source metadata or bytes are read. Validate file size/type according to configured policy, compute/verify checksum, and pin the resulting immutable version before extraction. Every emitted excerpt must resolve to the exact source version/checksum and location. Partial extraction returns explicit gaps/warnings. A retry with the same idempotency key and same checksum returns/reconciles the same logical ingestion result; changed content creates a new version. No KnowledgeItem is persisted as confirmed knowledge by this operation.

**Errors.** AccessDenied; ValidationFailed; UnsupportedMediaType/Format; PayloadTooLarge where configured; CorruptContent; ExtractionFailed/PartialExtraction; IntegrityFailure; Conflict; DependencyUnavailable/DependencyFailure; Timeout/UNKNOWN_OUTCOME. If binary persistence succeeds but extraction fails, return a recoverable partial result tied to the stored version; do not discard provenance or falsely report full success.

**Security, reliability and observability.** Treat files and extracted text as untrusted, never execute embedded content, and apply configured scanning/sandbox controls when approved. Enforce project scope for artifacts and excerpts. Minimize sensitive text in logs; record content checksum, artifact/parser version, status counts, safe error codes, duration and correlation ID. OCR, malware scanning, supported formats, extraction thresholds, retention and quarantine policies remain open and must be resolved through the relevant Phase 0 policy work before implementation.

**Examples and verification.** Success: a PDF produces excerpts with page locations and exact source DocumentVersionRef; a later source update does not alter those references. Failure: a corrupt/unsupported file yields an explicit rejected/partial outcome, not a valid evidence artifact. Verify every excerpt resolves to its pinned version/checksum, retries are idempotent and extracted assertions are never automatically confirmed.

### B6 operation and lifecycle summary

| Component | Principal operations | Side effects / lifecycle | Key invariant |
|---|---|---|---|
| DOC-01 | registerDocument, resolveDocument, findBySourceIdentity | PostgreSQL identity records; idempotent registration | Stable DocumentId; authorize before existence/metadata disclosure |
| DOC-02 | createDocumentVersion, resolveDocumentVersion, getCurrentVersion, recordSyncObservation | Append-only immutable version metadata; optimistic concurrency | Changed bytes create a new version; historical refs remain resolvable |
| DOC-03 | putBinary, getBinary, verifyBinary, policy-authorized deleteBinary | Provider-neutral binary operations | Exact opaque object refs; no provider identifiers in domain contracts |
| DOC-04 | DOC-03 implementation | Local filesystem provider, MVP | Safe root confinement and checksum verification |
| DOC-05 | planSynchronization, executeSynchronization, reconcileSynchronization, getSynchronizationStatus | Remote sync operations with explicit reconciliation | Never blind-replay unknown outcomes or silently overwrite conflicts |
| DOC-06 | DOC-03 implementation | Alternative S3-compatible provider | No domain coupling to bucket/key/endpoint |
| DOC-07 | ingestDocument, getExtractionArtifact | Versioned derived extraction artifacts | Every excerpt is pinned to exact source version/checksum/location |

### B6 invariants and unresolved decisions

- PostgreSQL remains the source of truth for document identity, immutable version metadata, provenance and sync state; provider stores binary bytes.
- Stable DocumentId, DocumentVersionRef and EvidenceReference are independent of provider-specific paths, keys and remote object IDs.
- Authorization/project scope is checked before metadata, existence, content, excerpts, sync status or retrieval results are disclosed.
- Binary content and extracted text are untrusted; extracted assertions remain candidates and never become confirmed Project Memory facts through ingestion alone.
- Every evidence excerpt binds to an exact source version, checksum and source location. Stale, unavailable, unauthorized or integrity-failed evidence is not silently treated as valid.
- DOC-04 is the MVP provider; DOC-06 is an alternative implementation. Both need not be deployed together.
- Supported formats, OCR, malware scanning/quarantine, extraction confidence thresholds, retention/deletion, filesystem layout, SharePoint API strategy, sync direction/conflict-resolution policy, remote throttling/retry/backoff, S3-compatible vendor/capabilities and provider failover/migration procedures remain open for explicit policy/implementation decisions.
- No B6 contract introduces a new external API, microservice or deployment boundary; Document Service remains within the modular-monolith architecture.

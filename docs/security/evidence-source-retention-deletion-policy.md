# Evidence Source, Retention and Deletion Policy

- **Status:** Phase 0 proposed policy baseline; retention periods and source-authority decisions require owner approval
- **Workstream:** W0.3 — [Issue #17](https://github.com/b3slavko/ppaass/issues/17)
- **Related baseline:** [Data inventory, classification and trust boundaries](data-inventory-classification-trust-boundaries.md)
- **Architecture:** ADR-0003, ADR-0004; [Document Service L4](../architecture/c4/level-4/document-service.md); [domain baseline](../domain/README.md)

## 1. Purpose and decision boundary

This document defines a lifecycle model for evidence and derived data: source selection, reference/copy behavior, versioning, access, retention, deletion, legal hold and recovery. It is intended to make Phase 1 design implementable without inventing organizational retention periods or assuming authority over enterprise source systems.

This is a proposed architecture and policy baseline. It is **not** an approved records-retention schedule, legal hold policy, privacy/legal assessment, SharePoint operating agreement, AI-provider data-processing approval or implementation claim.

The following decisions remain with accountable owners:
- which system is authoritative for each source type;
- whether a source may be referenced, copied or both;
- approved retention periods and triggering events;
- who may authorize deletion and who may place/release a legal hold;
- which data classes may be processed by each AI provider and under what provider-side retention terms.

Until those decisions are approved, the application must not invent a retention period, delete an enterprise source, or send unapproved content to an external processor.

## 2. Established constraints and recommended defaults

### 2.1 Established constraints

1. PostgreSQL is the source of truth for document identity, immutable version metadata, evidence provenance and synchronization state. Binary storage is provider-independent (ADR-0004).
2. The MVP binary provider is local filesystem storage synchronized with SharePoint. An S3-compatible provider is an alternative implementation, not a simultaneous MVP requirement (ADR-0004).
3. Evidence references bind to stable identity, exact source/document version or fingerprint, checksum/integrity metadata, provenance and source location.
4. A changed source creates a new immutable document version. Historical references must not silently resolve to newer content.
5. Authorization is checked before source metadata, existence, bytes, excerpts, evidence or derived artifacts are disclosed, and again before relevant side effects.
6. Derived text, excerpts, embeddings and model outputs do not become confirmed facts merely because they were extracted or generated.

### 2.2 Recommended defaults for owner review

| Topic | Recommended default | Reason / consequence |
|---|---|---|
| Evidence identity | Store a stable EvidenceReference and exact DocumentVersionRef, not a provider path as domain identity | Keeps domain contracts portable across filesystem, SharePoint and S3-compatible storage |
| Source authority | Declare one authoritative source per source type/project integration; do not infer authority from the latest timestamp | Prevents ambiguous conflict resolution and silent overwrite |
| Access strategy | Prefer reference-in-place when source access and version resolution are reliable; use a managed copy only when analysis requires it or source constraints require it | Reduces unnecessary duplication, while recognizing that a reference alone may not preserve a stable evidentiary snapshot |
| Managed copy | If a copy is required, record its purpose, source identity/version, capture time, checksum, owner and retention trigger | Makes duplication explicit and auditable |
| Versioning | Immutable source versions and immutable derived-artifact versions; new source content creates a new version | Preserves historical analysis reproducibility |
| Retention | Define retention by record category and lifecycle trigger, not one global age limit | Evidence, audit, telemetry and backups have different purposes and obligations |
| Deletion | Use a tracked, dependency-aware deletion workflow with explicit partial/blocked outcomes | Avoids falsely reporting deletion when replicas or derived artifacts remain |
| Legal hold | Hold suspends in-scope destruction and propagates to dependent copies/derivatives; access remains separately authorized | Prevents deletion from defeating preservation obligations |
| Backup expiry | Deletion from active systems is followed by backup expiry under an approved backup schedule; restored backups must replay deletion/tombstone state | Avoids promising immediate physical erasure from immutable recovery media |
| External AI provider | Treat provider-side prompt/response retention as a separate lifecycle boundary governed by approved provider terms and configuration | Application deletion cannot be assumed to delete provider-side records |

These are recommendations for the project owner and accountable specialists to accept, revise or defer. They do not establish enterprise policy by themselves.

## 3. Evidence source and copy strategy

### 3.1 Evidence source modes

Each evidence item must declare one of the following source modes:

- **REFERENCE_ONLY** — the application stores source identity, locator/reference, exact version token or fingerprint, provenance and access metadata, but not a managed binary copy.
- **MANAGED_COPY** — the application stores a controlled binary copy in its configured document provider and records the originating source and capture details.
- **REFERENCE_AND_COPY** — both are retained, with an explicit reason for the copy and a declared authority relationship.

A source mode is metadata of the evidence record, not a permission grant. Provider paths, SharePoint IDs, URLs and object keys must never act as authorization tokens.

### 3.2 Selection criteria

Use REFERENCE_ONLY only when all required conditions are met:
- the source system provides a stable source identity and a version token or sufficiently strong content fingerprint;
- the application can re-check authorization when resolving the source;
- the source remains accessible for the expected analysis lifecycle, or unavailability is explicitly acceptable;
- source version and location can be resolved without silently substituting current content;
- source owner and organizational policy permit reference-based use.

Use MANAGED_COPY when one or more of the following is necessary and approved:
- the source cannot guarantee stable version retrieval;
- the analysis requires a durable snapshot independent of subsequent source edits;
- the source is temporary or may become unavailable during the analysis;
- offline/controlled processing requires a managed copy;
- organizational policy or a documented source agreement requires a copy.

Use REFERENCE_AND_COPY only where both access to the authoritative source and a durable analysis snapshot are required. Record why duplication is necessary and how the copy is reconciled with source changes and deletion.

### 3.3 MVP implications

The accepted ADR-0004 selects a local filesystem provider synchronized with SharePoint for the MVP. That provider choice does **not** by itself decide:
- whether SharePoint or another source is authoritative for each document;
- whether synchronization is one-way or bidirectional;
- which source changes may overwrite a managed copy;
- whether a SharePoint item is a source, a synchronization target or both;
- what happens when source access is revoked or the source is deleted.

These are explicit per-integration decisions. Until they are made, synchronization must preserve conflict and failure state rather than silently choose a winner.

### 3.4 Required provenance record

At minimum, an evidence record or its linked document-version record must preserve:

| Field | Purpose |
|---|---|
| EvidenceReference / DocumentId | Stable application identity |
| DocumentVersionRef | Immutable exact version used by the analysis |
| Source system and source identity | Origin independent of local path/object key |
| Source version token or fingerprint | Identifies the source snapshot |
| Content checksum and algorithm | Integrity verification for managed bytes and captured content |
| Source location | Page, section, paragraph, timestamp or equivalent locator |
| Capture/registration time and actor/context | Provenance and audit |
| Source mode | REFERENCE_ONLY, MANAGED_COPY or REFERENCE_AND_COPY |
| Authority declaration | Identifies the authoritative system for this source type |
| Access/sync observations | Records availability, authorization and synchronization status without treating observations as permanent grants |
| Derived-artifact links | Connects extraction, excerpts, chunks and embeddings to exact source version |

A missing version token or fingerprint must be explicit. A mutable URL alone is not an immutable evidence reference.

## 4. Lifecycle model

The lifecycle is split into source/evidence state and derived-artifact state. A source may remain available while a derived artifact is deleted, and a managed copy may be deleted while the enterprise source remains untouched.

### 4.1 Evidence lifecycle

| State | Meaning | Permitted transition |
|---|---|---|
| REGISTERED | Identity and provenance recorded; content may not yet be verified | VERIFYING, REJECTED |
| VERIFYING | Source access, version and integrity are being checked | AVAILABLE, UNAVAILABLE, INTEGRITY_FAILED |
| AVAILABLE | Exact source version is accessible and satisfies integrity checks | STALE, ACCESS_REVOKED, UNAVAILABLE, DELETE_PENDING, HELD |
| STALE | Current source differs or exact version cannot be confirmed | AVAILABLE after exact-version revalidation; UNAVAILABLE; DELETE_PENDING; HELD |
| ACCESS_REVOKED | Actor/application can no longer resolve source under current authorization | AVAILABLE only after fresh authorization; DELETE_PENDING; HELD |
| UNAVAILABLE | Source or managed copy cannot currently be retrieved | AVAILABLE after successful reconciliation; DELETE_PENDING; HELD |
| INTEGRITY_FAILED | Checksum/version integrity does not match expected evidence | Quarantined investigation; never AVAILABLE without explicit re-verification |
| DELETE_PENDING | Authorized deletion workflow is active | DELETE_BLOCKED, DELETE_PARTIAL, DELETED |
| DELETE_BLOCKED | Deletion is blocked by legal hold, unresolved authority or policy | Resume only after block is formally cleared |
| DELETE_PARTIAL | Some targets/dependencies deleted; one or more remain pending/failed | Retry/reconcile; DELETE_BLOCKED; DELETED |
| DELETED | All in-scope active targets and derived dependencies have reached the approved deletion outcome | Terminal, with minimal deletion audit record retained per policy |
| HELD | Destruction is suspended by an active hold | Prior eligible state after authorized hold release; then re-evaluate retention/deletion |

The implementation may use a simpler internal state model, but it must preserve the distinctions between unavailable, stale, access-revoked, integrity-failed, deletion-blocked and deletion-partial outcomes.

### 4.2 Derived-artifact lifecycle

Every extraction, OCR result, excerpt, normalized text, chunk, summary, embedding and AI-generated candidate that is retained must identify:
- its own artifact identity/version;
- exact source EvidenceReference and DocumentVersionRef;
- source checksum/fingerprint;
- extractor, transformation or embedding model identity/version as applicable;
- creation time and processing provenance;
- sensitivity/handling inheritance and retention linkage.

A derived artifact must not outlive its source's approved retention by default. A separate retention period is permitted only where an accountable owner approves an independent purpose and legal basis/requirement. Derived data must be invalidated or deleted when its source is superseded, withdrawn, deleted or placed on hold according to the approved lifecycle policy.

## 5. Retention schedule design

No numeric retention periods are set here. The data owner and records-management/legal/privacy specialists must approve them. The schedule must be explicit for each record class and environment.

| Record class | Retention trigger to define | Deletion/expiry scope | Owner input required |
|---|---|---|---|
| Enterprise source document | Source-system lifecycle, contract, project closure or other approved event | Enterprise source remains under source owner's policy; application must not delete it without delegated authority | Source owner and records owner |
| Managed binary copy | Analysis/project closure, source withdrawal, contract end or approved schedule event | Local/S3 copy, replicas, caches and temporary staging files | Data owner, source owner, platform operations |
| Document identity/version metadata | Evidence withdrawal, project deletion, approved schedule event or legal hold | PostgreSQL identity/version/provenance records, subject to minimal audit requirements | Data owner, records/legal |
| Extracted text, OCR, excerpts and chunks | Linked source retention event unless independently justified | Primary and cached artifacts, indexes, temporary extraction output | Data owner, privacy/security, platform |
| Knowledge items and findings | Project/analysis lifecycle and domain-specific record obligations | Current and historical versions, provenance links, superseded records | Process/data owner, records/legal |
| Embeddings and vector indexes | Source/derived-artifact deletion or rebuild trigger | Vectors, metadata, ANN/index copies, caches and snapshots | Data owner, AI/platform |
| Prompts, context bundles and model outputs | Invocation purpose completion and approved AI/telemetry policy | Application traces, retained request/response artifacts and provider-side data where controllable | Data owner, provider owner, privacy/legal |
| Workflow/job state and result references | Job completion, analysis closure and recovery/audit needs | Payload references, attempt history, result artifacts and dead-letter/reconciliation records | Application owner, operations, records |
| Security/audit events | Security, accountability and organizational audit requirements | Event stores and replicated audit sinks; any deletion exception must be explicit | Security, audit, legal/records |
| Diagnostic telemetry | Operational troubleshooting and service-level needs | Logs, traces, metrics, error payloads and correlation data | Platform/security/privacy |
| Backups and snapshots | Approved backup rotation and recovery schedule | Database, binary, audit and configuration recovery copies | Platform/IT, security, records |

A retention schedule must define, per record class:
1. retention start event and clock semantics;
2. active-use period and any closure trigger;
3. approved duration and authority;
4. legal-hold interaction;
5. deletion method and expected completion semantics;
6. backup expiry/recovery treatment;
7. exceptions and approval owner;
8. evidence required to demonstrate completion.

Do not use a single project-closure event to delete records that are subject to different obligations.

## 6. Deletion and withdrawal workflow

### 6.1 Request and authorization

A deletion/withdrawal request must identify the target project, evidence/document identity, requested scope, requester and reason/category. The service must:
- authenticate the requester and authorize the requested operation using server-side project/resource context;
- distinguish deletion of an application-managed copy from deletion of an enterprise source;
- resolve all linked versions and derived artifacts before execution;
- check legal hold, contractual/records restrictions and active processing dependencies;
- require an explicit authorized decision for deletion of a source-system item;
- record the request and decision without copying sensitive content into the audit record.

A user request must not be interpreted as authority to delete an enterprise source or bypass a legal hold.

### 6.2 Dependency-aware execution

The deletion coordinator should create a durable deletion operation and process a dependency graph. A recommended order is:

1. Mark the target as deletion-pending and prevent new analysis/retrieval use, subject to hold and approved workflow rules.
2. Remove or invalidate retrieval exposure: search references, caches, active indexes and derived-artifact availability.
3. Delete retained embeddings, chunks, excerpts, extracted text, OCR output and summaries in application-controlled stores.
4. Delete managed binary copies and temporary/staging replicas from the configured provider and synchronization locations, where in scope.
5. Remove or tombstone application metadata that is eligible for deletion; preserve only the minimum audit/deletion proof required by approved policy.
6. Request deletion/expiry from external processors where contract and API permit it; record the provider's outcome and any limits.
7. Mark completion only when every in-scope target has a verified terminal outcome. Otherwise report DELETE_PARTIAL or DELETE_BLOCKED with outstanding targets.

The exact order may vary where storage dependencies require it, but access/retrieval must be disabled before asynchronous physical cleanup completes.

### 6.3 Tombstones and retries

- Deletion operations require a stable operation ID, idempotency key, target scope and policy version.
- Each target records requested, attempted, verified, blocked or failed outcome, with timestamps and safe error codes.
- Retries must be idempotent or preceded by reconciliation. A timeout does not prove that deletion failed or succeeded.
- A tombstone prevents a stale replica, synchronization replay or backup restore from silently resurrecting deleted content.
- Reconciliation compares the deletion manifest against active stores, derived indexes, sync replicas and provider-side outcomes.
- The system must not claim physical deletion from a destination that provides only logical deletion, delayed expiry or no verifiable deletion mechanism.

### 6.4 Legal hold and retention exceptions

- A legal/records hold is a separately authorized control with scope, authority, start time, reason reference, review date and release event.
- Hold must prevent destructive actions on all in-scope records and derived copies. It does not automatically grant broader read access.
- If a deletion request conflicts with a hold, return DELETE_BLOCKED and preserve the request/decision trail.
- On hold release, re-evaluate the retention schedule and outstanding requests; do not automatically delete without rechecking authority and current policy.
- Whether audit/security records may be deleted, anonymized or retained as an exception is an organizational/legal decision, not a technical default.

## 7. Synchronization, backup and recovery interactions

### 7.1 SharePoint and managed storage

The synchronization contract must distinguish:
- source identity/version and source-side deletion;
- local managed-copy identity/version;
- synchronization observation/status;
- conflict and reconciliation state;
- authorization/access revocation;
- deletion/tombstone propagation.

A remote deletion or access revocation must not be silently treated as a successful local deletion, nor may a local delete silently remove the remote source. The integration policy must declare direction, authority and permitted operations. When authority is unclear or a conflict is detected, preserve the conflict and stop destructive overwrite.

### 7.2 Backups

- Backups are in-scope copies for classification, access control and retention.
- Backup schedules, locations, encryption, access and expiry periods require platform/security/records-owner approval.
- Active-store deletion may not immediately remove data from immutable backups. The approved policy must state the maximum backup expiry window and any exceptions.
- A restore must replay deletion tombstones and current legal-hold/retention state before the restored data is exposed to users or downstream processing.
- Restore validation must include checks for deleted evidence, revoked project access and derived-index rebuild/invalidation.
- No deletion SLA or physical-erasure guarantee is claimed until the backup and storage providers' behavior is verified.

## 8. AI provider and transient processing lifecycle

The application can control what it sends to an AI provider and what it retains locally, but it cannot assume that deleting an application record removes provider-side request logs or backups.

Before a data class is sent to a configured provider, the organization must approve:
- provider and processing location;
- contract/terms and data-processing commitments;
- whether prompts/completions are retained, for how long and for what purpose;
- training/improvement use and opt-out/configuration state, if applicable;
- provider deletion/export capabilities and exceptions;
- subprocessors, incident notification and access controls.

Application-side controls:
- construct task-specific, minimized context from authorized exact-version evidence;
- redact secrets and unnecessary personal data before dispatch;
- avoid sending raw binaries where structured excerpts are sufficient;
- avoid durable prompt/completion storage unless an approved use case requires it;
- retain only safe invocation provenance and telemetry by default;
- keep provider request identifiers only when needed for support, audit or deletion requests and under an approved schedule.

If provider-side deletion cannot be requested or verified, the system must not claim that external processing data has been erased. This limitation must be disclosed to the data owner before approving that processing path.

## 9. Required operational evidence and monitoring

A deletion/lifecycle operation should emit audit-safe events for:
- request received and authorization result;
- policy/schedule version and target manifest reference;
- hold check and decision;
- per-target attempt and verified outcome;
- provider/synchronization response class;
- retry/reconciliation and unresolved exception;
- final completion, partial completion or blocked outcome;
- authorized hold placement/release.

Events must not contain raw document content, prompts, credentials or unnecessary personal data. Audit retention and immutability are governed by a separately approved policy.

Operational monitoring should detect:
- deletion operations stuck beyond an approved service objective;
- derived artifacts or embeddings remaining after source deletion;
- tombstone/replica divergence and attempted resurrection;
- backup restore without deletion-state replay;
- SharePoint sync conflicts and stale managed copies;
- provider deletion requests without confirmed outcomes;
- access attempts against withdrawn, held, stale or unauthorized evidence.

## 10. Decisions and accountable owners still required

| Decision | Accountable input | Impact if unresolved | Recommended next action |
|---|---|---|---|
| Source authority per source type | Source-system owner and business/data owner | Cannot safely resolve conflicts or decide which copy is authoritative | Create a source registry for MVP integrations and name the authority for each |
| Reference/copy mode by source type | Data owner, source owner, security/privacy | Determines durable access, duplication and deletion scope | Approve a short decision table using the criteria in section 3 |
| SharePoint sync direction and delete propagation | SharePoint owner, document owner, platform operations | Risk of stale copies, accidental remote deletion or resurrection | Define one-way/two-way behavior and conflict/deletion semantics before implementation |
| Retention periods and triggers | Records-management/legal/privacy, data owner | No lawful/operational deletion schedule can be implemented | Approve per-record-class schedule; do not use a global default |
| Legal hold authority and process | Legal/records owner, security, business owner | Risk of unlawful destruction or indefinite over-retention | Define authorized roles, scope, review/release and audit |
| Backup lifecycle and restore objectives | Platform/IT, security, records owner | Cannot state deletion completion or recovery guarantees | Set backup expiry, RPO/RTO, restore access and tombstone replay requirements |
| Derived-data and embedding deletion | Data owner, AI/platform owner | Source deletion may leave searchable copies | Approve dependency inventory and deletion verification strategy |
| AI provider-side retention/deletion | Provider owner, procurement/legal, privacy/security | Application cannot promise provider-side erasure | Verify contract/configuration/API capabilities per approved provider |
| Audit and telemetry retention | Security, audit, privacy, platform operations | Conflicting accountability and privacy needs | Define separate schedules and minimal event fields |

## 11. Phase 1 design requirements

Phase 1 implementation planning must include:
- a source registry and explicit authority/mode declaration for each supported source type;
- immutable document/evidence version identity and checksum verification;
- a dependency graph linking source versions to extracted/derived artifacts;
- a retention-policy registry with versioned schedules and effective dates;
- durable deletion requests, target manifests, tombstones and idempotent/reconcilable execution;
- legal-hold checks at deletion planning and execution boundaries;
- provider-neutral binary deletion and synchronization status contracts;
- backup restore hooks that replay tombstones and current policy state;
- AI provider data-processing configuration/approval gates;
- audit-safe completion evidence and operational alerts.

These are requirements for future design and implementation, not assertions that components already exist.

## 12. Review and acceptance boundary

This document may be accepted as a **Phase 0 evidence lifecycle and retention design baseline** when its coverage, consistency and unresolved owner decisions are reviewed.

Acceptance of the design baseline does not approve numeric retention periods, source-system deletion, legal holds, provider-side processing, SharePoint conflict policy, backup expiry or legal compliance. Those require named accountable owners and specialist sign-off. Any material change to accepted architectural decisions must follow the ADR approval process.

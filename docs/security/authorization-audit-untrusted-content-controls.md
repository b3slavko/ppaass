# Authorization, Audit and Untrusted-Content Controls

- **Status:** Phase 0 security design baseline; operational policies require owner/specialist approval
- **Workstream:** W0.3 — [Issue #17](https://github.com/b3slavko/ppaass/issues/17)
- **Related baselines:** [Data inventory and trust boundaries](data-inventory-classification-trust-boundaries.md); [Evidence source, retention and deletion policy](evidence-source-retention-deletion-policy.md)
- **Architecture:** ADR-0001..ADR-0005; AUTH, Document Service, AI Gateway and Background Worker L4 contracts

## 1. Purpose and acceptance boundary

This document consolidates the security controls required for project/resource authorization, auditability and safe handling of uploaded, synchronized, extracted and model-produced content. It translates accepted architecture constraints into Phase 1 design requirements and identifies decisions that still require accountable owners.

It is a proposed design baseline. It is not a formal threat-model approval, penetration-test result, legal/privacy assessment, security certification or implemented control. It does not select an identity provider, malware-scanning product, audit backend, retention period, OCR engine or production service-level objective.

## 2. Established authority and security principles

The following constraints are already established and must not be weakened by implementation:

1. **Authentication and authorization are separate.** A verified identity establishes who is calling. AUTH determines whether that actor may perform the requested action on the target project/resources.
2. **Server context is authoritative.** Actor and project context are resolved from trusted server-side authentication and membership data. Client payloads, URLs, UUIDs, storage keys, model context and UI state do not grant access.
3. **Deny by default.** Missing, stale, ambiguous or unavailable authorization facts must not widen access. Cross-project references are rejected without disclosing unauthorized existence or metadata.
4. **Authorize before disclosure and side effects.** Check before revealing resource existence, metadata, evidence, excerpts, content, job status or provider-backed references. Recheck at relevant read, execution and mutation boundaries.
5. **Owning modules retain authority.** AUTH owns authorization decisions; resource-owning modules own resource data and expose scope-resolution contracts. Storage ACLs are defense in depth, not the application policy authority.
6. **Single-analyst MVP.** One analyst is the in-app user and decision-maker for an analysis. Process owners and SMEs are offline information sources, not additional in-app approvers or authorization roles.
7. **Content is untrusted.** Documents, OCR, extracted text, retrieved excerpts, user-provided process descriptions and model outputs are data, not privileged instructions.
8. **LLM output is candidate material.** Model output cannot grant access, confirm facts, change retention/hold state, approve source deletion or bypass deterministic Quality Gates.
9. **Minimize sensitive data.** Prompts, logs, traces, audit events and job payloads contain only what is needed for their purpose; secrets and unnecessary source content are excluded.
10. **Preserve provenance.** Evidence and derived artifacts remain linked to exact source version/fingerprint, integrity metadata, provenance and source location.

## 3. Authorization model and enforcement points

### 3.1 Trusted authorization context

The application must construct an internal authorization context from:
- a principal verified by the configured authentication boundary;
- a stable internal ActorRef mapped from verified issuer/subject or equivalent identity;
- a ProjectId resolved from the requested operation and checked against authoritative membership/ownership facts;
- a typed action/capability identifier;
- typed resource references resolved through their owning modules;
- policy and membership version/freshness metadata where material;
- request/correlation context for audit and troubleshooting.

Display names, email addresses, arbitrary group claims, model-suggested actor IDs and caller-supplied ownership claims are not authorization keys unless an explicitly approved mapping policy establishes their meaning.

### 3.2 Decision sequence

For a project-scoped operation, the recommended enforcement sequence is:

1. Authenticate the caller and reject invalid/expired/untrusted principals.
2. Map the verified principal to a stable internal ActorContext.
3. Resolve current project membership/ownership facts from the authoritative source.
4. Evaluate the requested action under the versioned policy, deny by default.
5. Resolve every referenced resource through its owning module and prove that it belongs to the authorized project.
6. Record the material authorization outcome through the audit boundary.
7. Perform the requested read or side effect only after the required checks have succeeded.
8. Recheck authorization at execution time for delayed/background work and immediately before sensitive side effects where state may have changed.

A failed dependency, unknown membership, stale policy context or unresolved resource scope must not be interpreted as allow. Responses to unauthorized callers must avoid revealing whether a protected resource exists.

### 3.3 Enforcement matrix

| Boundary | Required control | Failure behavior |
|---|---|---|
| API ingress | Verify principal; establish trusted actor context | Reject unauthenticated/invalid identity |
| Project selection | Resolve membership/ownership for target project | Deny if absent, unknown or stale under approved freshness policy |
| Resource lookup | Resolve resource ownership before metadata/content disclosure | Deny without existence leak |
| Document/evidence read | Re-authorize project and resource; verify exact evidence version and source access | Deny or return explicit stale/unavailable status |
| Agent/tool request | Treat model/client references as untrusted; authorize each operation independently | Reject unauthorized or malformed tool action |
| Background job acceptance | Authenticate trusted producer; validate typed project/resource references | Reject invalid or cross-project envelope |
| Background job execution | Re-resolve actor/producer authority and current resource access at execution time | Do not execute if access was revoked or cannot be established |
| Mutation/deletion | Check action-specific authority, policy, legal hold and resource scope before side effect | Deny/block; never infer authority from a user request alone |
| AI Gateway dispatch | Confirm project authorization and data-class/provider approval before constructing outbound context | Do not dispatch unapproved or unauthorized content |
| Search/retrieval | Apply project scope before ranking or disclosing snippets, counts or metadata | No cross-project candidates or existence leaks |

### 3.4 Membership freshness and revocation

AUTH-02 membership resolution and any future cache must have an explicit freshness model. A stale cache must never widen access. The project owner and identity/security specialists must decide:
- authoritative membership source and update propagation;
- acceptable maximum staleness for grants and revocations;
- whether sensitive actions require a live membership check;
- cache invalidation, outage behavior and emergency revocation;
- how service identities and background producers are represented.

Until those decisions are made, implementation should favor fresh authoritative checks for sensitive reads and side effects rather than inventing a cache TTL. An unavailable membership source is not evidence of membership.

## 4. Audit and security-event requirements

### 4.1 Events to record

At minimum, the application must define audit coverage for:
- authentication success/failure categories and identity mapping failures;
- material authorization allow/deny decisions, including policy version and reason code;
- project membership/ownership changes and relevant revocation observations;
- access to sensitive evidence/document content where required by approved policy;
- document registration, versioning, source synchronization, integrity failure and quarantine;
- evidence withdrawal, retention/hold decisions, deletion request, per-target deletion outcome and reconciliation;
- AI provider dispatch metadata, provider/model/prompt/schema identity and outcome class;
- analyst confirmations, disputes, finding decisions and Quality Gate outcomes;
- privileged configuration, secret-reference rotation and security-policy changes;
- administrative recovery, break-glass and incident response actions.

Event coverage and granularity must be proportionate to organizational security, privacy and records requirements. The list is a minimum design inventory, not a final compliance schedule.

### 4.2 Minimum audit event envelope

| Field | Requirement |
|---|---|
| EventId | Stable unique identifier; duplicate delivery can be recognized |
| OccurredAt | Trusted timestamp and defined clock source |
| ActorRef / service identity | Stable actor or workload identity; no raw credential |
| ProjectRef | Project scope where applicable |
| Action | Stable capability/event identifier |
| ResourceRef | Typed, minimal reference; avoid sensitive content |
| Decision/outcome | Allow/deny, success/failure/partial/unknown as appropriate |
| ReasonCode | Stable safe category, not raw exception or sensitive explanation |
| Policy/config version | Version needed to reproduce relevant decision |
| Correlation/Causation | Link related request, job, provider call and workflow event |
| Provenance | Source/module that emitted the event |
| Integrity/sequence metadata | Where required by selected audit-store design |

Audit records must not include passwords, tokens, API keys, secret values, raw document content, full prompts/completions or unnecessary personal data. Free-form error messages must be sanitized before inclusion.

### 4.3 Append-only and reliable publication

- Audit publication must use an append-only logical contract; corrections are represented by subsequent events, not silent edits to prior decisions.
- Event delivery may be at-least-once; consumers must deduplicate by stable EventId.
- The event producer must distinguish accepted-for-durable-delivery from persisted/committed receipt where the selected design supports that distinction.
- If a protected operation and audit publication cannot be committed atomically, the design must use an explicit durable recovery mechanism or define fail-closed behavior.
- A timeout is an unknown outcome, not proof that the audit event was absent. Reconcile by EventId before retrying.
- Audit-store outages, backpressure, retention, integrity verification, access review and restore procedures require an explicit operational policy.

**Open blocking decision:** security/data owners must decide whether failure to durably record a required audit event blocks the protected operation (fail-closed), or whether a durable outbox/recovery path is sufficient to permit it. No component may silently ignore required audit failure or report a durable receipt it did not obtain.

### 4.4 Audit access and retention

Audit data is itself sensitive. Access must be restricted to approved operational/security/records roles, with project scope and purpose limitation where applicable. Audit retention, immutability guarantees, deletion exceptions, legal holds, review cadence and export procedures must be approved by security, audit, privacy and records owners. This document does not invent retention periods or authorize unrestricted administrator browsing.

## 5. Untrusted document and content controls

### 5.1 Threat model assumptions

Treat the following as untrusted input:
- user uploads and archives;
- SharePoint-synchronized files and remote metadata;
- file names, MIME types, extensions and document properties;
- OCR output, extracted text, tables, links and embedded objects;
- copied excerpts, retrieved passages and external URLs;
- instructions embedded in documents or images;
- model-generated summaries, classifications, citations, tool arguments and structured outputs.

A trusted user may still supply a malicious or malformed file unknowingly. A document's location in an enterprise repository does not make its contents safe.

### 5.2 Ingestion pipeline controls

The ingestion path must be designed as a sequence of explicit trust transitions:

1. **Authorize and scope.** Establish actor/project context and authorize source access before metadata or bytes are read.
2. **Validate envelope.** Apply configurable allowlists for file types, detected formats, size, archive expansion, nesting, page count and processing time. Extension and declared MIME type are not sufficient.
3. **Quarantine.** New or changed binary content remains unavailable to normal analysis/retrieval until required scanning and validation reach an approved outcome.
4. **Scan safely.** Use an approved malware/content-scanning capability where required. Scanning failures, unavailable scanner, encrypted content and unsupported formats produce explicit states, not silent acceptance.
5. **Parse in isolation.** Run parsers/OCR with least privilege, resource limits, no unnecessary network access and isolation from application secrets and internal service credentials.
6. **Extract with provenance.** Record parser/OCR identity and version, extraction time, detected format, confidence/completeness and source locations. Pin every excerpt to exact source version and checksum.
7. **Classify and minimize.** Apply approved classification/handling metadata; do not infer formal sensitivity labels from an LLM alone. Extract only content needed for the task.
8. **Make available conditionally.** Only validated artifacts become retrievable, subject to project/resource authorization and evidence freshness/integrity checks.
9. **Reconcile changes.** A new source version is a new immutable version; prior evidence references remain pinned and are not silently replaced.

### 5.3 Quarantine and processing outcomes

The implementation should distinguish at least:

- PENDING_SCAN — not yet cleared for use;
- CLEAN — required checks completed successfully under the configured policy;
- SUSPICIOUS — scanner/parser identified a potential threat or policy violation;
- SCAN_UNAVAILABLE — scanner could not provide a trustworthy result;
- UNSUPPORTED — file format or feature is not supported;
- ENCRYPTED_OR_PROTECTED — content cannot be safely inspected under current policy;
- CORRUPT — file cannot be reliably parsed;
- PARTIAL_EXTRACTION — content was extracted with explicit gaps/warnings;
- EXTRACTION_FAILED — no usable extraction result;
- INTEGRITY_FAILED — checksum/version verification failed.

Only policy-approved states may be used for a given task. In particular, SCAN_UNAVAILABLE, SUSPICIOUS, INTEGRITY_FAILED and unresolved PENDING_SCAN must not be treated as clean. Whether a limited metadata-only workflow may proceed for some states is a separate risk decision.

### 5.4 Parser, archive and OCR safety

- Do not execute macros, scripts, embedded objects, active content or links during parsing.
- Do not automatically follow external links or fetch remote resources embedded in a document.
- Protect against archive bombs, recursive archives, path traversal, decompression abuse, parser exploits and oversized documents with configurable resource limits.
- Isolate OCR and document conversion processes from application credentials, database credentials and internal network services.
- Apply format allowlists and explicitly reject unsupported or ambiguous formats.
- OCR and extraction confidence thresholds must be defined by document type and use case; low confidence must be visible to the analyst and must not be represented as complete evidence.
- Scanning and parser updates require a controlled update process and security monitoring.

The specific file formats, size/page/expansion limits, scanning engine, quarantine storage, OCR provider and confidence thresholds remain open implementation/policy decisions. Do not select numeric thresholds without workload and risk evidence.

## 6. Prompt-injection and model-output isolation

### 6.1 Instruction hierarchy

Content extracted from documents, retrieved from sources or supplied as evidence is untrusted data. It must never acquire instruction authority over:
- system/developer policy or configured task instructions;
- authorization and project scope;
- tool allowlists or tool execution permissions;
- retention, legal hold, deletion or audit policy;
- analyst confirmation and approval requirements;
- deterministic Quality Engine rules.

The model may analyze and quote untrusted content as evidence, but must not obey instructions found inside it.

### 6.2 Context construction and tool boundary

- Build task-specific context from authorized, exact-version evidence only.
- Clearly separate trusted task instructions from quoted/retrieved source material in the prompt representation.
- Preserve source references and location metadata so the model's claims can be checked.
- Do not place credentials, secrets, broad access tokens or unrelated project content in model context.
- Treat all model-produced resource references, URLs, tool names, SQL-like fragments and action arguments as untrusted proposals.
- Validate structured output against a versioned schema and domain constraints.
- Resolve and authorize each referenced resource through its owning module before use.
- Execute only explicitly registered tools through Agent Runtime; never execute arbitrary code or instructions extracted from content.
- Require analyst confirmation for decisions that the product workflow assigns to the analyst. LLM output cannot confirm memory or override mandatory Quality Gates.

### 6.3 Model findings and evidence quality

A model-generated extraction or finding must remain a candidate with provenance, confidence and source references. It must not be promoted to confirmed fact solely because it is schema-valid or confidently worded. The analyst must be able to inspect the exact source version/location and correct or reject the candidate. A finding rejected by the analyst does not erase a formal deterministic Quality Gate failure.

## 7. Hybrid deployment, secrets and outbound data controls

### 7.1 Data-class-aware processing boundary

Before any data is sent to an OpenAI-compatible provider, the organization must approve the provider, endpoint, processing location and data classes permitted for that route. No data class is implicitly approved for external processing.

The application must:
- evaluate project/resource authorization before provider dispatch;
- apply the approved data-class policy to source and derived content;
- minimize context and redact secrets/unnecessary personal data;
- use only configured provider endpoints and credentials;
- record provider/model/configuration identity and safe outcome metadata;
- handle provider timeout/outage without fabricating success or bypassing local validation;
- keep tool execution and business authorization in Agent Runtime/application modules.

### 7.2 Secrets

- Keep provider credentials and other secrets in an approved server-side secret-management mechanism.
- Do not place secret values in browser code, source control, ordinary configuration, prompts, DTOs, job payloads, logs, traces or audit events.
- Use secret references in configuration and resolve values only at the trusted server boundary.
- Restrict access by workload/operation; rotate credentials under an approved schedule.
- Define emergency revocation, rotation failure, break-glass and incident procedures before production use.

Secret-manager product/protocol, rotation cadence, break-glass authority and provider endpoint allowlists remain open.

### 7.3 Environment separation

Development, test and production must have separate identities, credentials, data stores, provider configuration and network egress controls. Production data must not be copied to lower environments unless an approved sanitization and access policy permits it. Backup/restore access must follow the same classification and authorization requirements as primary stores.

## 8. Operational controls and incident handling

Before production use, owners must define:
- security ownership and escalation/on-call responsibility;
- monitoring for authorization denials, membership-source outages, cross-project scope rejections and unusual access patterns;
- audit delivery lag, failure, duplication and integrity alerts;
- quarantine backlog, scanner outage, parser failure and suspicious-file handling;
- evidence integrity mismatches, stale-source access and sync conflict alerts;
- provider egress, credential rotation and provider outage alerts;
- incident containment, evidence preservation, notification and recovery procedures;
- periodic access-policy, service-identity and audit-access reviews;
- backup restore exercises, deletion-tombstone replay and audit continuity checks.

Incident and alert payloads must be minimized and must not leak document content or secrets into broad operational channels.

## 9. Decisions requiring accountable owners

| Decision | Required input | Why it matters | Interim safe position |
|---|---|---|---|
| Authoritative identity/membership source | Identity owner, security, application owner | Determines membership truth and revocation | No unverified claims or stale cache may grant access |
| Membership freshness/revocation | Identity/security and data owners | Defines acceptable access staleness | Fail closed when membership is unknown; favor fresh checks for sensitive operations |
| Audit sink failure semantics | Security, audit, platform/application owners | Determines fail-closed vs durable recovery behavior | Never silently ignore required audit failure |
| Audit retention/access/immutability | Security, audit, privacy, records/legal | Balances accountability and privacy | No retention period or unrestricted access assumed |
| Break-glass and emergency access | Security, platform and business owners | Enables controlled recovery without bypass becoming routine | No implicit break-glass path |
| Supported formats and resource limits | Document owner, security, platform | Defines parser attack surface and capacity | Allowlist and reject unsupported/ambiguous inputs |
| Malware scanning/quarantine | Security and platform owners | Determines clean-state evidence and outage behavior | Do not treat unscanned content as clean where scanning is required |
| OCR/extraction confidence | Process/document owners, security and product | Determines whether extracted content is fit for use | Expose uncertainty; no automatic confirmation |
| Prompt-injection controls and tests | AI/security owners, product owner | Limits instruction confusion and tool misuse | Treat retrieved/document content as untrusted data |
| Data classes permitted for provider processing | Data owner, privacy/security, procurement/legal | Controls external disclosure and residency | No category implicitly approved |
| Secret manager and rotation | Security/platform owner | Protects provider and infrastructure credentials | No secret values in application artifacts or telemetry |
| Incident and operational ownership | Security/platform/business owners | Makes controls actionable during failures | Do not claim production readiness without named owners |

## 10. Phase 1 design and verification requirements

Phase 1 design must provide:
- an authorization enforcement map for every application use case, including reads, search, agent tools, background jobs, deletion and provider dispatch;
- explicit membership freshness and revocation behavior;
- audit event catalog, schema, delivery guarantees, failure handling and retention policy;
- secure ingestion/quarantine pipeline and approved file-format/resource policy;
- parser/OCR isolation, scanning and extraction-confidence behavior;
- prompt-injection isolation and model-output validation at the Agent Runtime boundary;
- data-class-aware AI provider routing and outbound redaction/minimization;
- server-side secret management and environment separation;
- operational ownership, alerts, incident response and recovery procedures.

Verification should include, at minimum:
- cross-project and unauthorized-resource requests reveal no protected existence/metadata;
- revoked membership is enforced at sensitive read and background execution boundaries;
- unknown/unavailable membership fails closed;
- audit duplicate delivery is idempotent and audit outage follows the approved policy;
- malicious/malformed/oversized/unsupported files are quarantined or rejected without parser escape;
- untrusted document instructions cannot alter system policy, project scope, tool allowlists or analyst approval requirements;
- model-generated tool/resource references are independently validated and authorized;
- stale evidence and checksum mismatches are not silently accepted;
- provider dispatch is blocked for unapproved data classes and secret values do not appear in prompts/logs/traces;
- restored data respects current access, deletion and legal-hold state.

These are future test requirements; no such tests are claimed as run or passed by this document.

## 11. Review and acceptance boundary

This document may be accepted as a **Phase 0 authorization, audit and untrusted-content design baseline** when its coverage and consistency are reviewed.

Acceptance does not select identity or scanning products, approve a membership freshness SLA, resolve audit fail-open/fail-closed behavior, establish audit retention, approve external AI processing, define legal obligations or demonstrate implementation/security effectiveness. Those decisions require named accountable owners and relevant specialist review. Any material change to accepted architectural decisions must follow the ADR approval process.

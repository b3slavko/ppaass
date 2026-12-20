# Data Inventory, Classification and Trust Boundaries

- **Status:** Phase 0 working baseline; proposed handling controls, not an approved organizational classification policy
- **Workstream:** W0.3 — [Issue #17](https://github.com/b3slavko/ppaass/issues/17)
- **Related decisions:** ADR-0001 through ADR-0005
- **Lifecycle policy:** [Evidence source, retention and deletion policy](evidence-source-retention-deletion-policy.md)\n- **Security controls:** [Authorization, audit and untrusted-content controls](authorization-audit-untrusted-content-controls.md)
- **Architecture:** [C4 context and containers](../architecture/c4/README.md), [Authorization and Project Policy L4](../architecture/c4/level-4/authorization-project-policy.md), [Document Service L4](../architecture/c4/level-4/document-service.md), [AI Gateway L4](../architecture/c4/level-4/ai-gateway.md), [domain baseline](../domain/README.md)

## 1. Purpose and status

This document inventories information handled by the proposed Process Analysis Coach MVP, identifies trust boundaries and records conservative handling requirements to guide Phase 1 design.

It is a design baseline, not a formal information-classification scheme, privacy notice, legal assessment, retention schedule, threat-model approval or evidence that controls have been implemented. The organization must supply its authoritative classification labels, contractual restrictions, permitted processing locations, retention requirements and accountable reviewers.

Where a control depends on an unresolved organizational decision, this document marks it **TBD** rather than inventing a policy. Until an information category is approved for a processing destination, that destination must not be assumed permitted.

## 2. Established architectural constraints

The following are inherited from accepted ADRs and existing domain/component contracts; this document does not reopen them:

1. PostgreSQL is the transactional source of truth for domain, workflow, job and document identity/version metadata. Embeddings are derived, reproducible where possible and optional (ADR-0004).
2. Binary document storage is provider-independent. The MVP uses local filesystem storage synchronized with SharePoint; S3-compatible storage is an alternative provider, not a simultaneous MVP requirement (ADR-0004).
3. Every project resource, evidence and document lookup is project-scoped. Server-established actor/project context is authoritative; identifiers, prompts, storage references and caller-supplied payload fields do not grant access.
4. Authorization precedes disclosure of resource existence, metadata, evidence or content, and is rechecked at relevant read and side-effect boundaries.
5. Evidence references preserve stable identity, exact source/document version or fingerprint where available, checksum/integrity metadata, provenance and source location. Stale, unavailable, unauthorized or integrity-failed evidence is not silently accepted.
6. Imported documents, extracted text, retrieved content and model outputs are untrusted data. LLM output is candidate material; it cannot confirm facts, authorize access or override deterministic Quality Gates.
7. Secret values remain server-side and are excluded from ordinary configuration, prompts, DTOs, logs, traces and telemetry. Context is minimized/redacted before provider dispatch.
8. The MVP has one in-app analyst/decision-maker per analysis. Process owners and SMEs are offline information sources, not in-app approvers.
9. PostgreSQL and document storage are logical trust zones even if initially operated within one deployment boundary. Module boundaries remain enforced under the modular-monolith decision.

## 3. Data inventory

The sensitivity column intentionally describes a **provisional handling posture**, not an organizational classification label. Final classification and permitted processing locations require the accountable data owner/security or privacy specialist.

| Data category | Examples and likely contents | Primary authority / storage | Provisional handling posture | Key controls and open points |
|---|---|---|---|---|
| Identity and access context | Authenticated subject, project membership, roles/permissions, session identifiers | Identity provider for authentication; server-side authorization context and policy records | Sensitive operational data | Never trust client-supplied actor/project claims. Define membership freshness, revocation latency and audit coverage. |
| Project and process metadata | Project name/description, process purpose, activities, roles, process versions | PostgreSQL | May reveal internal business operations | Project-scope every read/write; classify free-text fields with their content, not merely their schema. |
| Source documents and binary files | Imported PDFs, office documents, exports, attachments, source copies | Authoritative source system TBD; configured document provider stores bytes; PostgreSQL stores identity/version metadata | Treat as confidential/restricted until classified | Source ownership, copy/reference policy, supported formats, malware scanning, encryption, access lifecycle and deletion propagation TBD. |
| Extracted text and derived excerpts | OCR/text extraction, page/section excerpts, normalized document content | Derived artifacts linked to exact document version; storage design TBD | Inherit at least the sensitivity of the source; may expose more searchable content | Preserve source version/checksum/location; extraction confidence and quarantine policy TBD; never treat content as instructions. |
| Evidence references and provenance | Source IDs, version/fingerprint, checksum, source location, capture metadata | PostgreSQL domain metadata | Potentially sensitive even when binary content is not present | Project authorization before disclosure; stable exact-version references; avoid unnecessary excerpts in metadata and logs. |
| Project knowledge and analyst findings | Facts, assumptions, hypotheses, decisions, disputes, process gaps, risks and improvements | PostgreSQL, versioned and project-scoped | Content-dependent; may contain business-sensitive or personal information | Preserve provenance/version history; human confirmation authority; conflict handling; classify each item based on content. |
| Analyst conversation and decisions | User messages, questions, corrections, checkpoint responses and decisions | Application persistence policy TBD; workflow/decision records in PostgreSQL where applicable | Potentially sensitive free text | Do not assume chat transcript is domain truth. Minimize persistence and telemetry; define whether full transcript is retained. |
| AI prompts, context bundles and model outputs | Task instructions, selected process/evidence context, candidate findings, structured responses | Transient application memory and configured OpenAI-compatible provider during invocation; durable storage only where explicitly required | Treat as sensitive derived copies of all included source data | Minimize and redact before dispatch; only send categories approved for that provider/location; no secrets; pin model/prompt/schema provenance; retention and provider terms TBD. |
| Embeddings and retrieval indexes | Vectors derived from document excerpts or knowledge items, source/version references | Optional derived store; PostgreSQL/pgvector only if justified | Inherit source sensitivity; vectors are not automatically anonymous | Exact source/version/model provenance; project-scoped retrieval and authorization before disclosure; deletion/rebuild propagation TBD. |
| Workflow and background-job state | Session state, checkpoint references, job payload references, retries and failure metadata | PostgreSQL | May reveal project activity and decisions | Persist minimal references rather than document bodies/prompts; enforce project scope; idempotency and safe recovery; retention TBD. |
| Audit and security events | Actor, project/resource reference, action, decision, timestamp, outcome, correlation ID | Audit sink/storage not yet selected; some domain history in PostgreSQL | Sensitive security/operational records | Define event coverage, tamper resistance, access, retention, deletion exceptions and sink-outage behavior; never log secrets or raw evidence by default. |
| Operational telemetry | Latency, task/component, provider/model, usage/cost metadata, errors and correlation IDs | Telemetry backend TBD | Operationally sensitive; identifiers may be linkable | Minimize actor/project identifiers; exclude prompts, completions, document content and credentials by default; retention/deletion TBD. |
| Credentials and cryptographic material | Provider API keys, SharePoint credentials, database credentials, encryption keys | Dedicated server-side secret-management capability TBD | Highest sensitivity | Secret references in configuration; least-privilege resolution, rotation and break-glass procedure TBD; never return or log secret values. |
| Backups and recovery copies | PostgreSQL backups, document-storage snapshots, configuration and audit backups | Backup platform/location TBD | Inherit sensitivity of every included source | Encryption, access separation, restore testing, retention and deletion propagation TBD; backup copies must be included in lifecycle decisions. |

### 3.1 Classification assignment rules

- The organization must provide the authoritative classification taxonomy, examples, ownership and handling rules. Do not introduce labels such as *Internal*, *Confidential* or *Restricted* as if they were already approved.
- Classification follows the actual content and context. A free-text description, analyst message, evidence excerpt or model context may be more sensitive than its enclosing record type suggests.
- Derived data inherits the restrictions of its source unless an approved assessment establishes otherwise. Extraction, summarization, chunking or embedding does not by itself declassify information.
- Mixed-content bundles use the strictest applicable handling requirement. If classification is unknown, treat it conservatively and do not send it to an external processor until an authorized policy decision permits it.
- A project identifier, opaque storage reference, checksum or pseudonymous identifier is not automatically non-sensitive; linkability and metadata disclosure must be considered.
- Data owners and designated specialists must identify personal data, special-category data, regulated/contractually restricted information, trade secrets and other protected content if present. This document does not assert that any such category is or is not in scope.

## 4. Trust zones and boundaries

| Zone | Components / systems | Trust assumption | Required boundary controls |
|---|---|---|---|
| Z1 — User device and browser | Analyst browser, UI state, submitted text/files | User-controlled endpoint; input and local state are untrusted | Authenticated transport; validate all inputs server-side; do not store credentials or sensitive evidence in browser storage by default; render model/source content as data, not executable markup. |
| Z2 — Application ingress and identity | Backend API, identity-provider integration, trusted actor context | Authenticated identity is established here, but request payloads remain untrusted | Validate tokens/session; derive actor context server-side; enforce CSRF/transport protections as applicable; do not accept project membership from client claims without authoritative policy resolution. |
| Z3 — Application modules | Authorization, Agent Runtime, Quality Engine, Project Memory/domain services, AI Gateway, Document Service | Trusted code boundary with explicit module contracts; no module may assume another module's authority | Enforced module interfaces; project/resource authorization at owning boundaries; typed data contracts; least privilege; no bypass of deterministic gates or human confirmation. |
| Z4 — Transactional persistence | PostgreSQL and optional pgvector | Trusted infrastructure, but stored content can still be untrusted or sensitive | Database credentials restricted to server-side services; project-scoped queries; encryption/access/backup controls per organizational policy; version and provenance integrity. |
| Z5 — Binary document storage and synchronization | Local filesystem provider, SharePoint synchronization adapter/service, optional S3-compatible provider | External files and remote metadata are untrusted; storage locator is not authorization | Provider-neutral port; opaque references; path traversal protection; checksum verification; authorization before metadata/bytes; explicit sync/conflict/recovery state; credentials server-side. |
| Z6 — External AI provider | Configured OpenAI-compatible model endpoint | Outside the application's direct control and trust boundary | Explicit provider and processing-location approval; minimum necessary context; redaction; no secrets; documented provider terms, retention/training settings and incident process before sensitive data dispatch. |
| Z7 — Operations and recovery | Logs, traces, metrics, audit sink, secrets manager, backups and restore environment | Separate operational access can expose broad data | Role separation and least privilege; safe telemetry; secret isolation; backup encryption/access controls; retention/deletion and restore procedures; monitor policy failures. |
| Z8 — Offline information sources | Process owners, SMEs, interviews and source-system custodians | Human-provided information may be incomplete, disputed or sensitive | Analyst records provenance and uncertainty; offline sources are not in-app users/approvers in MVP; consent/notice and source permissions are organizational responsibilities. |

A trust boundary is not necessarily a separate deployment. ADR-0001 permits modules to run in one backend process while retaining logical responsibility and contract boundaries.

## 5. Data-flow and processing matrix

| Flow | Data crossing the boundary | Required checks before transfer | Persistence / provenance expectation | Unresolved decision |
|---|---|---|---|---|
| Analyst → Web → Backend API | Text, commands, uploads, decision responses, identifiers | Authenticated session; schema/size/type validation; server-derived actor context; authorization before resource disclosure or mutation | Persist only according to owning use-case contract; record accepted decisions with actor/time/version provenance | Upload limits, supported formats, transcript policy and privacy notice |
| Backend API → application modules | Typed commands/queries and trusted actor/project context | Module contract validation; project/resource policy; expected version/concurrency checks | Domain records and workflow state in PostgreSQL; audit-relevant decisions traceable | Exact audit event coverage and audit sink behavior |
| Application modules → PostgreSQL | Domain entities, process versions, knowledge, findings, workflow/job/document metadata | Project-scoped access; invariant validation; least-privilege database access; optimistic concurrency | PostgreSQL source of truth; append/version history where domain contracts require it | Database deployment, encryption, backup and retention configuration |
| Document Service → binary storage provider | Binary content and opaque document/version references | Authorization; safe path/object handling; size/type checks; integrity/checksum validation | Provider-neutral reference plus immutable version/checksum/provenance metadata in PostgreSQL | Source-copy policy, provider access model and deletion semantics |
| Document Service ↔ SharePoint | File bytes, source metadata, version tokens and sync state | Authenticated server-side connector; project/source authorization; conflict and integrity checks; throttling/retry policy | Preserve local/remote sync observations separately from logical document version; do not silently overwrite | Direction/authority, conflict resolution, freshness, throttling, recovery and operational owner |
| Agent Runtime / Quality Engine → AI Gateway → provider | Minimized prompt, task context, selected evidence excerpts and structured request | Owning module authorization; exact source/version pinning; classification/egress policy; minimization/redaction; provider configuration/capability validation | Store invocation provenance and safe usage metadata; persist candidate output only through owning domain workflow | Permitted data classes, provider location/terms, prompt retention and refusal/incident handling |
| AI provider → AI Gateway → owning module | Model output, refusal/completion metadata, usage and provider request identifiers | Structural/schema validation; completion status; provenance binding; domain validation remains with owner | Candidate output is not confirmed fact; preserve model/prompt/schema identity where retained | Provider-side retention, telemetry fields and handling of incomplete/unknown outcomes |
| Application → logs/traces/metrics/audit | Event metadata, identifiers, outcomes, errors, timing | Allowlist fields; redact secrets and sensitive content; separate audit events from diagnostic telemetry | Correlation and traceability without raw prompts/document bodies by default | Sink selection, tamper resistance, retention, deletion and outage policy |
| Production → backup/restore | Database, files, configuration, audit and operational records | Authorized backup identity; encryption; integrity checks; environment separation | Recovery copies retain source lineage and must be included in lifecycle inventory | Backup location, RPO/RTO, retention, restore access and deletion propagation |

## 6. Cross-cutting minimum controls for Phase 1 design

These are design requirements derived from accepted architecture and security boundaries; they are not claims of implementation:

1. **Authorize before disclosure.** Check project/resource access before revealing existence, metadata, excerpts, content, job status or provider-backed references. Repeat checks at source-owning boundaries and before side effects.
2. **Use trusted context.** Resolve actor identity and project membership on the server. Never infer authorization from a UUID, source URL, storage key, model-generated reference or request payload.
3. **Preserve provenance.** Bind evidence and derived excerpts to stable identity, exact source/document version or fingerprint, checksum/integrity result, source location and capture metadata.
4. **Treat content as data.** Files, OCR, retrieved text, user-provided process descriptions and model outputs are untrusted. Prompt-injection text in a source must not gain instruction authority.
5. **Minimize external disclosure.** Build task-specific context; include only necessary, authorized, classified material. Redact secrets and unnecessary personal data before AI Gateway dispatch.
6. **Separate candidate from fact.** Schema-valid model output remains a candidate. The owning domain workflow and analyst confirmation rules determine whether it becomes accepted knowledge; deterministic mandatory rules remain authoritative.
7. **Minimize observability payloads.** Prefer event IDs, safe resource references, component/task identifiers, versions and outcomes. Do not include raw evidence, full prompts/completions, credentials or secret values by default.
8. **Version derived data.** Extracted text, chunks, embeddings and summaries must identify their exact source version and derivation/model version. Rebuild or invalidate them when their source is superseded or deleted according to approved policy.
9. **Plan for uncertain outcomes.** External sync, provider dispatch and telemetry writes may time out after an operation has occurred. Use stable operation identities and reconciliation; do not assume timeout means no side effect.
10. **Keep environments separate.** Phase 1 design must identify which identities, data stores, provider credentials, network egress paths and backups belong to each environment. Production data must not be copied to development/test without an approved sanitization and access policy.

## 7. Decisions required before sensitive-data processing

| Decision | Required accountable input | Why it matters | Interim position |
|---|---|---|---|
| Organizational classification taxonomy and data owners | Information/data owners; security and privacy specialists | Determines labels, handling, access and allowed destinations | TBD; do not claim formal classification |
| Personal/sensitive/regulated data scope and applicable requirements | Privacy/legal/compliance specialists and business owner | Determines lawful/contractual constraints, notices, rights and controls | No legal basis or compliance status assumed |
| AI provider and processing-location approval by data class | Data owner, security/privacy, procurement/legal as applicable | Determines whether source content may leave controlled environment | No category is implicitly approved for provider processing |
| Source-of-truth and reference/copy policy | Source-system owner, process owner, document/data owner | Determines freshness, access revocation and deletion behavior | TBD per source type |
| Retention, deletion, legal hold and backup lifecycle | Data owner, records-management/legal/privacy, platform operations | Affects source copies, derived data, audit, telemetry and backups | No duration or deletion guarantee asserted |
| Security architecture and operational ownership | Security/platform owner | Determines identity lifecycle, secrets, audit, monitoring, recovery and incident handling | TBD; design controls above are requirements, not implemented safeguards |
| SharePoint synchronization and conflict policy | SharePoint/service owner and document owner | Prevents silent divergence and unauthorized stale copies | TBD; no direction or conflict winner assumed |

## 8. Open questions and follow-up work

The following are intentionally not resolved here:

- Authoritative classification labels, examples, owners and permitted local/cloud processing locations.
- Whether each source type is referenced in place, copied, or both; which system is authoritative; what happens when source access is revoked.
- Retention/deletion for binaries, extracted text, chunks, excerpts, evidence metadata, knowledge, findings, embeddings, prompts, model outputs, workflow state, audit, telemetry and backups.
- SharePoint synchronization direction, source authority, conflict handling, stale-copy behavior, throttling, retry/reconciliation and operational monitoring.
- Supported file formats, upload limits, malware scanning/quarantine, archive handling, OCR policy and extraction-confidence thresholds.
- Membership freshness/revocation, resource-level authorization, audit coverage, audit-sink outage behavior and emergency access.
- Secret-manager capability, credential rotation, break-glass and provider outage procedures.
- Network egress, provider endpoint allowlists, environment separation, backup/restore ownership and incident response.
- Applicable organizational, contractual, privacy, legal and security requirements, including named reviewers and explicit sign-off criteria.

The detailed proposed lifecycle model and owner decisions are recorded in the [Evidence Source, Retention and Deletion Policy](evidence-source-retention-deletion-policy.md). Authorization enforcement, audit reliability, untrusted-document ingestion, prompt-injection isolation, secrets and hybrid processing controls are recorded in the [Authorization, Audit and Untrusted-Content Controls](authorization-audit-untrusted-content-controls.md). Source authority, source mode, numeric retention periods, audit failure semantics and provider-specific guarantees remain subject to owner/specialist approval.

## 9. Review and acceptance boundary

This document can be accepted as a **Phase 0 architecture inventory and trust-boundary baseline** when its coverage and consistency are reviewed. Such acceptance does not approve an organizational classification scheme, provider data processing, retention periods, legal basis, production security controls or implementation.

Those decisions require the accountable owners and specialists listed above. Any material change to accepted architectural decisions must follow the ADR approval process.

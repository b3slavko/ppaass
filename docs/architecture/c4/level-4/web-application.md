# C4 Level 4 — Web Application

**Status:** Proposed implementation-neutral design  
**L2 container:** Web Application (WEB)  
**L3 source:** [web-application.md](../level-3/web-application.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0003, ADR-0005

## Design boundary

This view decomposes the seven WEB components into logical UI modules, state boundaries and client contracts. It does not select a frontend state library, component framework, routing scheme or browser persistence mechanism. The browser is a presentation and intent-capture boundary; server-side application contracts remain authoritative. MVP scope is one analyst per analysis.

## Logical module view

```mermaid
flowchart TB
  Analyst --> Shell[WEB-01 Workspace Shell]
  Shell --> Conversation[WEB-02 Conversation Panel]
  Shell --> Host[WEB-03 Artifact View Host]
  Host --> Process[WEB-04 Process Model View]
  Host --> Findings[WEB-05 Findings and Quality View]
  Host --> Evidence[WEB-06 Evidence Viewer]
  Conversation --> Client[WEB-07 API Client]
  Process --> Client
  Findings --> Client
  Evidence --> Client
  Client --> API[Backend API]
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **WEB-01 Workspace Shell** | Composition root: workspace frame, project/session context header, navigation state, notification/status region. Input: authenticated workspace read model and user navigation intent. Output: selected artifact key and child-view context. | Loads authoritative workspace state through WEB-07; keeps only ephemeral selection/layout state locally. A project/session switch resets stale view state. It does not authorize or mutate workflow state. |
| **WEB-02 Conversation Panel** | Message timeline, composer, pending-send state, checkpoint/question renderer and response composer. Contract: submit analyst message or explicit checkpoint response; consume ordered conversation/checkpoint DTOs. | Submit → API Client → typed result → refresh timeline. Distinguishes agent suggestion, analyst statement, formal gate and confirmed fact. Retries use request correlation/idempotency metadata; no client-side claim that a command committed before server confirmation. |
| **WEB-03 Artifact View Host** | View registry keyed by stable artifact kind; active-view selector; lifecycle boundary for mounting/unmounting artifact views. Contract: `select(artifactKind, resourceRef)`. | Allows only registered view kinds; passes project-scoped references, not provider/storage identifiers. Switching views does not create duplicate domain state or imply approval. |
| **WEB-04 Process Model View** | Process/version summary, activity list/graph presentation, role/assignment renderer and draft/published status presentation. Contract: read process-version DTO; submit explicit process-edit commands only when exposed by an authorized use case. | Renders immutable version identity and status from server. Edits are commands with expected version; stale writes surface conflict rather than local overwrite. |
| **WEB-05 Findings and Quality View** | Finding list/detail, severity/status filters, assessment summary, rule-result table and analyst disposition controls. Contract: read findings/assessment; submit finding confirmation/rejection or remediation intent as explicit commands. | Visually separates LLM candidate findings, analyst-confirmed findings and deterministic rule outcomes. Model-only potential blockers are not rendered as formal blockers; mandatory-rule FAIL remains blocking regardless of finding rejection. |
| **WEB-06 Evidence Viewer** | Evidence reference resolver UI, source/version/location header, excerpt renderer and unavailable/unauthorized state. Contract: request an authorized evidence reference; render excerpt and provenance metadata. | Does not construct provider URLs or fetch object storage directly. Displays exact source version/location; unavailable or denied evidence is explicit and never silently replaced by a newer version. |
| **WEB-07 API Client** | Typed request functions, DTO validators, correlation/idempotency metadata, cancellation controller and transport-error mapper. Contract: stable application API operations over authenticated HTTPS/JSON. | Validates response shape before handing data to views; maps 401/403/404/409/validation/5xx to safe UI errors. No secrets, direct database access, LLM provider calls or durable business state in browser. |

## Key interaction — analyst submits a checkpoint response

```mermaid
sequenceDiagram
  actor Analyst
  participant Panel as WEB-02 Conversation Panel
  participant Client as WEB-07 API Client
  participant API as Backend API
  participant Runtime as Agent Runtime
  Analyst->>Panel: Submit explicit response
  Panel->>Client: checkpoint response + correlation
  Client->>API: authenticated command
  API->>Runtime: authorized response use case
  Runtime-->>API: accepted result / typed failure
  API-->>Client: authoritative response
  Client-->>Panel: validated DTO
  Panel->>Panel: refresh timeline and checkpoint state
```

## Cross-cutting constraints

- Treat all user, document and API text as untrusted display data; encode safely and never execute embedded markup/instructions.
- No sensitive source text or credentials in browser persistence by default.
- All approvals are explicit analyst intent and revalidated by the server.
- Accessibility, keyboard behavior and screen-reader semantics require implementation-time testing; this design makes no conformance claim.

## Deferred choices

Frontend framework/library versions, state-management approach, component library, route structure, streaming transport, cache policy, offline behavior and exact DTO schemas remain open for the implementation design. See [UX baseline](../../../ux/README.md).


## Contract records — B2 Web Application boundary

These records are **Draft** pending architecture review and project-owner acceptance. They reuse the [Shared Contract Vocabulary](../../contracts/shared-vocabulary.md), [AUTH contracts](authorization-project-policy.md) and [Backend API contracts](backend-api.md). The browser is an untrusted presentation/intent-capture boundary; authoritative state and authorization remain server-side.

### WEB-07 — API Client contract

- **Owner / L2 container:** Web Application (WEB).
- **Kind / depth:** M+E / D1. **Status:** Draft; [Issue #35](https://github.com/b3slavko/ppaass/issues/35).
- **L3 / L4:** [WEB L3](../level-3/web-application.md); this document.
- **Related ADRs / domain concepts:** ADR-0001, ADR-0005; application commands/queries, typed results and project-scoped read models.

**Responsibility and authority.** Sole browser-side transport boundary to Backend API. Serializes validated intents, attaches request metadata, validates response envelopes and maps transport failures. It does not own business rules, authorization, workflow state, durable data or model-provider access.

**Provided interface.** Query execution returns a validated typed read result; command execution returns an accepted result or typed failure; request cancellation is best-effort and does not imply server rollback. Consumers: WEB-01..06.

**Required interface.** Versioned Backend API operations through API-01/API-04; approved authenticated browser session mechanism; browser transport/cancellation primitives. No direct database, document-storage or LLM-provider interface.

**Data contract.** Requests carry typed operation input and applicable project/resource references, correlation/operation IDs, idempotency key and expected entity version. Actor identity and authorization claims are derived by the server from trusted authentication context, never accepted as authoritative client fields. Responses use discriminated success/failure envelopes and versioned DTO schemas. Unknown schema versions or invalid payloads fail closed.

**Preconditions/postconditions.** Validate required fields before sending. Server independently authenticates, authorizes scope and validates domain invariants. Success means only the server-reported outcome occurred. Timeout/connection loss after transmission means outcome may be unknown; reconcile through authoritative query or retry with the same idempotency key.

**Errors.** Preserve stable categories: authentication/access denied, not found, validation, conflict, policy failure, dependency unavailable and terminal dependency failure. Distinguish unknown outcome from explicit rejection. Never blindly retry non-idempotent commands or expose provider internals.

**Security/privacy.** Use approved authenticated transport and implementation-selected CSRF protections. Do not store credentials or sensitive evidence in browser storage by default. Redact secrets and payloads from telemetry; render responses as data, not executable markup.

**Reliability/versioning/observability.** Support correlation, client timeout, cancellation and idempotency propagation. Retry policy remains implementation-owned. Breaking API/DTO changes require coordinated contract versioning. Record operation, correlation, duration and safe outcome category; never log tokens or source content.

**Example and verification.** A transmitted command times out: show outcome unknown and reconcile with the original idempotency key. Verify forged actor identifiers cannot alter server authorization.

### WEB-01 — Workspace Shell contract

- **Owner:** WEB. **Kind / depth:** I / D2. **Status:** Draft; [Issue #35](https://github.com/b3slavko/ppaass/issues/35).
- **L3 / L4:** [WEB L3](../level-3/web-application.md); this document. **Related:** ADR-0001, ADR-0003; Project, AnalysisSession and workspace read models.

**Responsibility.** Compose analyst workspace, project/session context, navigation and notifications. Owns ephemeral presentation state only, not project access or analysis lifecycle.

**Provided interface.** Render workspace from server read model; select an artifact through WEB-03; switch project by requesting a newly authorized workspace context through WEB-07.

**Required data.** Authenticated workspace/project/session DTOs through WEB-07; stable artifact keys and project-scoped references. Server identity/version remains authoritative.

**Invariants and failures.** Project/session switch invalidates scoped child-view state. Loading, empty, unavailable and denied states are distinct. Never infer access from a previously selected ID or retain stale project content as current.

**Security/reliability/observability.** No domain side effects; navigation is repeatable. Correlate workspace loads and avoid telemetry with project content or personal data.

**Example.** Switching from project A to B must not display A's evidence under B's header; reset or reload all scoped child state.

### WEB-02 — Conversation Panel contract

- **Owner:** WEB. **Kind / depth:** I / D2. **Status:** Draft; [Issue #35](https://github.com/b3slavko/ppaass/issues/35).
- **L3 / L4:** [WEB L3](../level-3/web-application.md); this document. **Related:** ADR-0002, ADR-0003, ADR-0005; AnalysisSession, analyst intent, ProcessFinding and KnowledgeItem candidates.

**Responsibility.** Present timeline and capture explicit analyst messages/checkpoint responses. No direct LLM calls and no local workflow authority.

**Provided interface.** Submit analyst message or checkpoint response through WEB-07 with session/checkpoint reference and expected session version; render server-provided ordered timeline and checkpoint state.

**Required data.** Versioned conversation/checkpoint DTOs, typed command outcomes, speaker/origin, candidate/confirmed/formal status and provenance where applicable. Client IDs aid deduplication but do not establish domain identity.

**Invariants and failures.** Do not show a message as committed before server acceptance. Conflict requires refresh/reconciliation. Timeout means outcome unknown. Preserve drafts on failure. Render all user/document/model text as inert escaped content.

**Security/reliability/observability.** Server reauthorizes every submission. Preserve server ordering; do not infer global order from client timestamps. Correlate requests without logging message bodies.

**Example.** On stale session version, retain the draft, refresh authoritative state and require explicit resubmission.

### WEB-03 — Artifact View Host contract

- **Owner:** WEB. **Kind / depth:** I / D2. **Status:** Draft; [Issue #35](https://github.com/b3slavko/ppaass/issues/35).
- **L3 / L4:** [WEB L3](../level-3/web-application.md); this document. **Related:** ADR-0001; ProcessVersion, QualityAssessment, EvidenceReference.

**Responsibility.** Manage allowlisted artifact-view registry, selection and mount/unmount lifecycle. Owns view selection only, not artifact data or business lifecycle.

**Provided interface.** Register a local view descriptor; select a registered artifact kind with typed project-scoped resource reference; release a view instance and its local resources.

**Required data.** Child views consume data through WEB-07. Descriptors identify stable artifact kinds; provider/storage IDs are not public view references.

**Invariants and failures.** Unknown kinds are rejected. Switching views does not duplicate authoritative state or imply approval. Project change invalidates all scoped views. Visibility is not authorization; child views handle denied/stale results.

**Security/reliability/observability.** Never load executable modules from API data. Selection is repeatable and presentation-only. Release subscriptions on unmount and record safe lifecycle diagnostics.

**Example.** Unknown artifact kind produces an unsupported-view state and never fetches an arbitrary URL/module.

### WEB-04 — Process Model View contract

- **Owner:** WEB. **Kind / depth:** I / D2. **Status:** Draft; [Issue #35](https://github.com/b3slavko/ppaass/issues/35).
- **L3 / L4:** [WEB L3](../level-3/web-application.md); this document. **Related:** ADR-0001, ADR-0004; Process, ProcessVersion, Activity, ProcessRole, ResponsibilityAssignment.

**Responsibility.** Present server-owned process/version read models and capture explicit edits to an editable draft when the use case permits. No local persistence or authoritative domain validation.

**Provided interface.** Load a version-pinned process read model; submit explicit edit command with expected entity version; render activities, roles, assignments and lifecycle state.

**Required data.** Process identity, immutable business version, entity concurrency version, lifecycle status and structured process elements. Business and entity versions must not be conflated.

**Invariants and failures.** Published versions are immutable. Edit controls require server-provided capability but do not confer authorization. Conflict reloads authoritative state and preserves unsaved user draft for reconciliation. API/AUTH enforces scope before returning data.

**Security/reliability/observability.** Queries are repeatable/version-pinned. Mutations are explicit commands; retries reuse idempotency key. Telemetry excludes process content.

**Example.** Edit based on entity version N receives Conflict; refresh and preserve the draft rather than overwriting.

### WEB-05 — Findings and Quality View contract

- **Owner:** WEB. **Kind / depth:** I / D2. **Status:** Draft; [Issue #35](https://github.com/b3slavko/ppaass/issues/35).
- **L3 / L4:** [WEB L3](../level-3/web-application.md); this document. **Related:** ADR-0002, ADR-0003, ADR-0005; ProcessFinding, QualityAssessment, QualityResult and analyst disposition.

**Responsibility.** Present findings/assessments with distinct authority semantics and capture analyst disposition. Does not calculate formal outcomes or determine gate state.

**Provided interface.** Load findings and assessment through WEB-07; submit explicit finding disposition with expected version and rationale; render separated quality projection.

**Required data.** Preserve separate LLM candidate findings, analyst-confirmed/rejected dispositions (actor/time/rationale), and deterministic rule results (rule-set version plus PASS/FAIL/NOT_APPLICABLE/INSUFFICIENT_EVIDENCE). Never collapse into one score/boolean.

**Invariants and failures.** Model-only potential blocker is not a formal blocker. Mandatory deterministic FAIL remains blocking under ADR-0002 and cannot be cleared by rejecting an LLM finding. INSUFFICIENT_EVIDENCE is never PASS. Disposition controls require server capability and server reauthorization.

**Security/reliability/observability.** Assessment is pinned to exact process/rule-set versions; prior immutable assessments remain visible. Telemetry records safe category/status counts, not finding text or source content.

**Example.** Rejecting an LLM candidate does not change an independent mandatory-rule FAIL or its gate effect.

### WEB-06 — Evidence Viewer contract

- **Owner:** WEB. **Kind / depth:** I / D2. **Status:** Draft; [Issue #35](https://github.com/b3slavko/ppaass/issues/35).
- **L3 / L4:** [WEB L3](../level-3/web-application.md); this document. **Related:** ADR-0003, ADR-0004; EvidenceReference, SourceProvenance, DocumentId and source version.

**Responsibility.** Present authorized evidence excerpts and provenance for analyst review. Does not resolve provider paths, access storage directly or substitute a different source/version.

**Provided interface.** Request an authorized evidence projection through WEB-07 for a typed EvidenceReference and expected source version; render excerpt and provenance; show safe unavailable state.

**Required data.** Provider-neutral reference, exact source/document version or fingerprint, source location, provenance/origin and availability state. Binary/excerpt content is returned only after server authorization and evidence resolution.

**Invariants and failures.** Never construct provider URLs or fetch SharePoint/local/S3 resources in browser. Distinguish unavailable, stale, denied and not-found without cross-project existence leaks. Never silently fall forward to latest version. Render excerpts as inert text.

**Security/reliability/observability.** Read-only and repeatable for a fixed source version. Correlate resolution requests; do not log excerpts or sensitive source content.

**Example.** If requested source version is unavailable, show unavailable state and preserve the reference; do not silently display latest version.

### B2 open decisions

Exact API operation names/paths/wire schemas and HTTP mapping; authentication/session and CSRF mechanism; streaming versus polling and server cancellation semantics; client cache/offline/draft retention; and concrete timeout/retry values remain implementation/security decisions. Accessibility and assistive-technology conformance require implementation-time tests; this design makes no conformance claim.

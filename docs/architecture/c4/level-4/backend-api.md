# C4 Level 4 — Backend API

**Status:** Proposed implementation-neutral design  
**L2 container:** Backend API (API)  
**L3 source:** [backend-api.md](../level-3/backend-api.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0003, ADR-0004, ADR-0005

## Design boundary

The API is the transport/application boundary. It authenticates requests, establishes trusted request context, validates transport contracts and delegates to owning application modules. It does not own domain invariants, persistence internals, workflow decisions or provider integrations.

## Logical module view

```mermaid
flowchart LR
  WEB[Web Application] --> Router[API-01 Router]
  Router --> Integrity[API-06 Integrity Handler]
  Router --> Authn[API-02 Authentication Adapter]
  Authn --> Context[API-03 Request Context Resolver]
  Context --> Policy[Authorization module]
  Router --> Mapper[API-05 Contract and DTO Mapper]
  Mapper --> Facade[API-04 Application Use-case Facade]
  Facade --> Runtime[Agent Runtime]
  Facade --> Docs[Document Service]
  Facade --> Other[Owning application modules]
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **API-01 API Router** | Route table grouped by application capability; middleware chain; version/content-type/request-size policy. Contract: HTTP request → typed transport operation. | Assigns/propagates correlation ID and dispatches only after boundary checks. No business rules or direct repository calls in handlers. Unknown routes/methods return stable errors. |
| **API-02 Authentication Adapter** | Protocol adapter, token/assertion verifier, identity-claim extractor and key/issuer configuration port. Contract: credential → trusted external principal or authentication failure. | Verifies issuer, audience, signature, expiry and protocol-specific constraints. Maps no authorization decision; invalid credentials fail closed. Protocol and library are deployment choices. |
| **API-03 Request Context Resolver** | Actor-context factory, project/resource reference resolver and correlation-context carrier. Contract: authenticated principal + request target → immutable request context. | Never trusts a caller-supplied project ID as permission. Resolves resource ownership and asks AUTH for policy context before dispatch. Context carries actor, project, action, correlation and causation metadata. |
| **API-04 Application Use-case Facade** | Thin command/query dispatcher, owning-module ports and transaction boundary coordinator. Contract: typed application command/query → typed result/failure. | Routes workflow to Agent Runtime, documents to Document Service and other operations to their owning modules. Does not become a second domain model; commits only through module-owned application services. |
| **API-05 Contract and DTO Mapper** | Request schema validators, DTO↔application-contract mappers and response projection validators. Contract: transport DTO ↔ stable application contract. | Rejects malformed/oversized semantic shapes before dispatch; domain invariants remain in domain/application services. Provider-specific objects and persistence entities never cross the boundary. |
| **API-06 Request Integrity Handler** | Idempotency-key interpreter, request correlation, safe error mapper, request-size guard and structured logging filter. Contract: request metadata → integrity context; typed failures → stable HTTP response. | Idempotency is enforced by the owning use case for mutating operations. Redacts tokens/secrets and unnecessary excerpts. Avoids leaking cross-project resource existence or internal storage/provider details. |

## Key interaction — authorized application command

```mermaid
sequenceDiagram
  participant Router as API-01
  participant Authn as API-02
  participant Context as API-03
  participant Policy as AUTH
  participant Mapper as API-05
  participant Facade as API-04
  Router->>Authn: verify credential
  Authn-->>Router: trusted principal
  Router->>Context: resolve target and correlation
  Context->>Policy: authorize actor/project/action/resource
  Policy-->>Context: allow/deny + reason
  Context-->>Router: trusted request context
  Router->>Mapper: validate and map request
  Mapper-->>Router: typed application input
  Router->>Facade: invoke owning use case
  Facade-->>Router: typed result/failure
```

## Data and trust boundaries

- Authentication and authorization are distinct; authorization is checked before revealing or mutating project data.
- Every module call carries actor/project scope and correlation metadata.
- Database and object-storage access remain behind owning modules.
- Logs are security-filtered and never contain bearer credentials or full sensitive document payloads.

## Deferred choices

Exact routes/DTOs, authentication protocol and library, transaction orchestration, read-model composition, API versioning and rate limits require implementation/security review. Rate limiting is distinct from AI usage/cost quotas.


## Contract records — B1 API boundary

These records are **Draft** until architecture review and project-owner acceptance. Shared terms and failure semantics are defined in the [Shared Contract Vocabulary](../../contracts/shared-vocabulary.md). The API is a transport/application boundary, not a business-authority or persistence module.

### API-01 — API Router contract

- **Owner / L2 container:** Backend API (API).
- **Kind / depth:** E / D1.
- **Status:** Draft.
- **L3 / L4:** [API L3](../level-3/backend-api.md); this document.
- **Related ADRs / domain concepts:** ADR-0001; command/query, contract version, correlation.

#### Responsibility and authority
Own the inbound HTTP transport boundary: route/method/content negotiation, transport-level request limits and dispatch to the API pipeline. It does not authenticate by itself, authorize resources, implement business rules or access repositories.

#### Provided interface
- Inbound HTTPS/JSON route surface grouped by application capability and API contract version.
- Maps a valid transport request to one typed transport operation for API-05/API-04 processing.
- Caller: WEB-07 or another explicitly permitted client.
- Exact paths, route names, status codes and versioning strategy remain open.

#### Required interfaces
- API-06 request-integrity processing.
- API-02 authentication for protected routes.
- API-05 transport schema mapping and API-04 application dispatch.
- HTTP server/runtime supplied by the deployment platform.

#### Data contract
Requests carry a versioned transport representation and correlation metadata. Responses use stable success/error envelopes mapped from typed application outcomes. Transport DTOs are not domain entities.

#### Preconditions and postconditions
Enforce supported methods/content types and request-size limits before dispatch. Unknown route/method and malformed transport requests produce stable errors. No request reaches a protected use case without authentication and authorization checks.

#### Errors and failure semantics
Malformed transport → ValidationFailed; unsupported route/method → stable client error; auth failures remain distinct from AccessDenied; downstream typed failures are mapped without leaking provider internals or cross-project existence.

#### Security and privacy
TLS termination/trust configuration belongs to deployment. Enforce request-size/content-type constraints; never log credentials or sensitive bodies. CORS/CSRF policy depends on deployment topology and remains open.

#### Reliability and observability
Propagate correlation ID; apply platform request deadlines and cancellation where supported. Router retries MUST NOT duplicate non-idempotent commands. Record route-level latency/error telemetry without payload leakage.

#### Configuration and lifecycle
API version policy, route deprecation and supported media types are versioned configuration. No microservice boundary is implied.

#### Examples and verification
- Success: valid supported request is routed to its typed operation.
- Failure: unsupported method is rejected before application dispatch.
- Verify no protected route dispatches when authentication/context establishment fails.

### API-02 — Authentication Adapter contract

- **Owner / L2 container:** API.
- **Kind / depth:** E / D1.
- **Status:** Draft.
- **L3 / L4:** [API L3](../level-3/backend-api.md); this document.
- **Related ADRs / domain concepts:** ADR-0001; Actor, trusted principal.

#### Responsibility and authority
Integrate with the configured external Identity Provider and validate presented credentials/assertions to produce a verified external principal. It authenticates; it does not decide project/resource authorization.

#### Provided interface
- `authenticate(credential, requestSecurityContext)` → verified `ExternalPrincipal` or authentication failure.
- External adapter operation; no domain state mutation.
- Caller: API-01 pipeline/API-03.
- Successful output includes verified issuer/subject and verifier context sufficient for AUTH-01 mapping.

#### Required interfaces
- Configured Identity Provider metadata/key/certificate discovery or equivalent trust material.
- Secret/configuration provider for trusted issuer/audience/protocol settings.
- Protocol-specific verifier implementation encapsulated by this adapter.

#### Data contract
Input credential is sensitive and transient. Output contains only verified principal claims required for identity mapping; raw token/assertion MUST NOT cross into ordinary application contracts or logs.

#### Preconditions and postconditions
Validate issuer, audience, signature/integrity, expiry and protocol-specific constraints. No partially verified principal may be returned. Authorization remains a separate AUTH call.

#### Errors and failure semantics
Invalid/expired/untrusted credential → AccessDenied/authentication failure with safe reason code. Identity Provider outage → DependencyUnavailable; terminal protocol/trust configuration failure → DependencyFailure. Do not turn provider failure into anonymous allow.

#### Security and privacy
Strict trust configuration, key rotation, credential minimization and secret redaction. Avoid detailed errors that help credential enumeration. Provider-specific tokens remain inside adapter boundary.

#### Reliability and observability
Bound external verification latency by configured timeout. Retry only safe metadata/key retrieval operations; do not retry arbitrary credential validation without a policy. Record issuer-level availability and verification outcomes without token content.

#### Configuration and lifecycle
Protocol, issuer/audience, key refresh and trust rotation are deployment/security decisions. OIDC is shown in L3 as a likely protocol but exact protocol/library remains open.

#### Examples and verification
- Success: valid credential from configured issuer returns verified principal.
- Failure: expired or wrong-audience credential is rejected; no ActorContext is created.
- Verify that an Identity Provider outage fails closed.

### API-03 — Request Context Resolver contract

- **Owner / L2 container:** API.
- **Kind / depth:** I / D2.
- **Status:** Draft.
- **L3 / L4:** [API L3](../level-3/backend-api.md); this document.
- **Related ADRs / domain concepts:** ADR-0001; Actor, Project, resource scope, correlation.

#### Responsibility and authority
Build an immutable trusted request context from an authenticated principal and validated request target. It coordinates identity mapping, project/resource resolution and authorization context; it does not make authorization decisions itself.

#### Provided interface
- `resolveRequestContext(verifiedPrincipal, target, action, requestMetadata)` → trusted ActorContext, project/resource scope and correlation/causation metadata, or typed failure.
- Internal query/orchestration seam; no domain mutation.

#### Required interfaces
- AUTH-01 actor mapping.
- AUTH-03 authorization decision and AUTH-04 scope validation through the AUTH module boundary.
- Provider-neutral resource/project reference resolution from owning modules.
- API-06 integrity/correlation metadata.

#### Data, invariants and failures
Caller-supplied ProjectId is only a target reference. Context is trusted only after actor mapping and authorization/scope checks succeed. Missing or ambiguous project/resource context fails closed. Do not return context that contains a partially authorized scope.

#### Security and reliability
Never trust actor/project/resource claims from request bodies without verification. Context is immutable for one operation. Re-resolution is required for a new operation or materially changed resource set. Correlate failures without logging sensitive request content.

#### Open points
The exact split between API-03 orchestration and AUTH module resolution is implementation-neutral; ownership of resource lookup remains with the resource-owning module.

### API-04 — Application Use-case Facade contract

- **Owner / L2 container:** Backend API.
- **Kind / depth:** M / D1.
- **Status:** Draft.
- **L3 / L4:** [API L3](../level-3/backend-api.md); this document.
- **Related ADRs / domain concepts:** ADR-0001, ADR-0002, ADR-0003, ADR-0004, ADR-0005; application commands/queries and owning modules.

#### Responsibility and authority
Dispatch validated application commands/queries to the module that owns the requested capability and coordinate the API-facing use-case boundary. It does not own domain rules, workflow state, authorization policy, persistence internals or AI/provider decisions.

#### Provided interface
- `execute(command, trustedContext)` and `query(query, trustedContext)` → typed application result/failure.
- Module-facing application boundary; command operations may have side effects, queries do not.
- Caller: API-05/API-01 after authentication and authorization.
- Result preserves stable resource references, relevant versions and typed failure category.

#### Required interfaces
- Explicit application contracts of Agent Runtime, Document Service, Authorization and other owning modules.
- Transaction coordination only where a use case legitimately spans owned module operations; no direct access to private repositories or persistence schemas.

#### Data contract
Inputs are canonical application commands/queries plus trusted Actor/Project/resource context from API-03. Transport DTOs and provider payloads MUST NOT cross this interface. Outputs are application result models, not mutable aggregate internals.

#### Preconditions and authorization
The trusted context must be complete and authorization must have been checked for the exact operation/resource scope. The facade MUST NOT treat caller-supplied identifiers as authorization or reauthorize based on untrusted metadata.

#### Postconditions and invariants
Each operation is executed by its authoritative owning module. No domain state is mutated directly by the facade. Cross-module coordination does not imply distributed transactions or separate deployments.

#### Errors and failure semantics
Preserve typed ValidationFailed, AccessDenied, NotFound, Conflict, PolicyNotSatisfied, InsufficientEvidence, DependencyUnavailable, DependencyFailure and InvariantViolation outcomes. Partial completion across multiple owning modules must be explicit; no synthetic all-success response if a required step failed.

#### Security and privacy
Propagate trusted actor/project scope; do not bypass module authorization checks. Minimize data returned to the transport layer and avoid exposing internal provider/persistence errors.

#### Reliability and concurrency
Propagate idempotency key and expected versions to the owning command. The owner enforces durable idempotency and optimistic concurrency. Facade-level retries are prohibited for non-idempotent commands unless the owner contract explicitly allows them.

#### Events and observability
Propagate correlation/causation metadata and record use-case outcome/latency. Domain events are emitted by owning modules, not fabricated by the facade.

#### Configuration and lifecycle
Module interface versions evolve under ADR-0001 modularity constraints. In-process calls are acceptable; transport is not prescribed.

#### Examples and verification
- Success: authorized process-analysis command is dispatched to Agent Runtime and returns its typed result.
- Failure: stale expected version from an owning module is returned as Conflict, not retried blindly.
- Verify the facade has no direct dependency on private module repositories.

### API-05 — Contract and DTO Mapper contract

- **Owner / L2 container:** API.
- **Kind / depth:** I / D2.
- **Status:** Draft.
- **L3 / L4:** [API L3](../level-3/backend-api.md); this document.
- **Related ADRs / domain concepts:** ADR-0001; application contracts and transport schemas.

#### Responsibility and authority
Validate transport representation and map it to/from stable application contracts. It owns transport shape/compatibility only; domain invariants and business meaning remain with owning application/domain modules.

#### Provided interface
- `toApplicationContract(transportDto, operationVersion)` → typed application input.
- `toTransportResponse(applicationResult, operationVersion)` → versioned response representation.
- Pure mapping/validation seam; no persistence or business side effects.

#### Required interfaces
- Versioned transport schema definitions.
- Canonical application/domain contract definitions owned outside API.

#### Data, invariants and failures
Reject malformed, oversized or structurally invalid transport values. Preserve typed identifiers, versions and provenance without translating them into provider-specific fields. Unknown fields/compatibility behavior must follow an explicit version policy.

#### Security and reliability
Do not map caller-provided identity claims into trusted ActorContext. Redact sensitive fields from validation errors. Mapping is deterministic and safe to repeat.

#### Open points
Exact serialization library, DTO names, schema language and unknown-field compatibility policy remain implementation decisions.

### API-06 — Request Integrity Handler contract

- **Owner / L2 container:** API.
- **Kind / depth:** I / D2.
- **Status:** Draft.
- **L3 / L4:** [API L3](../level-3/backend-api.md); this document.
- **Related ADRs / domain concepts:** ADR-0001; operation metadata, idempotency, correlation.

#### Responsibility and authority
Normalize and validate request-integrity metadata: correlation, idempotency key, expected version, request size and safe logging context. It does not own durable business idempotency or decide whether a command may execute.

#### Provided interface
- `establishIntegrityContext(requestMetadata)` → normalized integrity context or typed validation failure.
- `mapFailureToTransport(typedFailure)` → safe transport error representation.
- Internal D2 seam; the mapping operation is pure, metadata normalization has no business side effect.

#### Required interfaces
- Trusted correlation context from API-01/runtime.
- Owning application contracts receive idempotency and expected-version metadata through API-04.

#### Data, invariants and failures
Validate metadata format and request limits. Correlation IDs are trace identifiers, not credentials. Idempotency keys identify retry intent but do not themselves guarantee deduplication. Reuse of a key with different payload is rejected by the owning use case as Conflict.

#### Security, reliability and observability
Never log credentials, secrets or unnecessary source excerpts. Ensure safe error mapping does not expose cross-project resource existence or provider internals. Do not automatically retry commands. Propagate cancellation/deadline metadata where supported.

#### Open points
Key format/retention, request-size limits, HTTP error mapping and rate/abuse controls remain deployment/implementation/security decisions; AI token/cost quotas are not introduced by this contract.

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

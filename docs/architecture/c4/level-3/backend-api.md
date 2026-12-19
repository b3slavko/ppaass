# C4 Level 3 — Backend API

**Status:** Proposed target design  
**Container:** Backend API (API)  
**Related:** ADR-0001, ADR-0003, ADR-0004, ADR-0005; [domain model](../../../domain/README.md)

## Purpose and boundary

Backend API is the authenticated application boundary for browser and permitted integration requests. It resolves caller context, authorizes project-scoped operations, validates transport contracts and delegates business use cases to internal modules. Domain invariants remain in domain/application services, not HTTP handlers.

## Component diagram

```plantuml
@startuml PAC_BackendAPI_L3
title Process Analysis Coach — Level 3: Backend API
left to right direction
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam shadowing false
actor "Web Application" as web
rectangle "Identity Provider" as idp
rectangle "Authorization and Project Policy" as auth
package "Backend API" {
 component "API Router" as router
 component "Authentication Adapter" as identity
 component "Request Context Resolver" as context
 component "Application Use-case Facade" as facade
 component "Contract and DTO Mapper" as mapper
 component "Request Integrity Handler" as integrity
}
rectangle "Agent Runtime" as agent
rectangle "Document Service" as docs
database "PostgreSQL" as db
web --> router : HTTPS / JSON
router --> integrity
router --> identity
identity --> idp : OIDC / configured protocol
identity --> context
context --> auth : resolve / authorize context
router --> mapper
mapper --> facade
facade --> agent : workflow use cases
facade --> docs : document use cases
facade --> auth : policy checks
facade --> db : application reads/writes via owned ports
@enduml
```

## Components

| ID | Component | Responsibility and owned concerns |
|---|---|---|
| API-01 | API Router | Defines versioned HTTP routes, methods, content types and transport-level request limits. |
| API-02 | Authentication Adapter | Validates identity-provider tokens/assertions and maps external identity claims to a stable actor context. |
| API-03 | Request Context Resolver | Establishes actor, project, correlation and request context; never trusts a caller-supplied project ID as proof of access. |
| API-04 | Application Use-case Facade | Invokes application commands/queries and coordinates module contracts without owning domain rules. |
| API-05 | Contract and DTO Mapper | Validates request/response schemas and maps transport DTOs to application contracts. |
| API-06 | Request Integrity Handler | Applies idempotency where needed, request-size limits, correlation IDs, stable error mapping and safe logging. |

## Interfaces and dependencies

- WEB-07 calls API-01 over HTTPS/JSON.
- API-02 integrates with the configured Identity Provider using the selected authentication protocol.
- API-03 and API-04 call Authorization and Project Policy at relevant operation boundaries.
- API-04 delegates workflow operations to Agent Runtime and document operations to Document Service; other domain use cases are routed through their owning application modules.
- API-05 owns transport mapping only; it must not become a second domain model.
- API-06 provides correlation/idempotency metadata to application services. Durable idempotency semantics are enforced by the relevant application operation.
- API does not expose direct database or object-storage access to the browser.

## Data and trust boundaries

- Authentication establishes identity; authorization separately establishes permission for a project/resource/action.
- All project-scoped reads and writes must be authorized before returning data or performing side effects.
- Validate request shape and size before application dispatch; validate domain invariants inside domain/application layers.
- Error responses must not reveal cross-project existence or internal provider/storage details.
- Logs must avoid tokens, secrets, unnecessary source excerpts and sensitive payloads.

## Key interaction flows

1. Receive request and assign/propagate correlation ID.
2. Authenticate caller and resolve stable actor context.
3. Resolve target project/resource and authorize the requested action.
4. Validate transport DTO and idempotency metadata.
5. Dispatch the use case through an explicit application contract.
6. Map typed result/failure to a stable HTTP response and emit safe telemetry.

## Open design points

- Exact authentication protocol, token validation library and endpoint versioning policy remain deployment/security decisions.
- Read-model/query composition and transaction boundaries are refined alongside domain persistence design.
- API rate limiting and abuse controls require operational sizing; they are not AI cost/token quotas.

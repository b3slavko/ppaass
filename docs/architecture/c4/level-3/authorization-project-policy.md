# C4 Level 3 — Authorization and Project Policy

**Status:** Proposed target design  
**Container:** Authorization and Project Policy (AUTH)  
**Related:** ADR-0001, ADR-0003, ADR-0004; [domain model](../../../domain/README.md)

## Purpose and boundary

This module makes authoritative access and project-policy decisions for application operations. It separates authentication (who is calling) from authorization (what that actor may do to a project resource). The MVP has one analyst per analysis; it does not introduce separate in-app SME/process-owner approver roles.

## Component diagram

```plantuml
@startuml PAC_Authorization_L3
title Process Analysis Coach — Level 3: Authorization and Project Policy
left to right direction
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam shadowing false
rectangle "Backend API" as api
rectangle "Agent Runtime" as agent
rectangle "Document Service" as docs
package "Authorization and Project Policy" {
 component "Identity Claims Mapper" as claims
 component "Project Membership Resolver" as membership
 component "Authorization Policy Evaluator" as policy
 component "Resource Scope Guard" as scope
 component "Authorization Audit Publisher" as audit
}
database "PostgreSQL" as db
api --> claims : authenticated claims
agent --> policy : actor / project / action
docs --> policy : actor / project / document action
claims --> membership
membership --> db : project membership / ownership
membership --> policy : resolved project context
policy --> scope : decision + resource scope
scope --> audit : decision metadata
policy --> api : allow / deny
policy --> agent : allow / deny
policy --> docs : allow / deny
audit --> db : append audit event
@enduml
```

## Components

| ID | Component | Responsibility and owned concerns |
|---|---|---|
| AUTH-01 | Identity Claims Mapper | Converts authenticated external claims into stable internal actor identifiers and trusted attributes. |
| AUTH-02 | Project Membership Resolver | Resolves project ownership/membership and relevant project-scoped relationship data. |
| AUTH-03 | Authorization Policy Evaluator | Evaluates actor, action, resource and project context against explicit policy. |
| AUTH-04 | Resource Scope Guard | Enforces project/resource consistency and prevents cross-project references or confused-deputy access. |
| AUTH-05 | Authorization Audit Publisher | Records material allow/deny and policy outcomes with correlation and rationale codes, avoiding secret or unnecessary payload capture. |

## Interfaces and dependencies

- Backend API supplies authenticated actor context and requested action.
- Agent Runtime invokes policy checks before tool execution and other protected operations.
- Document Service invokes policy checks before document metadata, content or version access.
- AUTH-02 reads authoritative project membership/ownership data from PostgreSQL through its persistence port.
- AUTH-03 returns an explicit decision (allow/deny plus reason code and applicable constraints); callers must fail closed on errors or missing context.
- AUTH-05 records audit events; it does not grant permissions.

## Data and trust boundaries

- Caller-provided IDs, labels and model-generated tool requests are untrusted.
- Project identity must be resolved and authorized before reading data, resolving evidence or revealing resource existence.
- Authorization must be enforced at application boundaries and rechecked for retrieved content; storage ACLs are defense in depth, not the policy authority.
- No implicit access is granted because a user knows a UUID, document path or object identifier.
- The MVP policy model must not invent separate in-app SME/owner approver roles; analyst decisions are bound to the authenticated analyst identity.

## Key interaction flows

1. Receive authenticated actor context and requested project/resource/action.
2. Resolve project membership and resource ownership.
3. Evaluate the policy and verify all referenced resources share the authorized project scope.
4. Return allow/deny with a stable reason code.
5. Persist a material authorization audit event and correlation reference.

## Open design points

- Enterprise group synchronization and delegated administration are deferred until required by deployment.
- Exact role vocabulary and policy administration UX remain to be decided; keep the MVP policy minimal and explicit.
- Retention and review policy for authorization audit events requires security/data-owner input.

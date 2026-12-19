# C4 Level 4 — Authorization and Project Policy

**Status:** Proposed implementation-neutral design  
**L2 container:** Authorization and Project Policy (AUTH)  
**L3 source:** [authorization-project-policy.md](../level-3/authorization-project-policy.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0003, ADR-0004

## Design boundary

AUTH is the authoritative policy module for actor/project/resource/action decisions. Identity claims establish who is calling; this module determines what the actor may do. The MVP has one analyst per analysis and does not introduce separate in-app SME/process-owner approver roles.

## Logical module view

```mermaid
flowchart LR
  Claims[AUTH-01 Claims Mapper] --> Membership[AUTH-02 Membership Resolver]
  Membership --> Policy[AUTH-03 Policy Evaluator]
  Policy --> Scope[AUTH-04 Resource Scope Guard]
  Scope --> Audit[AUTH-05 Audit Publisher]
  Policy --> Callers[API / Agent Runtime / Document Service]
  Membership --> Store[(Project membership repository)]
  Audit --> Events[(Audit event port)]
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **AUTH-01 Identity Claims Mapper** | External-principal adapter, claim allowlist, stable actor-ID resolver and trusted-attribute mapper. Contract: verified principal → internal ActorContext. | Only consumes claims already cryptographically verified by API authentication. Display names/email are descriptive; they are not authorization keys. Missing/ambiguous stable identity fails closed. |
| **AUTH-02 Project Membership Resolver** | Project ownership/membership query port, membership snapshot mapper and cache policy boundary (cache optional). Contract: actor + project → membership facts/version. | Reads authoritative membership data through PostgreSQL-backed repository. Does not infer membership from document IDs, URLs or model context. Cache invalidation/TTL remains open; stale membership must not widen access. |
| **AUTH-03 Authorization Policy Evaluator** | Policy input normalizer, minimal policy rules and decision composer. Contract: actor, action, resource, project and membership facts → allow/deny + reason code + constraints. | Deny-by-default; missing context, policy errors or ambiguous ownership deny. Keeps authentication separate from authorization and does not encode workflow approval semantics. |
| **AUTH-04 Resource Scope Guard** | Resource-to-project resolver, reference consistency checker and cross-project guard. Contract: decision + referenced resources → scope validation result. | All referenced resources must resolve to the authorized project. Checks before metadata/content/evidence retrieval to prevent existence leaks and confused-deputy access. |
| **AUTH-05 Authorization Audit Publisher** | Audit-event mapper, append-only audit port and correlation enricher. Contract: material policy decision → safe audit event. | Records actor, project, action, decision, reason code, resource reference and correlation; excludes secrets and unnecessary content. Audit failure handling/availability policy must be explicit before implementation. |

## Key interaction — project-scoped document read

```mermaid
sequenceDiagram
  participant Caller
  participant Claims as AUTH-01
  participant Membership as AUTH-02
  participant Policy as AUTH-03
  participant Scope as AUTH-04
  participant Audit as AUTH-05
  Caller->>Claims: trusted actor context
  Claims->>Membership: actor + project
  Membership-->>Policy: membership facts
  Policy->>Scope: provisional decision + resource refs
  Scope-->>Policy: scope valid / denied
  Policy->>Audit: decision metadata
  Policy-->>Caller: allow/deny + reason
```

## Data and trust boundaries

- Caller IDs and model-generated tool requests are untrusted; only verified identity context is trusted.
- Project identity is resolved and authorized before reading data, evidence or revealing resource existence.
- Storage ACLs are defense in depth, not the policy authority.
- Analyst authority in MVP is not expanded into additional in-app roles.

## Deferred choices

Role vocabulary, enterprise group synchronization, delegated administration, policy administration UX, cache invalidation and audit retention/review require security/data-owner input. No external identity-directory integration is assumed.

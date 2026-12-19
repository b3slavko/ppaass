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


## Contract records — B1 identity and authorization boundary

These records are **Draft** until architecture review and project-owner acceptance. Shared terms and failure semantics are defined in the [Shared Contract Vocabulary](../../contracts/shared-vocabulary.md). No record below implies a separate deployment unit.

### AUTH-01 — Identity Claims Mapper contract

- **Owner / L2 container:** Authorization and Project Policy (AUTH).
- **Kind / depth:** E / D1.
- **Status:** Draft.
- **L3 / L4:** [AUTH L3](../level-3/authorization-project-policy.md); this document.
- **Related ADRs / domain concepts:** ADR-0001, ADR-0003; Actor, trusted context.

#### Responsibility and authority
Translate an already verified external principal into a stable internal actor reference and allowlisted trusted attributes. AUTH-01 does not verify credentials, grant project access, infer membership or make authorization decisions.

#### Provided interface
- `mapVerifiedPrincipal(principal)` — input: verified principal produced by API-02 or another explicitly trusted authentication adapter; output: stable `ActorContext` (actor reference and approved attributes).
- Operation kind: query/identity resolution; no business-state mutation.
- Caller: API-03 through the AUTH module boundary.
- Success guarantees stable actor identity for the same configured identity mapping.

#### Required interfaces
- Verified-principal input from API-02; cryptographic verification is outside AUTH-01.
- Stable actor identity mapping/resolution port owned by AUTH identity infrastructure. Exact persistence/directory mechanism remains open.

#### Data contract
Input MUST identify trusted issuer/subject (or equivalent verified stable identity claims). Display name, email and groups are descriptive/untrusted for authorization unless a separately approved policy maps them. Output MUST NOT expose raw credentials or the full external token.

#### Preconditions and authorization
Input provenance MUST identify the verifier and verified issuer/audience context. Unverified or expired credentials MUST be rejected by API-02 before mapping.

#### Postconditions and invariants
No actor is created from display-only or ambiguous claims. The mapping is deterministic for the same issuer/subject under the same mapping configuration. Mapping does not imply project membership.

#### Errors and failure semantics
- `ValidationFailed`: required stable identity claim is absent or malformed.
- `AccessDenied`: principal is not trusted by configured issuer/trust policy.
- Transient identity-mapping dependency failure is surfaced as `DependencyUnavailable`; terminal mapping failure as `DependencyFailure`.
- Reason codes MUST distinguish invalid credentials (API-02) from unresolved internal identity (AUTH-01).

#### Security and privacy
Consume only verified claims; allowlist attributes; minimize retained personal data; never log tokens or raw claim sets. Identity mapping configuration is trusted and access-controlled.

#### Reliability and concurrency
Mapping SHOULD be idempotent. Concurrent first-time resolutions MUST converge on one stable actor identity or return a typed conflict/failure; they MUST NOT create duplicate identities silently.

#### Events and observability
No domain event is emitted by a pure mapping query. Emit correlated security telemetry for rejected/unresolvable identities without credentials or unnecessary personal data.

#### Configuration and lifecycle
Trusted issuers and claim mapping are deployment/security configuration. Exact claim names and identity-provider protocol remain open.

#### Examples and verification
- Success: verified issuer/subject maps to stable ActorContext.
- Failure: verified principal lacks a stable subject; return ValidationFailed and do not infer identity from email.
- Verify that changing a display name does not change Actor identity.

### AUTH-02 — Project Membership Resolver contract

- **Owner / L2 container:** AUTH.
- **Kind / depth:** I / D2.
- **Status:** Draft.
- **L3 / L4:** [AUTH L3](../level-3/authorization-project-policy.md); this document.
- **Related ADRs / domain concepts:** ADR-0001, ADR-0004; Project, Actor, project scope.

#### Responsibility and authority
Resolve authoritative project membership/ownership facts for an actor and project. It reports facts; it does not decide whether an operation is allowed.

#### Provided interface
- `resolveMembership(actorRef, projectId)` → membership facts and source/version/freshness metadata, or explicit no-membership.
- Query only; no membership mutation or role administration is owned here.

#### Required interfaces
- AUTH-owned project membership repository port backed by the authoritative application data store.
- Optional cache abstraction only if introduced with explicit freshness/invalidation guarantees.

#### Data, invariants and failures
Inputs are stable ActorRef and ProjectId. Output distinguishes membership present, membership absent and membership unknown/unavailable. A missing membership MUST NOT be converted to membership present. Unknown/unavailable facts cause AUTH-03 to fail closed. Cross-project membership data MUST NOT be returned to an unauthorized caller.

#### Security, reliability and observability
The caller supplies trusted ActorContext; repository access is server-side. Cache, if any, MUST NOT widen access on stale data. Query is side-effect-free and safe to repeat. Correlate repository failures; do not log unnecessary membership details.

#### Open points
Membership vocabulary, source-of-truth ownership, cache policy and freshness thresholds remain subject to Issue #17/security review.

### AUTH-03 — Authorization Policy Evaluator contract

- **Owner / L2 container:** AUTH.
- **Kind / depth:** M / D1.
- **Status:** Draft.
- **L3 / L4:** [AUTH L3](../level-3/authorization-project-policy.md); this document.
- **Related ADRs / domain concepts:** ADR-0001, ADR-0003; Actor, Project, resource scope, single-analyst MVP.

#### Responsibility and authority
Own the authoritative allow/deny decision for an actor, action, project and resource context under the configured MVP policy. AUTH-03 is the only authority for application authorization decisions; it does not authenticate actors or decide workflow/business approvals.

#### Provided interface
- `authorize(actorContext, action, projectId, resourceRefs, requestContext)` → `AuthorizationDecision` containing allow/deny, stable reason code, applicable constraints and policy version/reference.
- Query/decision operation; no business-state mutation.
- Consumers: Backend API, Agent Runtime and Document Service through the AUTH module contract.
- Decision MUST be deny-by-default.

#### Required interfaces
- AUTH-02 membership facts.
- AUTH-04 resource-scope validation for operations involving resource references.
- AUTH-05 audit publication for material decisions, subject to the audit-failure policy decision recorded below.

#### Data contract
ActorContext MUST be established by a trusted authentication boundary. Action is a stable application capability identifier, not arbitrary free text. ProjectId and resource references are typed. Membership facts include source/version/freshness where available. Decision returns reason code and constraints, not internal policy implementation.

#### Preconditions and authorization
Authenticated actor and target project/resource context are mandatory. Caller-supplied IDs are references only. Missing, stale or ambiguous authorization facts MUST fail closed. AUTH-03 MUST NOT infer additional in-app roles for SMEs/process owners in MVP.

#### Postconditions and invariants
An allow decision is returned only when policy and resource-scope checks pass. No authorization decision is inferred from possession of an identifier, model output, UI state or storage ACL. Policy decision is distinct from workflow checkpoint/analyst confirmation.

#### Errors and failure semantics
- Explicit deny is a successful policy evaluation with `allowed=false` and reason code.
- Missing/ambiguous context, unknown membership or failed scope validation results in deny.
- `DependencyUnavailable` / `DependencyFailure` distinguish unavailable/failed policy dependencies; callers MUST fail closed.
- Validation and conflict outcomes are preserved where meaningful; no generic allow-on-error fallback.

#### Security and privacy
Deny by default; enforce project/resource scope before revealing data. Return only the minimum reason information needed by callers; avoid existence leaks. Policy configuration is trusted and versioned.

#### Reliability and concurrency
Evaluation is side-effect-free except for audit publication. Identical trusted inputs and policy version SHOULD produce the same decision. Membership freshness/version is part of the decision context where material.

#### Events and observability
Publish a correlated authorization audit record through AUTH-05 for material allow/deny outcomes. Record actor, project, action, resource reference, decision, reason code and policy version; exclude secrets and source content.

#### Configuration and lifecycle
MVP role/policy vocabulary remains minimal. Enterprise groups, delegated administration and policy-management UX are deferred. Policy version must be identifiable for audit/reproduction.

#### Examples and verification
- Success: authorized analyst with valid project membership and in-scope resource receives allow.
- Failure: membership is unknown or resource belongs to another project; decision is deny and no resource details are disclosed.
- Verify deterministic deny when membership facts are unavailable.

#### Open decision
Security/data-owner review must decide whether failure to persist a required audit record blocks the protected operation or is handled through a durable recovery path. Until decided, no component may silently claim that required audit persistence succeeded.

### AUTH-04 — Resource Scope Guard contract

- **Owner / L2 container:** AUTH.
- **Kind / depth:** M / D1.
- **Status:** Draft.
- **L3 / L4:** [AUTH L3](../level-3/authorization-project-policy.md); this document.
- **Related ADRs / domain concepts:** ADR-0001, ADR-0004; Project, resource references, EvidenceReference.

#### Responsibility and authority
Validate that every referenced resource belongs to the already authorized project scope and that references cannot create confused-deputy or cross-project access. It does not grant permission; AUTH-03 owns the final allow/deny decision.

#### Provided interface
- `validateResourceScope(projectId, resourceRefs, action)` → `ScopeValidationResult` (valid or rejected with stable reason code).
- Query/validation operation; must execute before resource metadata/content is revealed or a side effect is performed.
- Caller: AUTH-03 as part of the authorization decision flow.

#### Required interfaces
- Provider-neutral resource ownership lookup ports exposed by the modules that own the referenced resources. AUTH MUST NOT query their private persistence models directly.
- AUTH-03 supplies the policy context and requested action.

#### Data contract
Inputs are typed resource references and project scope. Results expose only scope validity/reason category; no unauthorized resource attributes or existence details. Each lookup identifies the owning module.

#### Preconditions and authorization
Project scope must already be resolved from trusted context. A reference is not authorization. Unknown ownership, mixed-project references or unresolved resources MUST be rejected without revealing sensitive existence details.

#### Postconditions and invariants
All accepted references are proven to belong to the requested project scope. No resource is fetched for presentation as a side effect of scope validation. Cross-project references never pass.

#### Errors and failure semantics
Scope mismatch/unknown ownership is a deny result. Owner-module lookup failures propagate as DependencyUnavailable/DependencyFailure and AUTH-03 fails closed. Malformed references produce ValidationFailed.

#### Security and privacy
Check scope before content retrieval; prevent existence leaks and confused-deputy access. Do not trust model-generated references or client-supplied ownership claims.

#### Reliability and concurrency
Repeatable for stable ownership/version facts. Where ownership can change, contracts MUST state the consistency point/version used; no cache may permit stale cross-project access.

#### Events and observability
No standalone event is required. Correlated security telemetry may record rejected scope checks with minimal references and no content.

#### Configuration and lifecycle
Resource kinds and owner lookup ports evolve with owning modules; no provider-specific storage identifiers become public AUTH contracts.

#### Examples and verification
- Success: all supplied document/evidence references resolve to the authorized project.
- Failure: one reference belongs to another project; reject the entire operation and disclose no resource details.

### AUTH-05 — Authorization Audit Publisher contract

- **Owner / L2 container:** AUTH.
- **Kind / depth:** I / D2.
- **Status:** Draft.
- **L3 / L4:** [AUTH L3](../level-3/authorization-project-policy.md); this document.
- **Related ADRs / domain concepts:** ADR-0001; audit, Actor, Project, correlation.

#### Responsibility and authority
Map material authorization outcomes to a minimized, append-only audit record. It records decisions; it does not grant access, alter policy or become a source of authorization truth.

#### Provided interface
- `publishAuthorizationAudit(decisionMetadata)` → durable audit receipt or typed failure.
- Side-effecting append operation; caller is AUTH-03.
- Duplicate publication of the same decision identity MUST be detectable/idempotent where the storage port supports it.

#### Required interfaces
- Append-only audit-event port owned by the platform/data layer, with durable acknowledgement semantics to be specified before implementation.

#### Data contract
Minimum fields: audit/event ID, actor reference, project reference, action, decision, reason code, policy version/reference, resource reference where safe, UTC timestamp and correlation ID. Exclude credentials, full request bodies, source excerpts and unnecessary personal data.

#### Preconditions and postconditions
Input must be produced from trusted authorization evaluation. Success means the audit port has acknowledged durable append, not merely queued an in-memory write. Records are immutable; correction is a new linked audit record, not rewrite.

#### Errors and failure semantics
ValidationFailed for malformed metadata; DependencyUnavailable/DependencyFailure for append failures. Caller MUST receive failure distinctly from successful persistence. Whether the protected operation must block on audit failure is an explicit unresolved security/operations decision (see AUTH-03).

#### Security, reliability and observability
Restrict read/write access; append-only semantics; correlate audit persistence latency/failures. Do not log the audit payload again in ordinary application logs.

#### Open points
Retention, access review, tamper-evidence and mandatory-vs-best-effort audit classes require Issue #17/security/data-owner decisions.

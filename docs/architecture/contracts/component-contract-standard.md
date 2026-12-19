# Component Contract Standard

**Status:** Proposed project standard — pending project-owner review  
**Tracking:** [Issue #29](https://github.com/b3slavko/ppaass/issues/29)  
**Applies to:** All 56 C4 Level 3 components in the [component catalogue](../c4/component-catalogue.md)  
**Architecture baseline:** C4 L1–L4; accepted ADR-0001 through ADR-0005

## 1. Purpose

This standard defines how architectural contracts are described before implementation. A contract makes a component's collaboration obligations explicit: what it offers, what it needs, what data crosses the boundary, which rules must hold, and how failures and security are handled.

A contract is an architectural agreement, not proof of implementation. It must remain technology-neutral unless an accepted ADR or an explicit project decision fixes a technology.

The standard applies to every catalogue component. The **depth** of its contract depends on the boundary it participates in; it does not require every component to expose an independent API, process, package or deployable unit.

## 2. Contract taxonomy

Three complementary contract kinds are used. A component may have more than one kind.

### 2.1 Module-boundary contract (M)

Defines a stable interface crossing an independently owned logical module boundary, including boundaries between modules that are deployed in one modular-monolith process.

Required where another module depends on the capability. It must state:
- the owning module and consumer(s);
- provided operations and required dependencies;
- command/query/event semantics and transaction/consistency expectations;
- canonical data contracts and typed failures;
- authorization and project/resource scope;
- idempotency, concurrency and versioning behavior;
- observable outcomes and correlation.

A module boundary is a logical code/ownership boundary, not automatically a REST endpoint or deployment boundary (ADR-0001).

### 2.2 External-system / adapter contract (E)

Defines interaction with a system outside the owning application module: identity provider, LLM provider, SharePoint, filesystem/object store, telemetry/secret service, or transport client boundary.

It must additionally specify protocol/capability assumptions, credential and trust boundaries, provider-specific translation, timeout/retry behavior, failure mapping, and operational recovery. Provider-specific details stay inside adapters.

### 2.3 Internal component contract (I)

Defines collaboration inside one logical module where a stable seam is useful for independent reasoning, testing, or change isolation.

Use a concise contract record. State responsibility, meaningful inputs/outputs, collaborators, invariants and failure behavior. Do not invent a public API, DTO family, event stream or independent persistence boundary when the component is simply an internal collaborator.

## 3. Contract depth

| Depth | When to use | Required result |
|---|---|---|
| **D1 — Boundary** | M or E; crosses module or system boundary, owns an externally consumed port, or carries security/consistency authority | Full contract record, operation/data definitions, pre/postconditions, error semantics, security and reliability; sequence/interaction view where it clarifies behavior |
| **D2 — Internal seam** | I; meaningful collaboration or policy seam within a module | Concise contract record with responsibility, inputs/outputs, required/provided collaborators, invariants and failures |
| **D0 — Explicitly not a standalone seam** | Only where an L3 component is a composition/view/implementation detail with no independently meaningful call boundary | Still create a component record: explain why no independent callable contract exists and point to the owning component's contract. D0 is not an exclusion from 56/56 coverage. |

D0 must be justified per component and approved in review. Do not use D0 merely to avoid documenting behavior. A component with security, persistence, policy, external I/O or independently testable side effects is normally at least D2.

## 4. Contract record template

Use this template for each of the 56 component IDs. Mark a section **N/A** with a reason where it genuinely does not apply; do not silently omit it.

```markdown
### [COMPONENT-ID] Component Name

- **Owner / L2 container:**
- **Contract kind(s):** M | E | I
- **Depth:** D1 | D2 | D0
- **Status:** Draft | Reviewed | Accepted | Superseded
- **L3 / L4 references:**
- **Related ADRs / domain concepts:**

#### Responsibility and authority
What the component owns; what it explicitly does not own; authoritative decisions/data it may or may not make.

#### Provided interfaces
Named logical ports/operations. For each: purpose, command/query/event kind, caller, input, output, side effects and consistency/transaction boundary. For D0, explain the composition relationship.

#### Required interfaces
Named collaborators/ports consumed, their owners, and why the dependency is required.

#### Data contracts
Canonical identifiers, required/optional fields, constraints, provenance, schema/version identity, sensitivity and source-of-truth ownership. Reuse domain contracts; do not duplicate or redefine them.

#### Preconditions and authorization
Required state, trusted context, project/resource scope, permissions, freshness/version checks and approval requirements.

#### Postconditions and invariants
Guaranteed outcomes, state changes, invariants, atomicity/consistency expectations and what is not guaranteed.

#### Errors and failure semantics
Typed failure categories; retryable vs terminal; conflict/not-found/forbidden/invalid/insufficient-evidence distinctions; partial outcome behavior; safe external error mapping.

#### Security and privacy
Trust boundary, authentication/authorization enforcement point, data minimization, untrusted input handling, secret handling, audit requirements and sensitive-data exposure constraints.

#### Reliability and concurrency
Idempotency key/semantics, duplicate delivery, retry/timeout, ordering, concurrency/optimistic version behavior, recovery and compensation where applicable.

#### Events and observability
Events emitted/consumed and schema version; correlation/causation; logs/metrics/traces; audit evidence; redaction rules. Mark N/A with rationale when no event or telemetry is owned.

#### Configuration and lifecycle
Versioned configuration, capability assumptions, feature/optional deployment behavior, provider selection and lifecycle constraints.

#### Examples and verification
At least one representative success and failure example for D1; contract tests/acceptance assertions; links to relevant sequence diagrams or examples.
```

## 5. Normative design rules

1. **One source of truth.** Reuse canonical domain/application contracts in [Domain Model and Application Contracts](../../domain/README.md). L4 documents explain how components use them; they must not fork their definitions.
2. **Explicit ownership.** Every provided interface has one owning module. Consumers depend on the owner's contract, never its private persistence model or internal implementation.
3. **No accidental distributed architecture.** A logical contract does not imply HTTP, a message broker, a separate process or a microservice. Select transport during implementation/deployment design when justified.
4. **No false API proliferation.** A component may collaborate through an in-process interface, function boundary, policy result or dataflow. Only define an independently callable API when a real consumer and lifecycle justify it.
5. **No authority leakage.** LLM output is candidate material. Analyst confirmation and deterministic mandatory rules retain the authority specified by ADR-0002/0003. The AI Gateway is a technical integration boundary, not a domain decision-maker (ADR-0005).
6. **Authorization at the resource boundary.** A reference, identifier, job or storage key is not authorization. Re-check project/resource permissions before returning data or performing a side effect.
7. **Evidence and version pinning.** Any evidence-backed operation identifies exact source/document/process versions and provenance. Insufficient evidence must not be represented as success where policy requires evidence.
8. **Deterministic gates stay deterministic.** Mandatory-rule outcomes are reproducible against versioned rules and fixed inputs. Model findings and deterministic results remain distinguishable.
9. **Provider independence.** Domain/application contracts expose stable identities and typed capabilities/errors, not filesystem paths, SharePoint IDs, S3 keys or provider-specific payloads.
10. **Failure is part of the contract.** Do not describe only happy paths. Specify partial failure, retries, duplicate calls, conflicts, stale state and recovery behavior where applicable.
11. **Version explicitly.** Version externally consumed schemas/events and any contract whose evolution can break consumers. Define compatibility and migration expectations.
12. **Keep implementation choices provisional.** Do not freeze class names, language-specific signatures, ORM models, concrete queue/provider vendors, or exact timeout values unless already decided.

## 6. Cross-cutting envelope and semantics

Use the canonical [Shared Contract Vocabulary and Cross-cutting Semantics](shared-vocabulary.md) for common identity, scope, version, provenance, operation metadata, result and failure terminology. This standard defines the contract-record requirements; the shared vocabulary defines reusable meanings. Component contracts MUST link to both rather than redefine shared terms.



For D1 commands and events, consider a shared metadata envelope containing:
- stable request/operation or event ID;
- project and resource scope where applicable;
- actor/initiator identity and authority context;
- correlation ID and causation ID;
- schema/contract version;
- idempotency key for retryable side-effecting commands;
- expected aggregate/resource version where concurrency matters;
- occurred/received timestamps where temporal ordering matters.

Only include fields that are meaningful and trusted for the boundary. The receiver must not trust caller-supplied project/actor metadata without validating it against the authenticated context.

Use explicit result semantics:
- successful result with stable references and relevant version;
- validation/policy rejection;
- not found without leaking unauthorized existence;
- conflict/stale version;
- transient dependency failure;
- terminal dependency/processing failure;
- insufficient evidence / indeterminate result where applicable.

Do not collapse forbidden, invalid, conflict, unavailable and insufficient-evidence outcomes into one generic success/failure flag.

## 7. Relationship to C4 and ADRs

- L3 establishes component identity, responsibility and dependency direction.
- L4 explains logical structure and collaboration.
- This standard adds explicit contract records to those L4 designs; it does not replace L3/L4 diagrams or the cross-level traceability matrix.
- ADR-0001 requires explicit module boundaries while allowing modules to share one process.
- ADR-0002 separates LLM-assisted expert findings from deterministic mandatory gates and workflow authority.
- ADR-0003 requires analyst-confirmed, versioned and provenance-backed project memory.
- ADR-0004 makes PostgreSQL the source of truth and requires provider-independent document storage.
- ADR-0005 centralizes OpenAI-compatible provider integration and task-specific model/reasoning/temperature configuration; usage/cost telemetry is observational, not enforcement.

## 8. Review and acceptance checklist

A contract is **Reviewed** only when:
- [ ] component ID/name/owner match the canonical catalogue and L3/L4;
- [ ] kind and depth are justified;
- [ ] provided and required interfaces have clear owners and direction;
- [ ] data reuses domain contracts and names source-of-truth/version semantics;
- [ ] preconditions, postconditions and invariants are testable;
- [ ] errors include meaningful typed categories and retryability;
- [ ] authorization, trust, privacy and audit behavior are explicit;
- [ ] reliability covers idempotency/concurrency/retry where applicable;
- [ ] events/observability and schema versioning are addressed or marked N/A with rationale;
- [ ] no conflict with ADR-0001..0005 or approved MVP scope;
- [ ] L3/L4/domain/ADR/Issue links are valid.

A contract is **Accepted** only after architecture consistency review and project-owner approval. Implementation code may later refine the contract, but any semantic change must update the contract and its traceability.

## 9. Scope-specific cautions

- **WEB:** UI composition and views are not backend APIs. WEB-07 is the client/server transport boundary; other WEB components normally receive D2 or justified D0 records.
- **API/AUTH:** distinguish transport/authentication adapters from owning application-module contracts and policy decisions.
- **AGT/QLT/AI:** preserve the authority split among Agent Runtime, Quality Engine, deterministic rules, analyst checkpoints and AI Gateway.
- **DOC:** DOC-03 is the provider-neutral storage port. DOC-04 and DOC-06 are alternative implementations; DOC-05 is the MVP SharePoint synchronization integration. Never leak provider identifiers into domain contracts.
- **WRK:** Background Worker is optional. Its contracts must remain compatible with synchronous execution where practical; do not require a broker by assumption.

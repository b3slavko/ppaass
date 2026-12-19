# ADR-0001: Modular monolith as the initial deployment shape

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision owners:** Project architecture stakeholders
- **Approval:** Accepted by the project owner on 2026-12-19
- **Related:** C4 Level 2 container diagram

## Context

Process Analysis Coach is an early-stage product with a small expected initial user group (approximately 2–10 analysts). The system needs clear separation of responsibilities, but there is not yet evidence that independent service deployment, independent scaling or separate team ownership is required.

A distributed architecture would introduce operational costs: network failure modes, service discovery, deployment coordination, distributed tracing and more complex local development.

## Decision

Start with a **modular monolith**: one deployable backend application with explicit internal modules and contracts. Keep the major responsibilities separately identifiable:

- API and application services;
- Agent Runtime / workflow orchestration;
- deterministic Quality Engine;
- AI Gateway / provider adapter;
- project memory and persistence;
- document processing;
- reporting.

The web frontend may be deployed separately. Background workers may be introduced when asynchronous workloads justify them. Logical C4 containers do not imply that every component must initially be a separately deployed process.

The project owner explicitly accepted this decision on 2026-12-19, subject to the following guardrails:

1. **Enforced modularity:** modules must expose explicit interfaces and must not depend directly on another module's internal implementation or data structures.
2. **Logical boundaries are not deployment boundaries:** Agent Runtime, Quality Engine and AI Gateway may initially run within the same backend process while retaining distinct responsibilities and contracts.
3. **Evidence-based service extraction:** extract a module into a separately deployed service only when supported by a measurable need, such as independent scaling, security isolation, reliability, release cadence or team ownership.

## Alternatives considered

1. **Microservices from day one** — rejected for the initial stage because the operational overhead is not justified by current scale or team structure.
2. **Unstructured monolith** — rejected because implicit dependencies would make workflow, quality and data responsibilities difficult to test and evolve.
3. **Serverless-first architecture** — deferred; it may be useful for selected asynchronous workloads but does not remove the need for a coherent application core.

## Consequences

### Positive

- Lower deployment and operational complexity.
- Easier local development and end-to-end testing.
- Clear module boundaries preserve future extraction options.
- A single transactional database simplifies consistency.

### Negative / risks

- Poorly enforced boundaries can lead to a tightly coupled codebase.
- A single backend deployment may constrain independent scaling.
- Long-running jobs must not block request handling.

### Guardrails

- Define module APIs and dependency direction.
- Keep domain logic out of HTTP handlers.
- Do not let modules access another module's internal tables or implementation directly without an explicit contract.
- Extract a service only when there is a measurable driver: scaling, isolation, reliability, release cadence or team ownership.

## Revisit when

Independent scaling, deployment, security isolation or team ownership becomes a concrete requirement.

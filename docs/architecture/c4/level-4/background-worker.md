# C4 Level 4 — Background Worker

**Status:** Proposed implementation-neutral design; optional runtime container  
**L2 container:** Background Worker (WRK)  
**L3 source:** [background-worker.md](../level-3/background-worker.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0004

## Design boundary

Background Worker is an optional execution host for long-running/asynchronous jobs. It reuses owning application contracts and never duplicates document, quality, workflow or domain business logic. For small workloads, synchronous execution remains valid.

## Logical module view

```mermaid
flowchart LR
  Producers[API / Document Service / Scheduler] --> Intake[WRK-01 Job Intake]
  Intake --> State[WRK-05 Job State Repository]
  Intake --> Dispatch[WRK-02 Job Dispatcher]
  Dispatch --> Executor[WRK-03 Job Executor]
  Executor --> Owners[Owning application contracts]
  Recovery[WRK-04 Job Recovery Manager] --> State
  Recovery --> Dispatch
  State --> DB[(PostgreSQL / optional outbox)]
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **WRK-01 Job Intake** | Job-envelope validator, producer identity mapper, idempotency-key resolver and acceptance recorder. Contract: typed job envelope → accepted job reference or duplicate/invalid result. | Validates job type, project scope, correlation and payload reference. Payload is not authorization. Persists accepted identity before dispatch; duplicate delivery resolves to the same job. |
| **WRK-02 Job Dispatcher** | Eligibility query, concurrency/lease claimant and handler selector. Contract: eligible job claim → leased execution envelope. | Claims atomically where supported; lease ownership and expiry prevent concurrent duplicate execution. Concurrency and queue mechanics are implementation choices. |
| **WRK-03 Job Executor** | Handler registry, execution context builder, owning-module client and result/failure mapper. Contract: leased job + trusted context → success/failure result reference. | Calls Document Service/reporting or other owning module contracts; rechecks authorization at execution time. Does not embed business rules. Side effects must be idempotent or deduplicated. |
| **WRK-04 Job Recovery Manager** | Expired-lease scanner, retry classifier, backoff planner and terminal-failure handler. Contract: stale/incomplete job state → retry/reconcile/fail decision. | Retries only eligible jobs within bounded policy; recognizes terminal failures and prevents endless loops. Reconciliation is job-type-specific; no blanket retry of non-idempotent operations. |
| **WRK-05 Job State Repository** | Job aggregate mapper, atomic claim/update port, attempt/lease history and result-reference store. Contract: create/claim/complete/fail with expected version. | Persists status, attempts, lease, timestamps, correlation and safe failure metadata in PostgreSQL. Optimistic/atomic claim prevents lost updates; payloads avoid source copies/secrets. |

## Key interaction — recover an expired job lease

```mermaid
sequenceDiagram
  participant Recovery as WRK-04 Recovery Manager
  participant State as WRK-05 State Repository
  participant Dispatch as WRK-02 Dispatcher
  Recovery->>State: find expired leases
  State-->>Recovery: stale job refs + attempts
  Recovery->>Recovery: classify retryability/idempotency
  alt retry eligible
    Recovery->>State: release/requeue with new expected version
    Recovery->>Dispatch: signal eligible job
  else terminal or unsafe
    Recovery->>State: record terminal/reconciliation state
  end
```

## Data and trust boundaries

- Every job is project-scoped and re-authorized when executed.
- Job payloads contain minimal references/metadata, not secrets or unnecessary document copies.
- Logs expose safe failure metadata only.
- Worker is optional; the architecture does not require a separate process or broker in MVP.

## Deferred choices

Queue/broker versus PostgreSQL polling, concurrency limits, lease duration, retry schedule, dead-letter/reconciliation policy and deployment topology require workload and reliability evidence.

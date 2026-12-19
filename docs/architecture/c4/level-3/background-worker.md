# C4 Level 3 — Background Worker

**Status:** Proposed target design; optional runtime container  
**Container:** Background Worker (WRK)  
**Related:** ADR-0001, ADR-0004; [domain model](../../../domain/README.md)

## Purpose and boundary

Background Worker executes long-running or asynchronous jobs outside request handling, such as document ingestion, synchronization follow-up and report/export generation. It is optional in the initial deployment and may be introduced when workload duration, reliability or throughput justifies it. It reuses owning module contracts and must not duplicate their business logic.

## Component diagram

```plantuml
@startuml PAC_BackgroundWorker_L3
title Process Analysis Coach — Level 3: Background Worker
left to right direction
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam shadowing false
rectangle "Backend API / Document Service / Scheduler" as producers
package "Background Worker — optional" {
 component "Job Intake" as intake
 component "Job Dispatcher" as dispatcher
 component "Job Executor" as executor
 component "Job Recovery Manager" as recovery
 component "Job State Repository" as state
}
rectangle "Document Service" as docs
rectangle "Reporting / Export use cases" as reporting
database "PostgreSQL job state / outbox" as db
producers --> intake : enqueue job
intake --> state : persist accepted job
intake --> dispatcher
dispatcher --> executor
executor --> docs : document processing contracts
executor --> reporting : export contracts
executor --> state : update status
recovery --> state : inspect leases / attempts
recovery --> dispatcher : requeue eligible jobs
state --> db
@enduml
```

## Components

| ID | Component | Responsibility and owned concerns |
|---|---|---|
| WRK-01 | Job Intake | Accepts validated job envelopes from application modules or an outbox and records idempotency/correlation metadata. |
| WRK-02 | Job Dispatcher | Selects eligible jobs, applies concurrency/lease policy and dispatches work to executors. |
| WRK-03 | Job Executor | Runs the job handler and calls owning module application contracts; does not reimplement document or domain rules. |
| WRK-04 | Job Recovery Manager | Detects expired leases, bounded retries, terminal failures and recovery actions; avoids duplicate side effects. |
| WRK-05 | Job State Repository | Persists job status, attempts, lease, result references and failure metadata. |

## Interfaces and dependencies

- Producers submit typed job envelopes with job ID, type, project scope, correlation ID and payload reference.
- WRK-01 validates envelope shape and records acceptance; it does not treat the job payload as authorization.
- WRK-02 claims jobs using a lease/claim contract and dispatches to WRK-03.
- WRK-03 invokes Document Service or other owning application contracts; each operation revalidates project authorization and source version.
- WRK-04 coordinates retries and recovery through WRK-05; retryability and idempotency are job-type-specific.
- WRK-05 persists durable job state in PostgreSQL, optionally using an outbox/queue adapter selected later.

## Data and trust boundaries

- Job payloads contain references and minimal metadata, not unnecessary copies of source documents or secrets.
- Every job is project-scoped and must re-check authorization when it executes, not only when enqueued.
- Use leases, idempotency keys and bounded retry policies to avoid duplicate side effects.
- Job logs and error details must not expose secrets or sensitive document content.
- Worker is optional; synchronous module contracts remain valid for small workloads.

## Key interaction flows

1. Producer commits a job request/outbox record.
2. Intake validates the envelope and persists or recognizes the idempotent job.
3. Dispatcher claims a job under a lease and invokes the appropriate executor.
4. Executor calls the owning module contract and records success/failure references.
5. Recovery detects expired leases and retries only eligible idempotent work within bounded policy.

## Open design points

- Queue/broker technology and whether PostgreSQL-backed polling is sufficient remain deployment decisions.
- Concurrency, lease duration, retry schedule and dead-letter handling require workload evidence.
- The initial MVP may run selected tasks synchronously until asynchronous operation is justified.

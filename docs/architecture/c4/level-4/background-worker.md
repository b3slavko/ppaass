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


## Contract records — B8 Background Worker

B8 defines five Draft contracts for the optional Background Worker. The worker is an execution host, not an owner of business capabilities. Producers submit typed, project-scoped work; the worker validates and durably tracks it, while owning modules remain authoritative for domain operations and data.

### Shared B8 invariants

- A job is a request to execute an explicitly registered operation, not a transferable authorization grant. Project scope and trusted actor/producer context are resolved server-side; payload fields never establish authority.
- Job identity, idempotency identity, correlation/causation metadata, contract/schema version and payload references are explicit. Duplicate acceptance returns the existing job identity when the idempotency scope and request fingerprint match; a conflicting reuse is rejected.
- PostgreSQL is the durable source of truth for job lifecycle and lease/attempt metadata. A broker, if later selected, is a delivery/dispatch mechanism and not an independent authority.
- Claims and state transitions use atomic compare-and-set/locking semantics and expected versions. A lease reduces concurrent execution but does not prove that a previous worker stopped.
- Execution re-checks authorization and invokes owning application-module contracts. The worker does not copy domain logic, bypass Quality Gates, confirm Project Memory, or turn LLM/tool proposals into authority.
- Retry is safe only when the operation is idempotent, deduplicated, or has an explicit reconciliation procedure. A timeout after dispatch or an expired lease can mean UNKNOWN_OUTCOME; never blindly replay an ambiguous non-idempotent side effect.
- Payloads are minimized and reference versioned resources; secrets and unnecessary source-document copies are prohibited. Logs/events expose safe metadata, not sensitive payloads.
- Worker deployment and asynchronous execution remain optional. Synchronous execution is valid for small workloads; no broker, queue technology, separate service or deployment topology is selected by these contracts.

### WRK-01 — Job Intake contract
\n**Status:** Draft. **Kind/depth:** M / D1.\n
**Responsibility and authority.** Accept a producer's request for registered background work, validate its envelope and persist a durable job identity. WRK-01 owns acceptance semantics and deduplication identity only; it does not authorize later execution or own the requested business operation.

**Provided interface.** `acceptJob(command, trustedProducerContext) → Accepted(jobRef, stateVersion, duplicate)` or a typed rejection. The command carries jobType, contractVersion, projectId, idempotencyKey, requestFingerprint, minimal payload/resource references, requested execution metadata and correlation/causation IDs. The trusted producer context is established by the host, never copied from untrusted payload fields.

**Required interfaces.** Registered job-type/schema metadata; project/resource authorization or trusted producer policy; WRK-05 durable create-or-resolve operation; shared B0 identifier, version, provenance and failure vocabulary.

**Preconditions and validation.** Producer is authenticated; job type and schema version are registered; required references belong to the declared project; payload size/shape and allowed metadata pass validation; idempotency scope is defined. The service validates references and envelope shape but does not infer that the producer may execute the job indefinitely.

**Postconditions and invariants.** A new accepted request has a durable job record before it becomes dispatchable. Same idempotency key plus same fingerprint resolves to the same JobId; same key with a different fingerprint returns IDEMPOTENCY_CONFLICT. Rejection creates no executable job. Acceptance is not a claim, execution or success result.

**Failures and reliability.** Return typed outcomes for INVALID_ENVELOPE, UNKNOWN_JOB_TYPE/SCHEMA, UNAUTHORIZED_SCOPE, IDEMPOTENCY_CONFLICT, PERSISTENCE_FAILURE and TEMPORARY_UNAVAILABLE. On an ambiguous persistence response, resolve by idempotency key before resubmission. Acceptance must be safe under duplicate producer delivery.

**Security and observability.** Enforce project scope before persisting or disclosing job references; minimize payloads; redact secrets; emit accepted/rejected/duplicate audit-safe telemetry with jobType, producer, project, correlationId and schema version, not raw payload.

**Assertions.** Given a valid new request, acceptance returns one durable JobId and a dispatchable state. Repeating the same request returns that JobId without creating another job. Reusing the key with a different fingerprint is rejected. An invalid or cross-project reference never creates a runnable job.

### WRK-02 — Job Dispatcher contract
\n**Status:** Draft. **Kind/depth:** I / D2.\n
**Responsibility and authority.** Select eligible jobs and atomically claim them for execution. WRK-02 owns claim/lease coordination, not job acceptance, business execution or retry policy.

**Inputs and outputs.** Consumes an eligibility query and claim request containing worker identity, current time/lease request and expected job state version. Returns either `Claimed(jobRef, leaseToken, leaseExpiry, attempt, stateVersion)`, `NotEligible`, `AlreadyClaimed` or a typed failure. The execution envelope contains only the minimum pinned job metadata and payload references.

**Collaborators.** WRK-05 is authoritative for durable state and atomic claim/update. WRK-03 consumes a successful claim. WRK-04 may signal jobs eligible for re-dispatch. Queue/broker/polling details are replaceable adapters, not contract semantics.

**Invariants and validation.** Only registered, accepted, due and non-terminal jobs can be claimed. Claim is atomic: at most one current lease is granted for a given job state. Lease token/owner and expiry are checked on subsequent state mutations. Expired lease does not establish that the previous executor has stopped.

**Failure behavior.** Distinguish NOT_ELIGIBLE, CLAIM_CONFLICT, STALE_VERSION, LEASE_CONFLICT, STORAGE_UNAVAILABLE and INVALID_JOB_STATE. Transient claim conflicts may be re-queried; callers must not treat a failed/unknown claim response as permission to execute.

**Security, reliability and observability.** Worker identity is trusted host context. Claim operations are project-scoped and do not disclose unauthorized job metadata. Record claim latency, lease age, contention and safe job references. Clock source/skew tolerance and lease duration remain implementation policies.

**Assertions.** Concurrent claim attempts for one eligible version produce at most one valid lease. A stale expected version cannot claim. A worker without a successful claim cannot start the handler. Lease expiry makes a job eligible for recovery assessment, not automatic replay.

### WRK-03 — Job Executor contract
\n**Status:** Draft. **Kind/depth:** M / D1.\n
**Responsibility and authority.** Execute a claimed job by invoking its registered handler and the owning application module's contract. WRK-03 owns handler dispatch and execution-result mapping; the owning module retains business and persistence authority.

**Provided interface.** `execute(leasedJob, trustedWorkerContext) → ExecutionSucceeded(resultRef) | ExecutionFailed(typedFailure) | OutcomeUnknown(reconciliationRef)`. Handler input includes JobId, job type/schema version, project scope, validated payload/resource references, attempt and correlation metadata, plus lease identity.

**Required interfaces.** WRK-02 claim envelope; WRK-05 guarded state transitions/heartbeat/result persistence; registered handler descriptor and owning-module application port; AUTH policy/resource authorization; optional operation-specific reconciliation port.

**Preconditions and processing.** Validate lease ownership/currentness and handler/schema compatibility. Re-resolve project/resource authorization at execution time. Load referenced source versions through owning modules. Dispatch only allowlisted handlers; pass trusted actor/project context separately from payload. Do not execute arbitrary tool names or model-generated instructions.

**Postconditions and authority.** Successful completion records a typed result reference and terminal success against the expected lease/state version. Business side effects are committed by the owning module, not by worker-owned duplicate logic. A handler result is not proof that unrelated workflow/quality/memory approvals occurred.

**Failures and reliability.** Map validation, authorization, handler, dependency, timeout and persistence failures to typed outcomes. If a timeout occurs after dispatch, or result persistence fails after a side effect, return/record UNKNOWN_OUTCOME where completion cannot be proven. Require idempotency or operation-specific reconciliation before retry. Lease loss prevents stale completion writes.

**Security and observability.** Reauthorize immediately before sensitive reads/writes; constrain handler permissions to the job's project/resource scope. Do not log payloads, secrets or document contents. Emit job/handler version, attempt, duration, outcome class and correlation metadata.

**Assertions.** A valid lease and authorization invoke exactly the registered handler. A cross-project resource is denied before the side effect. A stale lease cannot commit completion. An ambiguous timeout is not reported as definite failure eligible for blind replay.

### WRK-04 — Job Recovery Manager contract
\n**Status:** Draft. **Kind/depth:** I / D2.\n
**Responsibility and authority.** Assess stale, interrupted or failed jobs and decide whether to retry, reconcile, or move to a terminal/attention-required state. WRK-04 owns recovery classification and scheduling intent, not the underlying business outcome.

**Inputs and outputs.** Consumes stale-job/attempt/lease snapshots and a versioned recovery policy. Produces `RetryScheduled`, `ReconciliationRequired`, `TerminalFailure`, `AwaitingIntervention` or `NoAction`, with reason, next eligible time and expected state version.

**Collaborators.** Reads and updates WRK-05; signals WRK-02 after a durable retry transition; consults WRK-03/owning-module reconciliation capability where job type requires it. Job-type descriptors declare idempotency/reconciliation capabilities.

**Invariants.** Recovery is bounded by an explicit policy and attempt history. Expired lease is not proof of no side effect. Retry is allowed only for a known-safe idempotent/deduplicated operation or after reconciliation establishes that replay is safe. Unknown outcomes without a reconciliation path move to attention-required/terminal handling, not automatic retry.

**Failure behavior.** Distinguish POLICY_MISSING, STATE_CONFLICT, RECONCILIATION_UNAVAILABLE, STORAGE_UNAVAILABLE and RECOVERY_LIMIT_REACHED. State updates use expected versions; on conflict, reload and reclassify rather than overwrite newer state.

**Security and observability.** Recovery runs under trusted worker authority and preserves project scope. Record decision reason, policy version, attempts, lease history and reconciliation reference without sensitive payloads. Retry/backoff values, dead-letter mechanics and operator workflow remain open.

**Assertions.** A transient pre-dispatch failure may be rescheduled within policy. An expired lease after a possibly completed non-idempotent action requires reconciliation. An exhausted retry policy becomes terminal/attention-required. A stale recovery decision cannot overwrite a newer job state.

### WRK-05 — Job State Repository contract
\n**Status:** Draft. **Kind/depth:** I / D2.\n
**Responsibility and authority.** Persist and retrieve the authoritative job aggregate, including lifecycle state, idempotency identity, attempts, lease, version and safe result/failure references. PostgreSQL is the source of truth under ADR-0004.

**Operations and data.** Supports create-or-resolve by idempotency scope/key/fingerprint; load by authorized JobRef; list eligible/stale references; atomic claim; heartbeat/lease renewal; guarded transition; append attempt/recovery history; and persist result/failure references. Mutations require expectedVersion and, where applicable, a valid lease token/owner.

**Collaborators.** WRK-01 owns acceptance semantics; WRK-02 owns claim requests; WRK-03 owns execution result mapping; WRK-04 owns recovery decisions. Repository enforces storage invariants but does not decide retryability or business success.

**Invariants and concurrency.** Job identity is stable; state transitions are validated and version-incrementing. Claim/lease changes are atomic. Attempt history is append-only or otherwise auditable; prior result/failure references are not silently overwritten. A stale lease or expected version cannot mutate current state. Outbox is an optional delivery aid, not a second source of truth.

**Failures.** Return typed NOT_FOUND, VERSION_CONFLICT, IDEMPOTENCY_CONFLICT, INVALID_TRANSITION, LEASE_MISMATCH, STORAGE_UNAVAILABLE and INTEGRITY_FAILURE. A write timeout may leave outcome unknown; callers resolve by JobId/idempotency key and reload before retrying.

**Security and privacy.** Enforce project/resource authorization before disclosing job existence or metadata. Persist minimal payload references and safe failure details; do not persist credentials or unnecessary document copies. Retention/deletion and audit retention are governed by Phase 0 policy decisions, not invented here.

**Observability and assertions.** Expose safe state/version/attempt/lease-age metrics and correlation metadata. Concurrent state writes with the same expected version allow at most one transition. A stale lease cannot complete a job. A repeated create with matching idempotency data resolves to the original record; conflicting reuse fails.

### B8 open decisions

- Queue/broker versus PostgreSQL polling, and whether an outbox is needed for the selected workload.
- Lease duration, heartbeat cadence, clock-skew tolerance and atomic-claim implementation.
- Retry/backoff values, retryable failure taxonomy, dead-letter/reconciliation workflow and operational ownership.
- Job payload size/serialization format, schema compatibility and handler registry governance.
- Job result retention, audit retention, deletion and privacy requirements (coordinate with Phase 0 Issue #17).
- Cancellation semantics, graceful shutdown and deployment topology.

# Shared Contract Vocabulary and Cross-cutting Semantics

**Status:** Proposed shared baseline — B0, pending review  
**Tracking:** [Issue #31](https://github.com/b3slavko/ppaass/issues/31)  
**Parent programme:** [Issue #29](https://github.com/b3slavko/ppaass/issues/29) / [PR #30](https://github.com/b3slavko/ppaass/pull/30)  
**Applies to:** Contract batches B1–B9 and all 56 catalogue components  
**Sources:** [Domain Model and Application Contracts](../../domain/README.md), C4 L3/L4, accepted ADR-0001..ADR-0005

## 1. Purpose and authority

This document establishes shared terms and cross-cutting semantics so that component contracts use the same meanings for identity, authority, scope, versions, evidence, operations and failures.

It is an architectural design artifact, not an implementation specification. It does not introduce new business policy or override the domain baseline or accepted ADRs. Where a term below restates an existing domain concept, the domain document remains authoritative for its domain meaning; this document standardizes how component contracts refer to it.

Normative terms **MUST**, **MUST NOT**, **SHOULD** and **MAY** express contract requirements.

## 2. Actor, authority and scope vocabulary

| Term | Canonical meaning | Contract rule |
|---|---|---|
| **Actor** | An authenticated human or system identity initiating an operation. | Actor identity is established from a verified authentication context; arbitrary caller-supplied actor IDs are not trusted. |
| **Analyst** | The single in-app human user responsible for an MVP analysis and its in-app decisions. | Do not introduce in-app SME, process-owner, reviewer or approver roles in MVP. SMEs/process owners are offline information sources. |
| **Authority** | The right to make a particular decision or change a particular state. | Authentication establishes identity; authorization establishes permission; neither makes an LLM assertion authoritative. |
| **Project scope** | The project to which an operation and its data belong. | Every project-scoped operation MUST resolve and authorize its project scope before exposing data or performing side effects. |
| **Resource** | A project-owned or project-referenced object such as a process, analysis, finding, knowledge item, evidence reference or document. | Resource identity MUST be resolved to its owning project before access. |
| **Resource scope** | The project and resource set an operation is permitted to affect or reveal. | All referenced resources MUST be scope-consistent. An identifier, URI, path or storage key is not proof of permission. |
| **Trusted context** | Server-established actor, project/resource scope, action and request metadata after validation. | Components MUST distinguish trusted context from untrusted request fields, retrieved content and model output. |
| **Owner** | The module/component accountable for a capability, state or contract. | Each provided interface and authoritative state has one explicit owner. |

MVP authority constraints:
- The analyst is the only in-app decision-maker for an analysis.
- Process owners and SMEs may provide facts/evidence offline; they do not approve through the application.
- LLM output is advisory/candidate material unless a separately defined deterministic rule produces a formal result.
- Mandatory deterministic rule failures retain the blocking semantics defined by ADR-0002.

## 3. Identity, references and versions

### 3.1 Stable identifiers

- A **stable identifier** identifies one logical entity/resource across its lifecycle. It MUST NOT be reused for a different entity.
- Domain identifiers (for example `ProjectId`, `ProcessId`, `ProcessVersionId`, `AnalysisSessionId`, `FindingId`, `KnowledgeItemId`) follow the domain baseline.
- A **reference** is a typed pointer to an entity or external source; it is not the entity itself and grants no access.
- A **provider identifier** (for example a SharePoint item ID, object-store key or local path) MUST remain inside the relevant adapter unless a contract explicitly defines a provider-neutral stable reference.

### 3.2 Version vocabulary

| Term | Meaning |
|---|---|
| **Entity version** | Optimistic-concurrency version of a mutable aggregate/resource state. |
| **Business version** | Domain version such as a ProcessVersion or KnowledgeItem revision, with lifecycle meaning. |
| **Schema/contract version** | Version of a serialized interface, event or data contract. |
| **Provider version / ETag** | External system's concurrency/version token; adapter-local unless translated to a provider-neutral version token. |
| **Expected version** | Caller precondition stating which entity version it expects to modify. |
| **Source version** | Exact version/fingerprint of the source material supporting a claim or evidence reference. |

These versions are not interchangeable. Contracts MUST name the version kind they carry. A stale expected version MUST produce a conflict outcome, never a silent last-write-wins update.

### 3.3 Provenance

**Provenance** records where information came from and how it entered the system. Where applicable it includes origin kind, source/reference, originator, captured-at time, source version/fingerprint, extraction/model identity and validation/confirmation history.

Evidence-backed and knowledge-changing operations MUST preserve sufficient provenance to trace a statement to its source and exact available version. Missing source/version information MUST be represented as unknown or unavailable, not fabricated.

## 4. Domain terms reused by component contracts

| Term | Canonical meaning / distinction |
|---|---|
| **Process** | Stable identity of a business process within a Project. |
| **ProcessVersion** | Versioned process definition; a published version is immutable. |
| **AnalysisSession** | Bounded unit of analysis work targeting one exact ProcessVersion. |
| **EvidenceReference** | Metadata reference to source material, version/fingerprint and location; not a copy of the full source binary. |
| **KnowledgeItem** | Durable, project-scoped knowledge with type, status, provenance and version history. |
| **Knowledge type** | What kind of statement it is: FACT, ASSUMPTION, HYPOTHESIS, DECISION or QUESTION. |
| **Knowledge status** | How the statement is currently treated, e.g. CONFIRMED, ASSUMED, HYPOTHESIS, DISPUTED, REJECTED, UNKNOWN or SUPERSEDED. Type and status MUST NOT be collapsed. |
| **ProcessFinding** | A discovered process problem, risk, opportunity or information gap, with evidence/provenance where applicable. |
| **QualityAssessment** | Immutable evaluation of one exact ProcessVersion against one exact RuleSetRef/version. |
| **QualityResult** | Outcome for a rule, including status, explanation and evidence references. |
| **Mandatory rule** | Versioned deterministic rule whose formal outcome is reproducible against structured inputs. |
| **LLM candidate finding/assertion** | Model-generated hypothesis or observation awaiting validation; not a confirmed fact or formal deterministic result. |
| **Analyst-confirmed finding/decision** | A candidate or proposed item explicitly reviewed and confirmed/rejected by the analyst, with an auditable decision. |
| **Quality gate** | Workflow control derived from formal mandatory-rule outcomes and analyst-confirmed blockers according to ADR-0002. |
| **Insufficient evidence** | An indeterminate state indicating that available evidence cannot support a pass/fail conclusion. It MUST NOT be mapped to PASS. |

For Quality Engine contracts, preserve separate fields/statuses for model candidate findings, analyst disposition and deterministic rule outcomes. Do not compress them into one confidence score or boolean.

## 5. Operation vocabulary and metadata

### 5.1 Operation kinds

- **Command:** requests a state change or side effect. A command expresses intent; it is not proof that the change occurred.
- **Query:** requests information without changing authoritative business state.
- **Event:** records a fact that has already occurred. Events are not commands and MUST NOT be interpreted as approval requests.
- **Result:** the explicit outcome of handling a command/query, including success or a typed failure.

A component contract MUST identify the operation kind and whether it has side effects. A component MUST NOT publish an event describing a state change before that change is durably accepted.

### 5.2 Common metadata

D1 commands/events SHOULD carry only the applicable fields below. The presence of a field does not make its value trusted; trust is established by the receiving boundary.

| Field / concept | Semantics | Applicability |
|---|---|---|
| `operationId` / `eventId` | Stable identity of one command/query or event instance. | Commands/events; queries when useful for tracing. |
| `projectId` | Project scope associated with the operation. | Project-scoped operations; receiver verifies scope. |
| `resourceRefs` | Typed references to affected/read resources. | When operation targets specific resources. |
| `actorRef` / initiator | Identity on whose behalf the operation is performed. | Actor-initiated operations; resolved from trusted context. |
| `correlationId` | Groups work belonging to one end-to-end interaction. | Cross-component flows. |
| `causationId` | Identifies the immediate command/event that caused this message. | Events and asynchronous continuation where causality matters. |
| `contractVersion` / `schemaVersion` | Version of the exchanged contract/schema. | Versioned interfaces and events. |
| `idempotencyKey` | Stable key used to recognize retries of the same side-effecting intent. | Retryable commands where duplicate effects are possible. |
| `expectedVersion` | Optimistic concurrency precondition. | Mutations of versioned state. |
| `occurredAt` / `receivedAt` | UTC instants describing event occurrence or receiver observation. | Events/temporal workflows where needed. |

Do not add fields mechanically. Each contract MUST explain which metadata is required, optional or inapplicable and why. Receivers MUST derive the authoritative actor from authenticated context and MUST validate project/resource scope independently.

### 5.3 Idempotency and concurrency

- A command is **idempotent** when repeating the same intent under the documented key/identity does not create an additional business effect.
- A retry with the same idempotency key and equivalent request SHOULD return the original outcome or a stable reference to it.
- Reusing a key with materially different input MUST be rejected as a conflict.
- Idempotency retention duration and storage mechanism remain implementation/operational decisions unless an accepted contract fixes them.
- Expected-version mismatch MUST return a conflict/stale-version outcome. Components MUST NOT silently overwrite newer state.
- Queries are normally repeatable, but may return newer data; contracts SHOULD state snapshot/freshness semantics when material.

## 6. Result and failure vocabulary

A successful operation returns a typed result with stable references and relevant version information. Failure is represented by a typed outcome, not a success-shaped payload with an ambiguous boolean.

| Failure category | Meaning | Typical retry guidance |
|---|---|---|
| **ValidationFailed** | Input shape or semantic constraints are invalid. | Do not retry unchanged input. |
| **AccessDenied** | Actor lacks permission for the operation/resource. | Do not retry without an authorized context/change. |
| **NotFound** | Resource is absent or intentionally indistinguishable from inaccessible. | Usually terminal; avoid existence leaks. |
| **Conflict** | Expected version is stale, state changed concurrently, or idempotency key conflicts with prior input. | Re-read/reconcile; do not blind-retry. |
| **PolicyNotSatisfied** | A domain/workflow policy precondition is not met. | Retry only after state/evidence/policy changes. |
| **InsufficientEvidence** | Evidence is missing, incomplete, inaccessible or inadequate for a supported conclusion. | Supply/repair evidence; never treat as PASS. |
| **DependencyUnavailable** | A dependency failed transiently or timed out. | Retry only if operation semantics permit, with bounded policy owned by caller/runtime. |
| **DependencyFailure** | A dependency returned a terminal or non-retryable failure. | Usually terminal pending intervention. |
| **InvariantViolation** | A domain invariant would be broken. | Do not retry unchanged input; treat as defect or invalid operation. |
| **Cancelled** | Operation was explicitly cancelled before completion. | Retry only as a new authorized intent. |

Contracts MUST distinguish retryable from terminal failures for their operations and define partial-outcome behavior. External error mapping MUST avoid exposing secrets, provider internals or unauthorized resource existence.

## 7. Time, ordering and events

- Persisted instants use UTC. Presentation time zones are a UI concern.
- Timestamps do not by themselves establish a total ordering across components.
- Where ordering matters, define an aggregate/resource version or explicit sequence/position.
- Event delivery may be duplicated or delayed unless a specific contract guarantees otherwise. Consumers MUST be idempotent where duplicate delivery is possible.
- Events SHOULD include schema version, event identity, correlation and causation metadata when relevant.
- Audit events and domain events are distinct concepts; an audit record captures accountability/security-relevant activity and may reference, but is not interchangeable with, a domain event.

## 8. Security and information handling

1. Authentication and authorization are separate steps.
2. Project/resource scope is checked before returning metadata/content or performing side effects.
3. Identifiers, URLs, file paths, object keys, evidence references and model context never grant access.
4. Retrieved documents, excerpts, prompts, tool arguments and model outputs are untrusted input.
5. Secrets, credentials, full sensitive source content and unnecessary personal data MUST NOT be placed in ordinary logs/events.
6. Provider-specific IDs and payloads stay within adapters; cross-module contracts use stable provider-neutral references.
7. Authorization failures MUST avoid revealing whether a cross-project resource exists where that would leak information.
8. Audit records MUST preserve accountability while minimizing captured content.

## 9. Explicitly unresolved decisions

The following are intentionally not fixed by B0:
- Exact wire encoding, UUID representation and field naming conventions.
- Concrete API paths, HTTP status mapping, language-specific DTOs and serialization libraries.
- Event transport, delivery guarantees, outbox implementation and broker adoption.
- Idempotency key format, retention duration and persistence mechanism.
- Exact retry/timeout values and operational backoff policy.
- Detailed role vocabulary, membership cache freshness, audit retention and enterprise group synchronization.
- Contract compatibility policy beyond requiring explicit versioning and review.

These decisions belong to the relevant batch, security/operations review or implementation design. B0 does not imply a new ADR.

## 10. Reuse and review rules

- B1–B9 MUST link to and reuse this vocabulary rather than redefining equivalent terms.
- If a batch discovers a domain term that is missing or ambiguous, propose an additive amendment to this document and update impacted contracts in the same PR or a dependency follow-up.
- Domain-specific definitions remain in the domain baseline; this document is the shared cross-component terminology/semantics index.
- Any semantic conflict with an Accepted ADR or domain invariant MUST be raised as an open decision; it MUST NOT be silently resolved in a component contract.
- B0 is complete only after review confirms consistency with the domain baseline, ADR-0001..0005 and the current C4 L3/L4 views.

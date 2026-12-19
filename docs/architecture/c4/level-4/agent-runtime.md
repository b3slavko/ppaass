# C4 Level 4 — Agent Runtime

**Status:** Proposed implementation-neutral design  
**L2 container:** Agent Runtime (AGT)  
**L3 source:** [agent-runtime.md](../level-3/agent-runtime.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0002, ADR-0003, ADR-0005

## Design boundary

Agent Runtime owns workflow orchestration, transition authority, checkpoint/resume behavior, Next Best Action selection and guarded tool execution. It coordinates Quality Engine, AI Gateway, Project Memory and Document Service through application contracts. It does not implement their business rules or treat LLM output as authority.

## Logical module view

```mermaid
flowchart TB
  Orchestrator[AGT-01 Workflow Orchestrator] --> Transition[AGT-02 Transition Policy]
  Orchestrator --> State[AGT-03 State Repository]
  Orchestrator --> Recovery[AGT-04 Recovery Manager]
  Orchestrator --> NBA[AGT-05 Next Best Action]
  Orchestrator --> Context[AGT-06 Context Builder]
  Orchestrator --> Tasks[AGT-07 LLM Task Coordinator]
  Orchestrator --> Tools[AGT-08 Tool Registry and Executor]
  Tools --> Guard[AGT-09 Tool Policy Guard]
  Orchestrator --> Gates[AGT-10 Quality Gate Coordinator]
  Orchestrator --> Human[AGT-11 Human Checkpoint Manager]
  Orchestrator --> Memory[AGT-12 Project Memory Access]
  Orchestrator --> Events[AGT-13 Event Publisher]
  Tasks --> AI[AI Gateway]
  Gates --> Quality[Quality Engine]
  Context --> Docs[Document Service]
  Context --> Memory
  Guard --> Auth[Authorization]
  State --> DB[(PostgreSQL)]
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **AGT-01 Workflow Orchestrator** | Workflow command handler, step coordinator and application-port registry. Contract: start/resume/respond command + trusted context → workflow result/checkpoint. | Loads versioned state, invokes guarded transitions and owning use cases, persists outcome/events. It coordinates but does not embed quality rules, provider calls or memory confirmation policy. |
| **AGT-02 Transition Policy** | State/command normalizer, transition table/policy evaluator and guard result. Contract: current state + command + gate/checkpoint facts → allow/deny + next state. | Pure/deterministic policy where possible. Formal mandatory-rule failure blocks; model-only potential blocker blocks only after analyst confirmation. Invalid transitions are rejected. |
| **AGT-03 Workflow State Repository** | Workflow aggregate mapper, persistence port and optimistic-version adapter. Contract: load/save workflow snapshot with expected version. | Persists state, active step, checkpoint refs and correlation. PostgreSQL is source of truth; concurrent stale writes return conflict. Checkpoint payloads reference, rather than duplicate, sensitive evidence. |
| **AGT-04 Workflow Recovery Manager** | Resume eligibility evaluator, timeout/retry coordinator and idempotency ledger adapter. Contract: failed/interrupted execution → recovery plan. | Distinguishes retryable from terminal failures; revalidates actor/project scope on resume. Retries cannot repeat non-idempotent side effects without deduplication. |
| **AGT-05 Next Best Action Selector** | Candidate-action builder, priority/eligibility evaluator and explanation composer. Contract: workflow state + findings + gate outcomes + open questions → ranked next action. | Deterministic constraints/eligibility take precedence over LLM suggestions. Never recommends bypassing mandatory gates or unconfirmed knowledge policy. Selection is traceable to inputs/reasons. |
| **AGT-06 Context Builder** | Context query planner, authorized source resolver, relevance/budget packer and provenance annotator. Contract: task purpose + project scope → bounded context bundle with source/version refs. | Rechecks authorization through owning modules; applies data minimization and source version pinning. Retrieved documents and memory text remain untrusted data, not instructions. |
| **AGT-07 LLM Task Coordinator** | Task contract registry, prompt/schema selector, AI Gateway client and result validator. Contract: typed task request → validated candidate result or typed failure. | Calls AI Gateway only; records model/prompt/schema identity and correlation. Candidate output cannot persist confirmed knowledge or execute tools without subsequent policy checks. |
| **AGT-08 Tool Registry and Executor** | Allowlisted tool descriptors, argument validator, dispatcher and result mapper. Contract: tool proposal + trusted actor/project context → execution result. | Tool catalog is explicit; execution follows AGT-09. Tool handlers call owning application services, not arbitrary URLs, databases or provider APIs. Idempotency is required where retries may duplicate effects. |
| **AGT-09 Tool Policy Guard** | Tool/action policy mapping, argument/scope validator and approval requirement evaluator. Contract: proposed operation + actor/project/resource → allow/deny/needs-checkpoint. | Re-authorizes at execution boundary; rejects unknown tools, cross-project refs and missing human approval. Model-generated arguments are untrusted. |
| **AGT-10 Quality Gate Coordinator** | Assessment request mapper, result interpreter and workflow-gate projection. Contract: process/evidence snapshot → Quality Engine request; assessment result → gate facts. | Preserves distinction between LLM candidate findings, analyst-confirmed blockers and deterministic mandatory failures. It does not recompute rule outcomes or let analyst rejection override formal FAIL. |
| **AGT-11 Human Checkpoint Manager** | Checkpoint factory, pending-decision repository port and response validator. Contract: required analyst decision → persisted checkpoint; response → validated decision event. | One analyst is the in-app decision-maker in MVP. Checkpoint records decision context, expected state version and actor; resume rechecks authorization and stale-state conflicts. |
| **AGT-12 Project Memory Access** | Memory query adapter, candidate-change submission port and provenance mapper. Contract: project-scoped query/candidate → authorized memory results or proposal result. | Reads authoritative versioned knowledge; submits candidates through EXTRACT/CLASSIFY/VALIDATE/CONFIRM/PERSIST ownership. Runtime cannot mark knowledge confirmed on behalf of LLM. |
| **AGT-13 Agent Event Publisher** | Domain/application event mapper, outbox port and correlation/causation enricher. Contract: workflow outcome → appendable event envelope. | Event payloads use stable IDs/schema versions and minimal references. Publication is not authorization; transactional outbox is a candidate pattern, not an accepted technology decision. |

## Key interaction — workflow step requiring quality and analyst input

```mermaid
sequenceDiagram
  participant O as AGT-01 Orchestrator
  participant T as AGT-02 Transition Policy
  participant G as AGT-10 Quality Gate Coordinator
  participant Q as Quality Engine
  participant H as AGT-11 Human Checkpoint Manager
  participant S as AGT-03 State Repository
  O->>S: Load versioned workflow state
  O->>G: Request assessment for pinned process/evidence
  G->>Q: Evaluate snapshot
  Q-->>G: Findings + deterministic rule outcomes
  G-->>O: Gate facts with provenance
  O->>T: Evaluate next transition
  T-->>O: Block / continue / require analyst decision
  opt Analyst checkpoint required
    O->>H: Create checkpoint
    H->>S: Persist checkpoint and pause state
  end
```

## Data and trust boundaries

- Every operation carries actor, project, correlation and expected-state context.
- Model output, tool proposals and retrieved source content are untrusted.
- Tool authorization is rechecked at execution, not only when a proposal is generated.
- Workflow state, checkpoint decisions and events are durable; browser/chat state is not authoritative.
- Quality Engine owns assessments; Project Memory owns knowledge lifecycle; AI Gateway owns provider integration.

## Deferred choices

Workflow library/graph representation, checkpoint serialization, event delivery, tool catalog, recovery schedules and ranking weights require implementation evidence. Do not freeze them in this L4 baseline.

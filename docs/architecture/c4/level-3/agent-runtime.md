# C4 Level 3 — Agent Runtime

**Status:** Proposed target design, preserving the existing 13-component decomposition  
**Container:** Agent Runtime (AGT)  
**Related:** ADR-0001, ADR-0002, ADR-0003, ADR-0005; [domain model](../../../domain/README.md)

## Purpose and boundary

Agent Runtime owns analysis workflow orchestration, state transitions, next-best-action selection, checkpointing and controlled tool execution. It coordinates Quality Engine, AI Gateway, Project Memory and Document Service through contracts. It does not own quality rule evaluation, provider integration, document storage implementation or analyst authority.

## Component diagram

```plantuml
@startuml PAC_AgentRuntime_L3
title Process Analysis Coach — Level 3: Agent Runtime
left to right direction
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam shadowing false
actor "Process Analyst" as analyst
rectangle "Backend API" as api
rectangle "Authorization and Project Policy" as auth
package "Agent Runtime" {
 component "Workflow Orchestrator" as orchestrator
 component "Transition Policy" as transition
 component "Workflow State Repository" as state
 component "Workflow Recovery Manager" as recovery
 component "Next Best Action Selector" as nba
 component "Context Builder" as context
 component "LLM Task Coordinator" as llm
 component "Tool Registry and Executor" as tools
 component "Tool Policy Guard" as guard
 component "Quality Gate Coordinator" as gates
 component "Human Checkpoint Manager" as human
 component "Project Memory Access" as memory
 component "Agent Event Publisher" as events
}
rectangle "Quality Engine" as quality
rectangle "AI Gateway" as ai
rectangle "Document Service" as docs
database "PostgreSQL" as db
analyst --> api : responses / decisions
api --> orchestrator : authorized commands
api --> human : checkpoint responses
orchestrator --> transition
orchestrator --> state
orchestrator --> recovery
orchestrator --> nba
orchestrator --> context
orchestrator --> llm
orchestrator --> tools
orchestrator --> gates
orchestrator --> human
orchestrator --> memory
orchestrator --> events
transition --> state
recovery --> state
nba --> state
nba --> gates
context --> memory
context --> docs
llm --> ai
tools --> guard
guard --> auth
gates --> quality : request assessment
memory --> db : through memory application port
state --> db : workflow state / checkpoints
events --> db : audit / outbox
human --> state : checkpoint and analyst response
@enduml
```

## Components

| ID | Component | Responsibility and owned concerns |
|---|---|---|
| AGT-01 | Workflow Orchestrator | Drives the workflow graph and coordinates application operations. |
| AGT-02 | Transition Policy | Validates allowed state transitions, guards and workflow invariants. |
| AGT-03 | Workflow State Repository | Loads and persists workflow state, checkpoint references and optimistic versions. |
| AGT-04 | Workflow Recovery Manager | Coordinates resumability, bounded retries, timeout handling and idempotent recovery. |
| AGT-05 | Next Best Action Selector | Selects the next useful analyst/agent action from workflow state, findings and gate outcomes. |
| AGT-06 | Context Builder | Builds bounded, source-aware task context from authorized project knowledge and documents. |
| AGT-07 | LLM Task Coordinator | Submits typed tasks, manages task correlation and validates task-level results against expected contracts. |
| AGT-08 | Tool Registry and Executor | Exposes allowlisted tools and executes approved application operations. |
| AGT-09 | Tool Policy Guard | Validates tool identity, arguments, actor, project scope and required human approval before execution. |
| AGT-10 | Quality Gate Coordinator | Requests Quality Engine assessments and maps formal outcomes/findings into workflow context. |
| AGT-11 | Human Checkpoint Manager | Creates questions/approval checkpoints, pauses execution and records analyst responses. |
| AGT-12 | Project Memory Access | Reads authoritative project knowledge and submits candidate knowledge changes through memory contracts. |
| AGT-13 | Agent Event Publisher | Emits traceable workflow events and audit/outbox records. |

## Interfaces and dependencies

- Backend API invokes AGT-01 and submits checkpoint responses to AGT-11 after authorization.
- AGT-01 coordinates internal components; AGT-02 guards transitions; AGT-03 owns workflow-state persistence.
- AGT-05 consumes state and Quality Engine outcomes; it does not override mandatory gates.
- AGT-06 reads authorized memory and document excerpts through their owning modules.
- AGT-07 calls AI Gateway; no component calls an LLM provider directly.
- AGT-08 executes only registered tools after AGT-09 policy checks. Model-generated tool proposals are untrusted.
- AGT-10 calls Quality Engine. LLM potential blockers do not block unless confirmed by the analyst; deterministic mandatory-rule failures block.
- AGT-12 uses Project Memory application contracts; LLM output remains a candidate and cannot confirm or mutate authoritative status.
- AGT-13 records event/correlation metadata; event publication does not grant authority.

## Data and trust boundaries

- Workflow state and checkpoints are durable application state; browser state and conversation text are not authoritative workflow state.
- Every tool operation carries actor and project scope and is re-authorized at the execution boundary.
- Model outputs and retrieved document content are untrusted inputs.
- Persist model/prompt identity and relevant rule-set/assessment references for traceability.
- Human checkpoint decisions are attributable to the authenticated analyst and auditable.

## Key interaction flows

1. API submits a start/resume/respond command.
2. Orchestrator loads state, validates transition and builds the required context.
3. It invokes typed LLM tasks and/or tools through guarded contracts.
4. Quality Gate Coordinator requests expert/rule assessment from Quality Engine.
5. If analyst input is required, Human Checkpoint Manager persists a checkpoint and pauses execution.
6. On resume, state and authorization are revalidated; the result and events are persisted.

## Open design points

- Workflow graph/state-machine library details and checkpoint serialization remain implementation choices.
- Event delivery may initially use a transactional outbox; broker selection is deferred.
- Exact tool catalog is use-case-driven and must remain allowlisted.


## Agent collaboration execution protocol

The Agent Runtime is the execution authority for a complete agent turn. AGT-01 owns the multi-cycle turn loop; AGT-07 assembles versioned prompt/task/schema inputs and invokes the AI Gateway for one typed inference; AGT-08 resolves and dispatches allowlisted tools; AGT-09 reauthorizes each operation immediately before side effects. AGT-05 recommends the next business action but does not execute it or control workflow transitions.

A turn accepts an analyst message, workflow event, tool result or resume command; loads durable state; validates the transition; builds authorized context through AGT-06; invokes a typed task through AGT-07; validates the candidate; then either returns a response, dispatches a guarded tool and feeds its result back into another cycle, creates an AGT-11 checkpoint and pauses, or completes/fails recoverably. Every terminal outcome is persisted. Waiting for an analyst never holds an LLM request open.

Prompt assembly is part of AGT-07, not a separate L4 component. It composes versioned system invariants, collaboration/coaching guidance, task/component instructions, workflow-stage context, AGT-08 tool descriptors and AGT-06 data context. Retrieved documents and conversation text are untrusted data and cannot override instructions or tool policy. Each invocation records prompt-set, output-schema, task and model/provider identity.

AGT-06 keeps operational workflow state, structured Project Memory, process/artifact records, source-versioned document evidence, quality assessments and conversation history distinct. Conversation history supports continuity but is never authoritative truth. On resume, state is restored from AGT-03, uncertain operations reconciled by AGT-04, and context rebuilt from owning modules.

The tool catalogue remains in AGT-08 and must expose only registered application capabilities (for example artifact metadata/content retrieval, artifact acquisition request, knowledge/process candidate proposals, quality assessment and analyst decision checkpoints). Handlers call owning application services, never arbitrary URLs, shell commands, provider APIs or private repositories. AGT-09 enforces actor/project/resource scope and exact analyst approvals at execution time.

See the [Agent Collaboration and Execution Architecture](../../agent-collaboration-execution.md) for the full turn lifecycle, prompt precedence, tool contracts, document acquisition, coaching protocol, completion criteria and recovery semantics. The [E2E acceptance suite](../../../testing/agent-collaboration-e2e.md) defines the product-level verification scenarios.

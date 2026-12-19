# C4 diagrams

The diagrams below are the authoritative, version-controlled source. They are embedded in this Markdown file so that documentation remains in Markdown.

The diagrams use **standard PlantUML syntax only**. They do not depend on C4-PlantUML or any remote `!include`, so browser extensions and renderers do not need network access to external diagram libraries. The notation is intentionally C4-inspired: boundaries, actors, containers, components, data stores and relationships are represented with native PlantUML elements.

## Level 1 — System Context

Shows Process Analysis Coach, its users and external systems. This view remains technology-agnostic.

```plantuml
@startuml ProcessAnalysisCoach_Context
title Process Analysis Coach — C4 Level 1: System Context
left to right direction
skinparam packageStyle rectangle
skinparam shadowing false
skinparam defaultTextAlignment center
skinparam ArrowColor #52606D
skinparam rectangle {
  BackgroundColor #F7F9FC
  BorderColor #52606D
}
skinparam actor {
  BorderColor #52606D
}

actor "Process Analyst" as analyst
actor "Platform Administrator" as admin

rectangle "Process Analysis Coach\n(System)" as pac #DCEBFA {
  note bottom
    Guides analysts through a controlled process-analysis workflow;
    manages process knowledge, quality gates and analysis outputs.\n  In the MVP, one analyst is the sole in-app user;\n  process owners and SMEs provide information offline.
  end note
}

rectangle "LLM Provider\n(External system)" as llm #FFF2CC
rectangle "Enterprise Systems\n(External systems)" as enterprise #FFF2CC
rectangle "Identity Provider\n(External system)" as identity #FFF2CC

analyst --> pac : Conducts analysis and\nreviews recommendations
admin --> pac : Administers
pac --> llm : Sends minimized prompts;\nreceives structured outputs
pac --> enterprise : Reads permitted process data\n(API / export)
pac --> identity : Authenticates users\n(OIDC / SAML)

legend right
  |= Element |= Meaning |
  | <back:#DCEBFA>  </back> | Process Analysis Coach |
  | <back:#FFF2CC>  </back> | External system |
  | Actor | Human user |
endlegend
@enduml
```

## Level 2 — Containers

Shows the major runtime applications, services and data stores. The containers communicate responsibilities; some may initially be modules deployed in one backend process.

```plantuml
@startuml ProcessAnalysisCoach_Containers
title Process Analysis Coach — C4 Level 2: Containers
left to right direction
skinparam packageStyle rectangle
skinparam shadowing false
skinparam componentStyle rectangle
skinparam defaultTextAlignment center
skinparam ArrowColor #52606D

actor "Process Analyst" as analyst
actor "Platform Administrator" as admin

package "Process Analysis Coach" #EAF2F8 {
  rectangle "Web Application\n[Next.js, TypeScript]\n\nChat/workspace UI, process views,\nquality dashboard and report review" as web #DCEBFA
  rectangle "Backend API\n[Python, FastAPI]\n\nHTTP boundary, authentication integration,\nrequest validation and application use cases" as api #DCEBFA
  rectangle "Authorization and Project Policy\n[Application module]\n\nEnforces roles, project membership,\nresource scope and policy checks" as authz #DCEBFA
  rectangle "Agent Runtime\n[LangGraph]\n\nWorkflow execution, state transitions,\ncheckpoints, tool coordination and NBA" as agent #DCEBFA
  rectangle "Quality Engine\n[LLM-assisted expert + deterministic rules]\n\nProactive quality findings and formal\nmandatory gates" as quality #DCEBFA
  rectangle "AI Gateway\n[OpenAI-compatible provider adapter]\n\nTask-specific model configuration, structured\noutputs, retries, telemetry and data minimization" as ai #DCEBFA
  rectangle "Document Service\n[Application module]\n\nIngests, extracts, versions and retrieves\nsource documents and metadata" as documents #DCEBFA
  database "Application Database\n[PostgreSQL; optional pgvector]\n\nUsers, projects, process versions, workflow state,\nknowledge, decisions, assessments and audit events" as db #E8F5E9
  database "Document Storage\n[Provider-independent abstraction]\n\nMVP: local filesystem synchronized with\nSharePoint; S3-compatible alternative" as objects #E8F5E9
  rectangle "Background Worker\n[Python worker; optional]\n\nLong-running ingestion, exports\nand asynchronous jobs" as worker #DCEBFA
}

rectangle "LLM Provider\n(External system)" as llm #FFF2CC
rectangle "Enterprise Systems\n(External systems)" as enterprise #FFF2CC
rectangle "Identity Provider\n(External system)" as identity #FFF2CC

analyst --> web : Uses
admin --> web : Administers
note right of web
  MVP: one analyst is the sole in-app user
  for an analysis. Process owners and SMEs
  provide information offline; they are not
  separate in-app users or approvers.
end note
web --> api : HTTPS / JSON
api --> authz : Checks identity, role\nand project permissions
api --> agent : Starts, resumes and queries\nanalysis workflows
api --> documents : Manages authorized\ndocument operations
api --> db : Reads / writes application data

agent --> authz : Checks project scope\nand tool permissions
agent --> quality : Evaluates gates\nand readiness
agent --> ai : Requests interpretation,\nextraction and synthesis
agent --> db : Reads / writes workflow\nand project knowledge
agent --> documents : Retrieves authorized\ndocument context
ai --> llm : Model API (HTTPS)
documents --> objects : Stores / retrieves files
documents --> db : Stores metadata and\nextracted references
worker --> documents : Processes document jobs
worker --> db : Updates job state
api --> identity : OIDC / SAML
api --> enterprise : Reads permitted data\n(API / export)

legend right
  |= Element |= Meaning |
  | <back:#DCEBFA>  </back> | Application container / module |
  | <back:#E8F5E9>  </back> | Data store |
  | <back:#FFF2CC>  </back> | External system |
endlegend
@enduml
```

## Level 3 — Agent Runtime

Shows the internal components and control flow of the agent workflow runtime.

```plantuml
@startuml ProcessAnalysisCoach_AgentRuntime
title Process Analysis Coach — C4 Level 3: Agent Runtime
left to right direction
skinparam packageStyle rectangle
skinparam shadowing false
skinparam componentStyle rectangle
skinparam defaultTextAlignment center
skinparam ArrowColor #52606D

actor "Process Analyst" as analyst

rectangle "Web Application\n[Next.js, TypeScript]" as web #DCEBFA
rectangle "Backend API\n[Python, FastAPI]" as api #DCEBFA
rectangle "Authorization and Project Policy\n[Application module]" as authz #DCEBFA

package "Process Analysis Coach" #EAF2F8 {
  package "Agent Runtime — LangGraph" #DCEBFA {
    component "Workflow Orchestrator\nRuns workflow and coordinates execution" as orchestrator
    component "Transition Policy\nValidates state transitions and invariants" as transition
    component "Workflow State Repository\nLoads and persists state and checkpoints" as state_repo
    component "Workflow Recovery Manager\nRetries, resume, timeouts and idempotency" as recovery
    component "Next Best Action Selector\nSelects the next useful action" as nba
    component "Context Builder\nBuilds bounded, source-aware context" as context
    component "LLM Task Coordinator\nRuns typed tasks and validates results" as llm_tasks
    component "Tool Registry and Executor\nExecutes approved tool calls" as tools
    component "Tool Policy Guard\nChecks permissions, constraints and approvals" as tool_policy
    component "Quality Gate Coordinator\nCoordinates deterministic gate evaluation" as gates
    component "Human Checkpoint Manager\nPauses for input and explicit approval" as human
    component "Project Memory Access\nReads and proposes traceable knowledge updates" as memory
    component "Agent Event Publisher\nEmits traceable workflow and audit events" as events
  }

  rectangle "Quality Engine\n[Deterministic rules]" as quality #DCEBFA
  rectangle "AI Gateway\n[Provider adapter]" as ai #DCEBFA
  rectangle "Document Service\n[Application module]" as documents #DCEBFA
  database "Application Database\n[PostgreSQL]" as db #E8F5E9
}

rectangle "LLM Provider\n(External system)" as llm #FFF2CC

analyst --> web : Provides evidence /\nresponds to checkpoints
web --> api : HTTPS / JSON
api --> authz : Checks caller and\nproject permissions
api --> orchestrator : Starts, resumes and queries\nauthorized workflows
api --> human : Submits analyst response\nor approval
api --> web : Returns state, checkpoint\nand next action

orchestrator --> transition : Validates state transition
orchestrator --> state_repo : Loads / saves checkpoints
orchestrator --> recovery : Coordinates resumable execution
orchestrator --> nba : Requests next best action
orchestrator --> context : Requests task context
orchestrator --> llm_tasks : Runs interpretation\nand synthesis tasks
orchestrator --> tools : Executes approved tool calls
orchestrator --> gates : Requests gate evaluation
orchestrator --> human : Creates / waits for checkpoints
orchestrator --> memory : Reads / proposes knowledge changes
orchestrator --> events : Publishes workflow events

transition --> state_repo : Reads state / persists transition
recovery --> state_repo : Reads checkpoints / records retry state
nba --> state_repo : Reads workflow state
nba --> gates : Consumes gate outcomes
context --> memory : Retrieves confirmed knowledge
context --> documents : Retrieves source excerpts
llm_tasks --> ai : Submits typed model tasks
ai --> llm : Model API (HTTPS)
tools --> tool_policy : Requires policy approval
tool_policy --> authz : Checks user and project permissions
tools --> gates : Invokes authorized assessment
tools --> documents : Invokes authorized document operations
gates --> quality : Evaluates versioned rules
memory --> db : Reads / writes knowledge items
state_repo --> db : Reads / writes checkpoints
events --> db : Persists auditable events
human --> state_repo : Persists checkpoint and response

legend right
  |= Element |= Meaning |
  | Component | Internal agent runtime component |
  | <back:#DCEBFA>  </back> | Application container / boundary |
  | <back:#E8F5E9>  </back> | Data store |
  | <back:#FFF2CC>  </back> | External system |
endlegend
@enduml
```

## Level 3 — Component decompositions

The canonical Level 3 component views are maintained as separate documents:

| L2 container | Level 3 view | Component count |
|---|---|---:|
| Web Application | [WEB](level-3/web-application.md) | 7 |
| Backend API | [API](level-3/backend-api.md) | 6 |
| Authorization and Project Policy | [AUTH](level-3/authorization-project-policy.md) | 5 |
| Agent Runtime | [AGT](level-3/agent-runtime.md) | 13 |
| Quality Engine | [QLT](level-3/quality-engine.md) | 7 |
| AI Gateway | [AI](level-3/ai-gateway.md) | 6 |
| Document Service | [DOC](level-3/document-service.md) | 7 |
| Background Worker (optional) | [WRK](level-3/background-worker.md) | 5 |
| **Total** | **8 container views** | **56 components** |

The component catalogue is available in [component-catalogue.md](component-catalogue.md). Level 4 design coverage is tracked separately and is not implied by the existence of these L3 views.

## Rendering

Render the embedded PlantUML blocks with any compatible PlantUML renderer. No remote includes or additional libraries are required. If exports are needed, generate them from these blocks; do not maintain separate diagram source files.

Keep Level 1 technology-agnostic. Put implementation technologies and runtime responsibilities in Level 2 or the deployment view.

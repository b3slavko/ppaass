# C4 diagrams

The diagrams below are the authoritative, version-controlled source. They are embedded in this Markdown file so that documentation remains in Markdown.

PlantUML is used for these C4 views because it integrates directly with the C4-PlantUML standard library. A PlantUML renderer with network access to the C4-PlantUML includes is required to render them.

## Level 1 — System Context

Shows Process Analysis Coach, its users and external systems. This view remains technology-agnostic.

```plantuml
@startuml ProcessAnalysisCoach_Context
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Context.puml

title Process Analysis Coach — C4 Level 1: System Context

Person(analyst, "Process Analyst", "Leads process discovery and analysis; collaborates with the coach.")
Person(owner, "Process Owner / SME", "Provides operational knowledge and validates process facts and findings.")
Person(admin, "Platform Administrator", "Manages access, configuration and platform operations.")

System(pac, "Process Analysis Coach", "Guides analysts through a controlled process-analysis workflow; manages process knowledge, quality gates and analysis outputs.")

System_Ext(llm, "LLM Provider", "External language-model API used for interpretation, extraction, coaching and synthesis.")
System_Ext(enterprise, "Enterprise Systems", "Optional BPM, ERP, CRM and BI systems providing process context or source data.")
System_Ext(identity, "Identity Provider", "Optional enterprise identity provider for authentication and single sign-on.")

Rel(analyst, pac, "Conducts analysis and reviews recommendations")
Rel(owner, pac, "Supplies facts and validates findings")
Rel(admin, pac, "Administers")
Rel(pac, llm, "Sends minimized prompts; receives structured model outputs")
Rel(pac, enterprise, "Reads permitted process data", "API / export")
Rel(pac, identity, "Authenticates users", "OIDC / SAML")

SHOW_LEGEND()
@enduml
```

## Level 2 — Containers

Shows the major runtime applications, services and data stores. The containers communicate responsibilities; some may initially be modules deployed in one backend process.

```plantuml
@startuml ProcessAnalysisCoach_Containers
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Container.puml

title Process Analysis Coach — C4 Level 2: Containers

Person(analyst, "Process Analyst", "Uses the workspace to conduct and review process analyses.")
Person(owner, "Process Owner / SME", "Provides and validates process knowledge.")
Person(admin, "Platform Administrator", "Manages users and platform configuration.")

System_Boundary(pac, "Process Analysis Coach") {
    Container(web, "Web Application", "Next.js, TypeScript", "Chat/workspace UI, process views, quality dashboard and report review.")
    Container(api, "Backend API", "Python, FastAPI", "HTTP boundary, authentication integration, project-scoped authorization, request validation and workflow API; does not independently orchestrate analysis.")
    Container(authz, "Authorization and Project Policy", "Application module", "Enforces user roles, project membership, resource scope and policy checks for API and agent operations.")
    Container(agent, "Agent Runtime", "LangGraph", "Owns analysis workflow execution, state transitions, checkpoints, tool coordination and Next Best Action.")
    Container(quality, "Quality Engine", "Python rules / policies", "Deterministically evaluates versioned Quality Gates, required evidence, constraints and readiness.")
    Container(ai, "AI Gateway", "Provider adapter", "Centralizes model access, structured outputs, retries, timeouts, usage controls and data minimization.")
    Container(documents, "Document Service", "Application module", "Ingests, extracts, versions and retrieves source documents and their metadata.")
    ContainerDb(db, "Application Database", "PostgreSQL (+ pgvector)", "Users, projects, memberships, process versions, workflow state, knowledge items, decisions, assessments and audit events.")
    ContainerDb(objects, "Document Storage", "S3-compatible object storage", "Original files and generated document artifacts.")
    Container(worker, "Background Worker", "Python worker; optional", "Runs long-running ingestion, exports and other asynchronous jobs.")
}

System_Ext(llm, "LLM Provider", "External language-model API.")
System_Ext(enterprise, "Enterprise Systems", "Optional BPM / ERP / CRM / BI systems.")
System_Ext(identity, "Identity Provider", "Optional OIDC / SAML identity service.")

Rel(analyst, web, "Uses")
Rel(owner, web, "Provides and validates information")
Rel(admin, web, "Administers")
Rel(web, api, "Calls", "HTTPS / JSON")
Rel(api, authz, "Checks identity, role and project permissions")
Rel(api, agent, "Starts, resumes and queries analysis workflows")
Rel(api, documents, "Manages authorized document operations")
Rel(api, db, "Reads and writes application data through application services")
Rel(agent, authz, "Checks project scope and tool permissions")
Rel(agent, quality, "Evaluates gates and readiness")
Rel(agent, ai, "Requests interpretation, extraction and synthesis")
Rel(agent, db, "Reads/writes workflow and project knowledge through repositories")
Rel(agent, documents, "Retrieves authorized document context")
Rel(ai, llm, "Calls model API", "HTTPS")
Rel(documents, objects, "Stores and retrieves files")
Rel(documents, db, "Stores metadata and extracted references")
Rel(worker, documents, "Processes asynchronous document jobs")
Rel(worker, db, "Updates job and processing state")
Rel(api, identity, "Delegates authentication", "OIDC / SAML")
Rel(api, enterprise, "Reads permitted data", "API / export")

SHOW_LEGEND()
@enduml
```

## Level 3 — Agent Runtime

Shows the internal components and control flow of the agent workflow runtime.

```plantuml
@startuml ProcessAnalysisCoach_AgentRuntime
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Component.puml

title Process Analysis Coach — C4 Level 3: Agent Runtime

Person(analyst, "Process Analyst", "Provides evidence, answers questions and approves proposed changes.")

System_Boundary(pac, "Process Analysis Coach") {
    Container(web, "Web Application", "Next.js, TypeScript", "Workspace and analyst interaction.")
    Container(api, "Backend API", "Python, FastAPI", "Application boundary, authorization-aware workflow API and checkpoint response endpoint.")
    Container(authz, "Authorization and Project Policy", "Application module", "Enforces project membership, resource scope and tool permissions.")

    Container_Boundary(agent, "Agent Runtime — LangGraph") {
        Component(orchestrator, "Workflow Orchestrator", "LangGraph", "Runs the analysis workflow, coordinates steps and owns execution order.")
        Component(transition, "Transition Policy", "Application component", "Validates permitted state transitions and enforces workflow invariants.")
        Component(state_repo, "Workflow State Repository", "Repository interface", "Loads and persists workflow state, pending checkpoints and checkpoint versions.")
        Component(recovery, "Workflow Recovery Manager", "Application component", "Handles resumable execution, bounded retries, timeout outcomes and idempotency keys for side-effecting steps.")
        Component(nba, "Next Best Action Selector", "Decision component", "Selects the next useful action from workflow state, gate results and unresolved items.")
        Component(context, "Context Builder", "Application component", "Builds bounded, source-aware context for each model task.")
        Component(llm_tasks, "LLM Task Coordinator", "Application component", "Defines typed model tasks and validates structured results before returning them.")
        Component(tools, "Tool Registry and Executor", "Application component", "Exposes approved tools, validates arguments and executes calls under policy.")
        Component(tool_policy, "Tool Policy Guard", "Application component", "Checks user/project authorization, tool allowlists, input constraints and approval requirements before execution.")
        Component(gates, "Quality Gate Coordinator", "Application component", "Requests deterministic gate evaluation and translates results into workflow signals.")
        Component(human, "Human Checkpoint Manager", "Application component", "Pauses for analyst input, confirmation or explicit approval; records who responded and what was approved.")
        Component(memory, "Project Memory Access", "Application component", "Reads and proposes updates to structured project knowledge with provenance.")
        Component(events, "Agent Event Publisher", "Application component", "Emits traceable workflow, decision, checkpoint and tool-execution events.")
    }

    Container(quality, "Quality Engine", "Deterministic rules", "Evaluates versioned Quality Gates.")
    Container(ai, "AI Gateway", "Provider adapter", "Centralized model access, schema validation and usage controls.")
    Container(documents, "Document Service", "Application module", "Retrieves document content and metadata.")
    ContainerDb(db, "Application Database", "PostgreSQL", "Workflow checkpoints, project knowledge, assessments and audit events.")
}

System_Ext(llm, "LLM Provider", "External language-model API.")

Rel(analyst, web, "Provides evidence / responds to checkpoints")
Rel(web, api, "HTTPS / JSON")
Rel(api, authz, "Checks caller and project permissions")
Rel(api, orchestrator, "Starts, resumes and queries authorized workflows")
Rel(api, human, "Submits analyst response or approval to a pending checkpoint")
Rel(api, web, "Returns workflow state, pending checkpoint and next action")

Rel(orchestrator, transition, "Requests state transition validation")
Rel(orchestrator, state_repo, "Loads and saves checkpoints")
Rel(orchestrator, recovery, "Coordinates resumable execution")
Rel(orchestrator, nba, "Requests next best action")
Rel(orchestrator, context, "Requests task context")
Rel(orchestrator, llm_tasks, "Runs interpretation and synthesis tasks")
Rel(orchestrator, tools, "Executes approved tool calls")
Rel(orchestrator, gates, "Requests gate evaluation")
Rel(orchestrator, human, "Creates and waits for human checkpoints")
Rel(orchestrator, memory, "Reads / proposes knowledge changes")
Rel(orchestrator, events, "Publishes workflow events")

Rel(transition, state_repo, "Reads current state and persists validated transition")
Rel(recovery, state_repo, "Reads checkpoints and records retry / resume state")
Rel(nba, state_repo, "Reads workflow state")
Rel(nba, gates, "Consumes gate outcomes")
Rel(context, memory, "Retrieves confirmed and relevant knowledge")
Rel(context, documents, "Retrieves source excerpts")
Rel(llm_tasks, ai, "Submits typed model tasks")
Rel(ai, llm, "Calls model API", "HTTPS")
Rel(tools, tool_policy, "Requires policy approval before execution")
Rel(tool_policy, authz, "Checks project and user permissions")
Rel(tools, gates, "Invokes quality assessment when authorized")
Rel(tools, documents, "Invokes document operations when authorized")
Rel(gates, quality, "Evaluates versioned rules")
Rel(memory, db, "Reads / writes knowledge items")
Rel(state_repo, db, "Reads / writes workflow checkpoints")
Rel(events, db, "Persists auditable events")
Rel(human, state_repo, "Persists pending checkpoint and analyst response")

SHOW_LEGEND()
@enduml
```

## Rendering

Render the embedded PlantUML blocks with a PlantUML renderer that can access the C4-PlantUML includes. If exports are needed, generate them from these blocks; do not maintain separate diagram source files.

Keep Level 1 technology-agnostic. Put implementation technologies and runtime responsibilities in Level 2 or the deployment view.

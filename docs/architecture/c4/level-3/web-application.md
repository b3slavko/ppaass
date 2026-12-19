# C4 Level 3 — Web Application

**Status:** Proposed target design, aligned with approved MVP decisions  
**Container:** Web Application (WEB)  
**Related:** ADR-0001, ADR-0003, ADR-0005; [domain model](../../../domain/README.md)

## Purpose and boundary

The browser application is the analyst's workspace. In the MVP, one analyst is the sole in-app user for an analysis. Process owners and SMEs may supply information offline; they are not separate application users or approvers in this scope. The web application presents information and captures analyst intent; it is not authoritative for workflow, authorization, knowledge confirmation or quality decisions.

## Component diagram

```plantuml
@startuml PAC_WebApplication_L3
title Process Analysis Coach — Level 3: Web Application
left to right direction
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam shadowing false
actor "Process Analyst" as analyst
rectangle "Backend API" as api
package "Web Application" {
 component "Workspace Shell" as shell
 component "Conversation Panel" as chat
 component "Artifact View Host" as host
 component "Process Model View" as process
 component "Findings and Quality View" as quality
 component "Evidence Viewer" as evidence
 component "API Client" as client
}
analyst --> shell
shell --> chat
shell --> host
host --> process
host --> quality
host --> evidence
chat --> client
process --> client
quality --> client
evidence --> client
client --> api : HTTPS / JSON
@enduml
```

## Components

| ID | Component | Responsibility and owned concerns |
|---|---|---|
| WEB-01 | Workspace Shell | Full-viewport application shell, analyst/project context, navigation and active artifact selection. |
| WEB-02 | Conversation Panel | Displays agent messages, captures analyst messages and presents clarification/approval checkpoints. |
| WEB-03 | Artifact View Host | Hosts and switches the selected artifact view without duplicating domain state. |
| WEB-04 | Process Model View | Presents process versions, activities, roles and relationships returned by the API. |
| WEB-05 | Findings and Quality View | Presents findings, assessment outcomes, blocking reasons and proposed improvements with status distinctions. |
| WEB-06 | Evidence Viewer | Displays authorized source references, excerpts, version/fingerprint and provenance metadata. |
| WEB-07 | API Client | Encapsulates API contracts, request correlation, cancellation, response validation and transport error mapping. |

## Interfaces and dependencies

- WEB-01 composes WEB-02 and WEB-03; WEB-03 selects WEB-04, WEB-05 or WEB-06.
- Views use WEB-07; views do not call Backend API directly.
- WEB-07 communicates with Backend API over authenticated HTTPS/JSON.
- The API is the authority for project scope, workflow state, permissions and persisted artifacts.
- The UI may keep ephemeral presentation state (selected view, draft text, expanded panels), but must not treat it as durable project state.
- The browser never receives provider credentials, direct database access or storage-provider credentials.

## Data and trust boundaries

- Treat all API data and all user/document text as untrusted display content; encode safely and avoid executing embedded markup or instructions.
- Render LLM suggestions distinctly from analyst-confirmed facts and formal rule outcomes.
- Display provenance and uncertainty wherever available; never infer missing evidence.
- Approval controls submit explicit analyst intent; the server rechecks authorization and current state.
- Do not persist sensitive source content in browser storage by default. Session and cache policy is a separate security decision.

## Key interaction flows

1. Analyst opens a project; API returns authorized workspace state.
2. Analyst sends a message or submits a checkpoint; API Client sends a command with correlation context.
3. UI refreshes from the authoritative response/read model rather than predicting a committed transition.
4. Analyst opens an artifact; the view requests the relevant project-scoped data and evidence references.
5. For an approval, the UI explains the decision and consequences; the backend validates actor, scope, state and policy before accepting it.

## Open design points

- Final frontend state-management and component-library choices remain implementation decisions.
- Accessibility and keyboard interaction need validation during implementation; this architecture makes no conformance claim.
- Exact API DTOs and caching behavior are deferred to API contract design.

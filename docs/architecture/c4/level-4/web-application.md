# C4 Level 4 — Web Application

**Status:** Proposed implementation-neutral design  
**L2 container:** Web Application (WEB)  
**L3 source:** [web-application.md](../level-3/web-application.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0003, ADR-0005

## Design boundary

This view decomposes the seven WEB components into logical UI modules, state boundaries and client contracts. It does not select a frontend state library, component framework, routing scheme or browser persistence mechanism. The browser is a presentation and intent-capture boundary; server-side application contracts remain authoritative. MVP scope is one analyst per analysis.

## Logical module view

```mermaid
flowchart TB
  Analyst --> Shell[WEB-01 Workspace Shell]
  Shell --> Conversation[WEB-02 Conversation Panel]
  Shell --> Host[WEB-03 Artifact View Host]
  Host --> Process[WEB-04 Process Model View]
  Host --> Findings[WEB-05 Findings and Quality View]
  Host --> Evidence[WEB-06 Evidence Viewer]
  Conversation --> Client[WEB-07 API Client]
  Process --> Client
  Findings --> Client
  Evidence --> Client
  Client --> API[Backend API]
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **WEB-01 Workspace Shell** | Composition root: workspace frame, project/session context header, navigation state, notification/status region. Input: authenticated workspace read model and user navigation intent. Output: selected artifact key and child-view context. | Loads authoritative workspace state through WEB-07; keeps only ephemeral selection/layout state locally. A project/session switch resets stale view state. It does not authorize or mutate workflow state. |
| **WEB-02 Conversation Panel** | Message timeline, composer, pending-send state, checkpoint/question renderer and response composer. Contract: submit analyst message or explicit checkpoint response; consume ordered conversation/checkpoint DTOs. | Submit → API Client → typed result → refresh timeline. Distinguishes agent suggestion, analyst statement, formal gate and confirmed fact. Retries use request correlation/idempotency metadata; no client-side claim that a command committed before server confirmation. |
| **WEB-03 Artifact View Host** | View registry keyed by stable artifact kind; active-view selector; lifecycle boundary for mounting/unmounting artifact views. Contract: `select(artifactKind, resourceRef)`. | Allows only registered view kinds; passes project-scoped references, not provider/storage identifiers. Switching views does not create duplicate domain state or imply approval. |
| **WEB-04 Process Model View** | Process/version summary, activity list/graph presentation, role/assignment renderer and draft/published status presentation. Contract: read process-version DTO; submit explicit process-edit commands only when exposed by an authorized use case. | Renders immutable version identity and status from server. Edits are commands with expected version; stale writes surface conflict rather than local overwrite. |
| **WEB-05 Findings and Quality View** | Finding list/detail, severity/status filters, assessment summary, rule-result table and analyst disposition controls. Contract: read findings/assessment; submit finding confirmation/rejection or remediation intent as explicit commands. | Visually separates LLM candidate findings, analyst-confirmed findings and deterministic rule outcomes. Model-only potential blockers are not rendered as formal blockers; mandatory-rule FAIL remains blocking regardless of finding rejection. |
| **WEB-06 Evidence Viewer** | Evidence reference resolver UI, source/version/location header, excerpt renderer and unavailable/unauthorized state. Contract: request an authorized evidence reference; render excerpt and provenance metadata. | Does not construct provider URLs or fetch object storage directly. Displays exact source version/location; unavailable or denied evidence is explicit and never silently replaced by a newer version. |
| **WEB-07 API Client** | Typed request functions, DTO validators, correlation/idempotency metadata, cancellation controller and transport-error mapper. Contract: stable application API operations over authenticated HTTPS/JSON. | Validates response shape before handing data to views; maps 401/403/404/409/validation/5xx to safe UI errors. No secrets, direct database access, LLM provider calls or durable business state in browser. |

## Key interaction — analyst submits a checkpoint response

```mermaid
sequenceDiagram
  actor Analyst
  participant Panel as WEB-02 Conversation Panel
  participant Client as WEB-07 API Client
  participant API as Backend API
  participant Runtime as Agent Runtime
  Analyst->>Panel: Submit explicit response
  Panel->>Client: checkpoint response + correlation
  Client->>API: authenticated command
  API->>Runtime: authorized response use case
  Runtime-->>API: accepted result / typed failure
  API-->>Client: authoritative response
  Client-->>Panel: validated DTO
  Panel->>Panel: refresh timeline and checkpoint state
```

## Cross-cutting constraints

- Treat all user, document and API text as untrusted display data; encode safely and never execute embedded markup/instructions.
- No sensitive source text or credentials in browser persistence by default.
- All approvals are explicit analyst intent and revalidated by the server.
- Accessibility, keyboard behavior and screen-reader semantics require implementation-time testing; this design makes no conformance claim.

## Deferred choices

Frontend framework/library versions, state-management approach, component library, route structure, streaming transport, cache policy, offline behavior and exact DTO schemas remain open for the implementation design. See [UX baseline](../../../ux/README.md).

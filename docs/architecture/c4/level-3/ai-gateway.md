# C4 Level 3 — AI Gateway

**Status:** Proposed target design aligned with accepted ADR-0005  
**Container:** AI Gateway (AI)  
**Related:** ADR-0001, ADR-0002, ADR-0003, ADR-0005

## Purpose and boundary

AI Gateway centralizes model configuration and OpenAI-compatible provider integration. It routes typed task requests to a configured model, normalizes/validates responses and provides telemetry. It does not own domain decisions, workflow sequencing, tool execution or spend/token enforcement.

## Component diagram

```plantuml
@startuml PAC_AIGateway_L3
title Process Analysis Coach — Level 3: AI Gateway
left to right direction
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam shadowing false
rectangle "Agent Runtime / Quality Engine / other task clients" as clients
package "AI Gateway" {
 component "Task Model Configuration" as config
 component "Provider Capability Registry" as capabilities
 component "Request Router" as router
 component "OpenAI-compatible Provider Adapter" as adapter
 component "Response Normalizer and Validator" as validator
 component "AI Observability and Secret Manager" as observe
}
rectangle "Configured OpenAI-compatible Provider" as provider
clients --> router : typed task request
router --> config : task/model configuration
config --> capabilities : capability validation
router --> adapter : normalized provider request
adapter --> provider : OpenAI-compatible API
provider --> adapter : model response
adapter --> validator
validator --> clients : validated task result
router --> observe
adapter --> observe
validator --> observe
@enduml
```

## Components

| ID | Component | Responsibility and owned concerns |
|---|---|---|
| AI-01 | Task Model Configuration | Stores model selection and supported reasoning-effort/temperature settings per task type or requesting component. |
| AI-02 | Provider Capability Registry | Represents configured provider models and their supported parameters; detects unsupported configuration rather than silently ignoring it. |
| AI-03 | Request Router | Selects the configured model for a task, applies request policy and correlates the invocation. |
| AI-04 | OpenAI-compatible Provider Adapter | Translates stable application requests/responses to the configured provider's OpenAI-compatible API. |
| AI-05 | Response Normalizer and Validator | Normalizes provider responses and validates structured output/schema before returning it to the caller. |
| AI-06 | AI Observability and Secret Manager | Handles provider secrets/configuration references, request telemetry, usage/cost observation and correlation without enforcing cost/token quotas. |

## Interfaces and dependencies

- Agent Runtime, Quality Engine and other authorized task clients submit typed task contracts to AI-03.
- AI-01 supplies per-task model configuration; AI-02 validates model and parameter capabilities.
- AI-04 is the only component that communicates with the external provider.
- AI-05 returns a normalized result or typed failure; domain validation remains with the calling module.
- AI-06 provides secret references and records provider/model/task/prompt/schema identity, latency, usage and errors.
- Tool execution remains in Agent Runtime. The gateway never executes model-proposed tools or authorizes actions.

## Data and trust boundaries

- Provider credentials are held in a secret-management/configuration boundary and never exposed to the browser or prompts.
- Requests apply data minimization and redaction before leaving the application trust boundary.
- Provider output is untrusted candidate material and must be validated by the caller before domain use.
- No central cost limits, token limits, quotas or budget enforcement are implemented. Usage/cost telemetry is observational only.
- Reasoning effort and temperature are configured only where supported by the selected model; unsupported settings produce explicit configuration errors.

## Key interaction flows

1. Client submits a typed task and task identity.
2. Router loads task-specific model configuration and validates capabilities.
3. Request is minimized/normalized and sent through the provider adapter.
4. Provider response is normalized and schema-validated.
5. Result or typed failure is returned; telemetry records safe metadata and usage information.

## Open design points

- Provider-specific capability discovery may be incomplete; maintain an explicit tested capability profile.
- Secret manager implementation and deployment integration are not fixed here.
- Retry policy must be bounded and must not blindly retry non-idempotent operations.

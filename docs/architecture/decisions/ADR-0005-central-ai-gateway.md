# ADR-0005: Central AI Gateway with OpenAI-compatible provider integration

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision date:** 2026-12-19
- **Decision owner:** Project owner
- **Related:** Agent Runtime, Quality Engine, data protection, observability

## Context

The application uses language models for tasks such as extraction, interpretation, process-quality analysis, coaching and synthesis. Direct model-provider calls scattered across modules would couple application logic to provider APIs and make model configuration, validation and observability inconsistent.

The MVP needs a simple way to select suitable models for different task types without introducing a broad AI governance or cost-control subsystem. Model-generated tool suggestions must never bypass application authorization or execution policy.

## Decision

Route all model access through a central **AI Gateway**, implemented initially as an internal application module.

### Provider integration

- Integrate with providers exposing an **OpenAI-compatible API**.
- Keep provider-specific connection details, endpoints and credentials in configuration/secrets, not in application business logic.
- The gateway isolates the application from provider-specific SDKs and protocol details to the extent supported by the compatibility interface.

### Model configuration

- Configure model selection separately for each task type/application component (for example, Quality Engine analysis versus memory extraction).
- A task may select only from the models made available by the configured provider.
- Allow configuration of **reasoning effort** and **temperature** for each task/model configuration, where the selected model supports those parameters.
- Do not assume every model supports the same parameter set. The gateway must validate configuration against the selected model's supported capabilities and report unsupported settings clearly.
- Model and task configuration must be centrally managed and traceable.

### Gateway responsibilities

The gateway is responsible for:

- routing requests to the configured provider/model for the requesting task;
- translating the application's stable request contract to the OpenAI-compatible provider interface;
- request/response normalization and schema validation;
- structured-output handling where supported;
- timeouts, bounded retries and error normalization;
- usage/cost telemetry and request correlation;
- recording provider, model, task configuration and relevant prompt/schema versions;
- secure provider configuration and secret handling;
- applying baseline data minimization and redaction requirements.

**No central cost or token limits, quotas, or budget enforcement are introduced.** Usage and cost may be observed for diagnostics and later evaluation, but the gateway does not block requests based on spend or token consumption.

The gateway is a technical integration and configuration layer. It does not own domain decisions made by the Quality Engine and does not decide the next workflow action owned by the Agent Runtime.

### Tool execution and authority boundary

Tool execution remains a separate Agent Runtime responsibility. Model output may propose a tool call, but the Tool Registry and Tool Policy Guard must validate the tool allowlist, arguments, user identity, project scope and any required human approval before execution. The AI Gateway never executes tools or grants permissions.

Models must not approve business decisions, override Quality Gates or perform privileged actions outside the Agent Runtime's authorization and approval flow.

## Alternatives considered

1. **Direct provider SDK calls in each module** — rejected because this duplicates integration code and makes model configuration and validation inconsistent.
2. **External enterprise AI gateway product** — deferred until enterprise governance or operational needs justify it.
3. **Internal gateway using an OpenAI-compatible provider interface** — selected as a simple, portable approach that supports task-specific model configuration.

## Consequences

### Positive

- Provider integration is isolated behind one application boundary.
- Different task types can use models suited to their needs.
- Model selection and reasoning/temperature settings can be adjusted without changing domain logic.
- The application retains traceability of model and prompt configuration.
- No premature cost-control subsystem is required.
- Model suggestions cannot directly authorize privileged application actions.

### Negative / risks

- OpenAI compatibility does not guarantee identical behavior or support for every model parameter across providers.
- The gateway must maintain a capability-aware configuration and validation boundary.
- Without cost/token limits, operational spend must be monitored externally or reviewed through telemetry.
- The gateway is a critical dependency and must be observable.

## Guardrails

- Never expose API keys to the browser or store them in source control.
- Do not send secrets or unnecessary personal/confidential data to the model.
- Treat retrieved documents and user-provided content as untrusted input, not instructions.
- Validate model output against schemas and domain rules before acting on it.
- Use bounded retries; do not retry non-idempotent operations blindly.
- Record provider/model identity and relevant task, prompt and schema versions for reproducibility, subject to privacy and retention policy.
- Validate configured reasoning-effort and temperature parameters against the selected model's supported capabilities.
- Require authorization and policy checks at the tool execution boundary; never trust a model-generated tool request as authorization.
- Require explicit, auditable human approval for actions designated as high impact by product policy.

## Revisit when

Revisit this decision if OpenAI-compatible integration proves insufficient for required provider capabilities, or if enterprise requirements introduce managed AI gateway needs, regional processing constraints, contractual controls, formal cost/token budgets or more advanced provider routing.

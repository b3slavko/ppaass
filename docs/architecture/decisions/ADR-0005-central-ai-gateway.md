# ADR-0005: Central AI Gateway and provider adapter

- **Status:** Proposed
- **Date:** 2026-12-18
- **Decision owners:** Project architecture stakeholders
- **Related:** Agent Runtime, data protection, observability

## Context

The application may use language models for extraction, interpretation, coaching and synthesis. Direct model-provider calls scattered across modules would couple business logic to vendor APIs and make it difficult to apply consistent security, observability, usage and reliability controls. Model-generated tool suggestions must also not bypass application authorization or execution policy.

## Decision

Route all model access through a central **AI Gateway** implemented initially as an internal application module with a provider adapter.

The gateway is responsible for:

- provider and model selection through configuration;
- request/response normalization and schema validation;
- structured-output handling;
- timeouts, bounded retries and error normalization;
- usage and cost telemetry;
- request correlation and trace metadata;
- policy-driven prompt/data minimization and redaction;
- centralized provider configuration and secret handling.

The Agent Runtime and other approved application modules call the gateway contract, not vendor SDKs directly.

Tool execution remains a separate Agent Runtime responsibility. Model output may propose a tool call, but the Tool Registry and Tool Policy Guard must validate the tool allowlist, arguments, user identity, project scope and any required human approval before execution. The AI Gateway never executes tools or grants permissions.

## Alternatives considered

1. **Direct provider SDK calls in each module** — rejected because controls and behavior would be duplicated and inconsistent.
2. **External enterprise AI gateway product** — deferred until governance, scale or provider-management needs justify it.
3. **Internal adapter/gateway module** — selected as the simplest approach that preserves portability and central control.

## Consequences

### Positive

- Provider-specific code is isolated.
- Easier model replacement and controlled experimentation.
- Consistent telemetry, reliability and data-protection policies.
- Structured outputs can be validated at one boundary.
- Model suggestions cannot directly authorize privileged application actions.

### Negative / risks

- The gateway becomes a critical dependency and must be observable.
- A lowest-common-denominator abstraction can hide useful provider capabilities.
- Provider-specific features may require explicit capability extensions.
- Tool policies and approval rules must be maintained separately from model prompts.

## Guardrails

- Never expose API keys to the browser or store them in source control.
- Do not send secrets or unnecessary personal/confidential data to the model.
- Treat retrieved documents and user-provided content as untrusted input, not instructions.
- Validate model output against schemas and domain rules before acting on it.
- Use bounded retries; do not retry non-idempotent operations blindly.
- Record model/provider identifiers and relevant prompt/schema versions for reproducibility, subject to privacy and retention policy.
- Require authorization and policy checks at the tool execution boundary; never trust a model-generated tool request as authorization.
- Require explicit, auditable human approval for actions designated as high impact by product policy.

## Revisit when

A managed AI gateway becomes necessary for enterprise policy enforcement, multi-provider routing, regional processing, contractual controls or operational scale.

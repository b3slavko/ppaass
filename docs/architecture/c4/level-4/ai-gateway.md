# C4 Level 4 — AI Gateway

**Status:** Proposed implementation-neutral design  
**L2 container:** AI Gateway (AI)  
**L3 source:** [ai-gateway.md](../level-3/ai-gateway.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0002, ADR-0003, ADR-0005

## Design boundary

AI Gateway centralizes OpenAI-compatible provider integration and per-task model configuration. It is a technical adapter, not a domain decision-maker. It does not own workflow sequencing, tool execution, Quality Engine policy or cost/token enforcement.

## Logical module view

```mermaid
flowchart LR
  Client[Agent Runtime / Quality Engine] --> Router[AI-03 Request Router]
  Router --> Config[AI-01 Task Model Configuration]
  Config --> Capability[AI-02 Provider Capability Registry]
  Router --> Adapter[AI-04 OpenAI-compatible Provider Adapter]
  Adapter --> Provider[Configured provider API]
  Adapter --> Validator[AI-05 Response Normalizer and Validator]
  Config --> Observe[AI-06 Observability and Secret Manager]
  Adapter --> Observe
  Validator --> Observe
  Validator --> Client
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **AI-01 Task Model Configuration** | Task-type configuration repository, model selector and parameter profile mapper. Contract: task/component identity + environment → selected model and configured reasoning-effort/temperature values. | Selection is explicit per task type/requesting component among models available from configured provider. No automatic business/task routing by domain semantics. Config changes are versioned/auditable; secrets are references, not values. |
| **AI-02 Provider Capability Registry** | Configured model catalogue, capability profile store and parameter compatibility validator. Contract: provider/model + requested parameters → supported capability profile or configuration error. | Reasoning effort and temperature are passed only when supported. Capability profiles may be tested/configured where discovery is incomplete; unsupported parameters fail visibly rather than being silently dropped. |
| **AI-03 Request Router** | Typed task request validator, config resolver, request normalizer and invocation correlator. Contract: task envelope → provider-neutral invocation plan. | Applies task model configuration and request policy; it does not select Next Best Action or execute tools. Data minimization/redaction occurs before crossing provider boundary. |
| **AI-04 OpenAI-compatible Provider Adapter** | Stable provider port implementation, request/response translator, transport client and typed provider-error mapper. Contract: normalized invocation → provider response or typed transport/provider failure. | Only component communicating with provider. Supports OpenAI-compatible API semantics while isolating provider quirks. Retries are bounded and safe for task idempotency; credentials never leave server boundary. |
| **AI-05 Response Normalizer and Validator** | Provider response mapper, structured-output/schema validator and failure classifier. Contract: raw provider response → normalized candidate result or typed invalid-output failure. | Validates schema and finish/error state; does not decide domain truth. Caller remains responsible for domain validation and confirmation. Malformed outputs are not returned as trusted structured data. |
| **AI-06 AI Observability and Secret Manager** | Secret-reference resolver, telemetry event mapper, safe metadata filter and usage/cost observer. Contract: invocation lifecycle + safe metadata → telemetry; provider key reference → runtime secret. | Records provider/model/task/prompt/schema identity, latency, usage, observed cost and errors. No token/cost quotas, budget enforcement or request blocking based on spend. Secrets and sensitive prompts are excluded from telemetry by default. |

## Key interaction — typed task invocation

```mermaid
sequenceDiagram
  participant Client
  participant Router as AI-03 Router
  participant Config as AI-01 Config
  participant Capability as AI-02 Capability Registry
  participant Adapter as AI-04 Provider Adapter
  participant Validator as AI-05 Validator
  participant Observe as AI-06 Observability
  Client->>Router: typed task request
  Router->>Config: resolve task model/parameters
  Config->>Capability: validate capabilities
  Capability-->>Router: supported profile / error
  Router->>Adapter: minimized normalized invocation
  Adapter->>Observe: invocation metadata
  Adapter-->>Validator: raw provider response
  Validator->>Observe: outcome + safe usage metadata
  Validator-->>Client: validated candidate / typed failure
```

## Data and trust boundaries

- Provider credentials are resolved server-side and never sent to the browser or prompt content.
- Provider requests are minimized/redacted; provider responses remain untrusted candidate material.
- All model calls pass through the gateway; tool execution remains in Agent Runtime.
- Usage/cost telemetry is observational only.

## Deferred choices

Provider selection, secret manager implementation, model catalogue refresh, capability test suite, timeout/retry values, streaming and exact telemetry backend remain deployment/implementation choices.

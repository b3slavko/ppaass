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


## Contract records — B4 AI Gateway

These records define the internal AI Gateway collaborators and its external provider/secret/telemetry boundaries. They are logical contracts within the modular monolith; they do not prescribe separate services, SDKs, provider-specific endpoints or concrete persistence technology. Shared operation metadata, identifiers, versioning and failure semantics reuse [B0 Shared Contract Vocabulary](../../contracts/shared-vocabulary.md). Cross-module task invocation aligns with [B3 Agent Runtime](agent-runtime.md#agt-07--llm-task-coordinator-contract) and [B3 Quality Engine](quality-engine.md#qlt-02--llm-quality-analyst-contract).

### Common AI Gateway contract semantics

- Every invocation carries the B0 operation envelope: operation/task identity, project scope where applicable, trusted server-established actor context where applicable, correlation/causation IDs, contract/schema version and requesting component identity. Project scope is not inferred from prompt text.
- The resolved invocation pins task type, requesting component, selected provider/model, configuration version, prompt identity/version, expected output schema/version and capability-profile version when available. These identifiers accompany the result and safe telemetry.
- Task configuration selects a model explicitly for each task/component from the models configured for the selected provider. The Gateway does not choose a business action, infer workflow state or silently substitute a different model.
- Reasoning effort and temperature are optional typed parameters. They are sent only when the selected model capability profile declares support. Unsupported or unknown capability is a visible configuration/validation failure, not silent parameter removal.
- Provider responses, including structured outputs, are untrusted candidate material. Schema validity does not establish domain truth, analyst confirmation, authorization, tool permission or Quality Gate outcome.
- Credentials are resolved only inside the server-side adapter boundary. Secret values never enter configuration records, prompts, returned DTOs, logs, traces or telemetry.
- Usage and cost are observed when returned by the provider; missing values remain unknown. Telemetry does not impose quotas, budgets, cost ceilings or request blocking.
- A timeout after dispatch can have an unknown provider outcome. The caller must reconcile using operation/correlation identity before replaying a side-effecting task; model inference itself is not assumed to be exactly-once. Retry safety and idempotency depend on task semantics and provider support.

### AI-01 — Task Model Configuration contract
\n**Status:** Draft.\n
**Kind/depth:** I / D2. **Authority:** owns versioned per-task model and parameter configuration; does not own provider capability truth or task/business routing.

**Provided operations**
- resolveTaskModel(taskType, requestingComponent, environment) → immutable ResolvedTaskModel containing provider reference, model identifier, configuration version and configured optional parameters.
- publishConfiguration(candidate, expectedVersion) → new configuration version or typed validation/conflict failure; authorized configuration administration is enforced by the owning application boundary.

**Required collaborators:** AI-02 capability validation; provider/model catalogue references from configured provider; versioned configuration repository. AI-06 may observe configuration-change metadata without receiving secrets.

**Invariants and conditions:** exactly one explicit effective selection per task/component/environment scope; no fallback to an unconfigured model; secret material is represented only by a secret reference; reasoning effort/temperature values are preserved as requested until AI-02 validates support. Reads return a consistent configuration version. Writes use optimistic concurrency and are auditable.

**Failures:** NOT_FOUND for missing task configuration; VALIDATION_FAILED for malformed profile; CONFLICT for stale expected version; DEPENDENCY_UNAVAILABLE for unavailable configuration storage; CAPABILITY_UNSUPPORTED when the selected model cannot honor requested parameters.

**Verification:** resolving a configured task returns its pinned model/config version; a stale update conflicts; unsupported reasoning effort is rejected rather than dropped; no secret value appears in the resolved profile.

### AI-02 — Provider Capability Registry contract
\n**Status:** Draft.\n
**Kind/depth:** I / D2. **Authority:** owns the normalized capability view for configured provider/model pairs; it does not select a task model or call the provider for inference.

**Provided operations**
- getModelCapabilities(providerRef, modelId, catalogueVersion) → capability profile and its provenance/freshness state.
- validateParameters(modelRef, requestedParameters) → supported parameter subset and validation result, or typed unsupported/unknown-capability failure.
- refreshCapabilities(providerRef) → refreshed catalogue/profile metadata when a configured discovery or verification mechanism exists.

**Required collaborators:** AI-04 provider metadata/capability probe port where supported; configured capability catalogue and versioned profile store. Manual/configured capability records are permitted where provider discovery is incomplete and must be identified as such.

**Invariants and conditions:** capabilities are scoped to provider plus model and profile version; unsupported parameters are never silently removed; unknown capability is not treated as supported. A profile distinguishes provider-reported, verified and administratively configured facts. Refresh does not alter historical invocation provenance.

**Failures:** NOT_FOUND for unknown model; CAPABILITY_UNKNOWN when support cannot be established; CAPABILITY_UNSUPPORTED for explicit incompatibility; DEPENDENCY_UNAVAILABLE for failed discovery/store access; VALIDATION_FAILED for inconsistent profile metadata.

**Verification:** known supported parameters pass; explicitly unsupported and unknown parameters fail distinctly; a capability refresh creates a new profile version without rewriting prior invocation records.

### AI-03 — Request Router contract
\n**Status:** Draft.\n
**Kind/depth:** I / D2. **Authority:** owns technical request validation, configuration/capability resolution and normalized invocation assembly. It does not own Next Best Action, workflow sequencing, tool execution, domain policy or retry decisions beyond safe transport preparation.

**Provided operations**
- prepareInvocation(taskRequest) → immutable ProviderInvocationPlan with selected model/config/capability versions, normalized parameters, prompt/schema references, safe context envelope and correlation metadata.
- invoke(taskRequest) → normalized gateway result or typed failure by delegating to AI-04 and AI-05.

**Required collaborators:** AI-01 configuration, AI-02 capabilities, AI-04 provider adapter, AI-05 response validation, AI-06 lifecycle telemetry. Callers are authorized owning modules such as Agent Runtime and Quality Engine.

**Preconditions/postconditions:** task type and requesting component are registered; caller supplies typed task payload and expected schema reference; project/resource access is established by the caller and is not inferred from the model. Before provider dispatch, minimize/redact context according to task policy. On success, return only normalized candidate output plus provenance; on failure, return typed status and correlation identity.

**Invariants:** one invocation plan pins all resolved configuration and schema identities; no silent model fallback; no provider credentials in payload; no tools are exposed/executed by the Gateway; prompt content is treated as untrusted data unless explicitly assembled by the trusted caller.

**Failures:** VALIDATION_FAILED, NOT_FOUND (task configuration), CAPABILITY_UNKNOWN, CAPABILITY_UNSUPPORTED, DEPENDENCY_UNAVAILABLE, TIMEOUT, RATE_LIMITED, PROVIDER_FAILURE, INVALID_PROVIDER_OUTPUT and UNKNOWN_OUTCOME after dispatch when completion cannot be established.

**Verification:** identical pinned inputs resolve to an auditable plan; redaction occurs before adapter dispatch; caller correlation and provenance survive both success and failure; router never invokes a tool or changes workflow state.

### AI-04 — OpenAI-compatible Provider Adapter contract
\n**Status:** Draft.\n
**Kind/depth:** E / D1. **Authority:** sole component permitted to communicate with configured model-provider APIs. It translates the provider-neutral invocation port to an OpenAI-compatible protocol and maps provider responses/errors back to normalized transport results.

**Provided operations**
- execute(invocation, credentialRef) → raw provider response metadata/body under bounded response handling, or typed provider/transport failure.
- probeCapabilities(providerRef, modelId) → provider-reported capability metadata only where the configured provider supports a reliable discovery mechanism.

**Required interfaces:** AI-03 supplies a minimized, validated ProviderInvocationPlan; AI-02 consumes optional capability probe results; AI-06 receives safe invocation lifecycle/usage metadata. Secret resolution is performed through the server-side secret interface owned/integrated by AI-06.

**Provider-neutral request data:** provider reference, model identifier, messages/task payload, optional supported reasoning/temperature parameters, response-format/schema request where supported, timeout policy, correlation identity and idempotency/reconciliation metadata. Provider-specific extensions remain adapter-internal and must not leak into domain/application contracts.

**Response data:** raw response envelope, provider/model identity, provider request identifier when available, finish/termination metadata, usage fields when returned, and response timing. The adapter does not certify schema or semantic validity.

**Preconditions/postconditions:** provider is configured and credential reference resolves; outbound request is minimized and does not contain secret material. Adapter is the only provider network boundary. A completed transport response is returned without claiming domain validity. A timeout after dispatch is reported as UNKNOWN_OUTCOME if completion cannot be determined.

**Failures:** AUTHENTICATION_FAILED, RATE_LIMITED, PROVIDER_REJECTED, PROVIDER_UNAVAILABLE, TIMEOUT, NETWORK_FAILURE, RESPONSE_TOO_LARGE, UNSUPPORTED_PROTOCOL_FEATURE and UNKNOWN_OUTCOME. Provider error bodies are sanitized before propagation.

**Security/reliability:** TLS and server-side secret handling are mandatory; credentials are never logged or returned. Retries are bounded and apply only when the failure and task semantics make replay safe; no assumption of provider-side exactly-once execution. Adapter-level retries must preserve the same operation/correlation identity and expose attempt metadata safely.

**Observability/versioning:** record adapter/protocol version, provider/model, provider request ID where available, latency, outcome and returned usage; do not record raw prompts, completions, credentials or sensitive content by default. Configuration and provider protocol versions are pinned where available.

**Verification:** a compatible provider request is translated without provider-specific fields leaking to callers; invalid credentials produce sanitized typed failure; timeout after dispatch yields unknown outcome rather than an asserted failure-before-execution; secrets never appear in logs or results.

### AI-05 — Response Normalizer and Validator contract
\n**Status:** Draft.\n
**Kind/depth:** I / D2. **Authority:** owns provider-response normalization and structural/schema validation; it does not determine factual correctness, approve findings, persist knowledge or resolve Quality Gates.

**Provided operations**
- normalizeAndValidate(rawResponse, expectedSchemaRef, invocationProvenance) → ValidatedCandidateResult or typed invalid-output/provider-completion failure.
- classifyCompletion(rawResponseMetadata) → normalized completion status and safe usage metadata.

**Required collaborators:** versioned expected schema registry/reference; AI-06 safe telemetry; AI-03 caller for the pinned invocation/schema identity.

**Invariants:** validation uses the exact schema version pinned by the invocation; malformed, truncated, refused or incomplete output is never returned as a valid structured candidate; normalization preserves source model/provider/prompt/schema provenance; successful schema validation is syntactic/structural only. Candidate content remains untrusted and must be validated by the owning domain component.

**Failures:** INVALID_PROVIDER_OUTPUT, SCHEMA_VALIDATION_FAILED, INCOMPLETE_RESPONSE, PROVIDER_REFUSAL, UNSUPPORTED_OUTPUT_FORMAT and DEPENDENCY_UNAVAILABLE for unavailable schema material. Do not silently coerce invalid values into domain facts.

**Verification:** valid structured output maps to a candidate with pinned provenance; wrong schema version or malformed payload fails; a schema-valid but unsupported business assertion remains only a candidate and cannot update domain state by itself.

### AI-06 — AI Observability and Secret Manager contract
\n**Status:** Draft.\n
**Kind/depth:** E / D1. **Authority:** provides server-side secret resolution and safe AI invocation telemetry. It does not own provider selection, authorization policy, domain decisions, cost controls or quota enforcement.

**Provided operations**
- resolveSecret(secretRef, purpose) → short-lived secret material available only to the trusted adapter execution boundary; never serialized into application responses or telemetry.
- recordInvocationEvent(event) → accepted/sanitized telemetry record or typed telemetry failure.
- recordConfigurationEvent(event) → safe configuration lifecycle metadata without secret values.

**Required interfaces:** external secret-management capability (implementation open); telemetry/logging/metrics sink (implementation open); AI-03/AI-04/AI-05 lifecycle metadata producers. Authorization for configuration and secret-reference administration is enforced by the owning server-side application boundary.

**Telemetry envelope:** timestamp, task/component identity, provider/model, configuration and prompt/schema versions, correlation ID, adapter/protocol version, outcome, latency, retry attempt and usage/cost fields only when returned by provider. Project/actor identifiers are included only where operationally necessary and policy permits. Raw prompts, completions, document content, credentials and secret values are excluded by default.

**Invariants:** secret values are never persisted in ordinary configuration, logs, traces or telemetry; secret resolution is purpose-bound and least-privilege; telemetry is observational and cannot reject/block an inference request based on token or cost usage. Missing usage/cost values remain unknown, not zero. Telemetry failure does not retroactively change the provider result; delivery/reliability behavior is an open operational policy until Issue #17 resolves retention/audit requirements.

**Failures:** SECRET_NOT_FOUND, SECRET_ACCESS_DENIED, SECRET_PROVIDER_UNAVAILABLE, TELEMETRY_REJECTED, TELEMETRY_UNAVAILABLE and VALIDATION_FAILED. Secret resolution failure prevents provider dispatch; telemetry failure is surfaced to operational monitoring without leaking sensitive content.

**Security/reliability/versioning:** rotate secrets through the secret provider without exposing values to callers; use secret references and provider/version metadata; telemetry writes use stable event/correlation identity where supported to avoid duplicate counting. Retention, deletion, redaction and telemetry-outage policy remain subject to Phase 0 Issue #17.

**Verification:** adapter receives secret material only in trusted execution context; telemetry contains safe metadata but no prompt/response/credential; observed cost never triggers a quota block; telemetry outage does not fabricate inference failure or success.

### B4 open decisions retained

- Secret-manager product/protocol, rotation cadence and break-glass procedure.
- Provider capability discovery reliability and governance of manually configured capability profiles.
- Exact provider-compatible protocol subset, structured-output/streaming support and provider-specific extension handling.
- Telemetry backend, retention/deletion, redaction policy and behavior during telemetry/audit sink outage (coordinate with Issue #17 and AUTH-05).
- Concrete timeout, retry/backoff, response-size and cancellation policy; reconcile unknown outcomes according to task semantics.
- Exact prompt/schema registry and configuration storage implementation.

No item above is silently resolved by these contracts. No quota, cost ceiling, budget enforcement, new deployment boundary or provider-specific domain contract is introduced.

# Agent Collaboration and Execution Architecture

- **Status:** Proposed architecture specification for review
- **Tracking:** [Issue #39](https://github.com/b3slavko/ppaass/issues/39)
- **Dependency:** [B3 cross-module contracts, Issue #37 / PR #38](https://github.com/b3slavko/ppaass/pull/38)
- **Product baseline:** [MVP analyst journey](../ux/README.md)
- **Related decisions:** ADR-0001 through ADR-0005
- **Component inventory:** Existing 56 L4 components; no new L3/L4 component is introduced.

## 1. Product outcome

Process Analysis Coach enables exactly one analyst per MVP analysis to collaborate continuously with an LLM-powered process-analysis expert and produce a structured, evidence-traceable assessment of one bounded business process.

The agent is an active expert and coach, not a passive chatbot or form wizard. It elicits scope and facts, asks focused questions, structures candidate activities/roles/handoffs/inputs/outputs, proactively finds gaps and contradictions, requests permissioned documents, explains evidence-linked findings, invokes formal quality assessment and recommends a useful next action.

The analyst supplies information, resolves ambiguity, confirms/rejects knowledge candidates and makes every analysis decision. The model cannot confirm facts, resolve disputes, authorize access, execute privileged operations or override deterministic Quality Gates.

### 1.1 Requirements traceability and original System Prompt

The full original System Prompt v2 text is not currently stored in the repository and was not available as a file in the accessible project context. This is therefore a traceability assessment against durable project decisions and the recorded prompt requirements, not a verbatim audit of the original text.

| Expected behavior | Authoritative source | Architectural realization |
|---|---|---|
| Expert role and active process-quality analysis | ADR-0002 | QLT-02, AGT-07 |
| Hybrid expert analysis and formal gates | ADR-0002 | QLT-02/05/07, AGT-10, AGT-02 |
| Structured memory, provenance and analyst confirmation | ADR-0003 | AGT-06/12, Project Memory services, AGT-11 |
| Provider-neutral LLM invocation and task model configuration | ADR-0005 | AGT-07 → AI Gateway |
| Continuous conversation, one analyst, four artifact views | docs/ux/README.md | WEB-02..06, API, AGT-01/11 |
| Focused questions, process structuring, evidence-linked findings and NBA | docs/ux/README.md | AGT-05/06/07/10/11/12, QLT, DOC |
| State, checkpoint, recovery and guarded tool execution | AGT L3/L4 and B3 contracts | AGT-01..13, AUTH |
| Detailed coaching protocol, role/personality wording and prompt behavior | Earlier project prompt request and conversation decisions; exact source unavailable | Versioned prompt assets and behavior tests; recover approved original text |

The UX baseline is the most complete durable description of the analyst journey. Add the approved original System Prompt v2 as a versioned source asset when recovered; do not claim verbatim prompt compliance before then.

## 2. Existing component responsibilities

Retain the existing component decomposition. Do not add a separate Prompt Manager, Tool Registry, Conversation Manager or Agent Loop component.

| Concern | Existing owner | Responsibility |
|---|---|---|
| End-to-end workflow and agent-turn lifecycle | AGT-01 Workflow Orchestrator | Coordinates turns, steps, tool cycles, checkpoints, completion and resume |
| Deterministic state transitions | AGT-02 Transition Policy | Evaluates state, formal gates and checkpoint facts |
| Durable execution state | AGT-03 Workflow State Repository | Persists workflow snapshot, pending turn/checkpoint references and optimistic version |
| Failure/restart recovery | AGT-04 Workflow Recovery Manager | Retry eligibility, idempotency, reconciliation and resume |
| Business-level next action | AGT-05 Next Best Action Selector | Selects useful analyst/agent action from state, findings, gates and open questions |
| Context retrieval and assembly | AGT-06 Context Builder | Resolves authorized, bounded, version-pinned context with provenance |
| Prompt assembly and model task | AGT-07 LLM Task Coordinator | Selects/assembles prompt layers, output schema and typed task; invokes AI Gateway; validates candidate result |
| Tool catalogue and dispatch | AGT-08 Tool Registry and Executor | Lists allowlisted descriptors, validates invocation shape and dispatches to owning application services |
| Execution-time policy | AGT-09 Tool Policy Guard | Reauthorizes actor/project/resource and exact approval immediately before side effects |
| Formal quality orchestration | AGT-10 Quality Gate Coordinator | Requests QLT assessment and projects immutable results into workflow facts |
| Analyst checkpoints | AGT-11 Human Checkpoint Manager | Persists pending questions/decisions and validates analyst responses |
| Project knowledge access | AGT-12 Project Memory Access | Queries authoritative knowledge and submits candidates to memory lifecycle |
| Workflow event publication | AGT-13 Agent Event Publisher | Emits durable workflow/audit correlation events |
| Expert quality analysis | QLT-02 LLM Quality Analyst | Finds process problems and improvement opportunities; emits candidates |
| Deterministic quality evaluation | QLT-05 and QLT-07 | Evaluates mandatory rules and composes immutable assessment |
| Document lifecycle and extraction | DOC-01..07 | Stores permissioned source versions and extracts source-located text |
| Model/provider abstraction | AI Gateway | Selects configured model per task and calls provider through adapter |
| Conversation/artifact presentation | WEB-02..06 | Displays messages, requests documents/decisions and presents structured artifacts |

AGT-01 owns the **agent turn loop as workflow execution**. AGT-07 owns a single typed LLM invocation and prompt assembly, not the multi-turn loop. AGT-05 recommends a business action but does not control execution. AGT-08 dispatches tools; AGT-09 makes execution policy decisions.

## 3. Agent turn loop

An agent turn is a bounded execution initiated by an analyst message, workflow event, tool result or explicit resume. It may contain multiple LLM/tool cycles but must terminate in a durable outcome: respond, wait, complete or fail/recover.

~~~mermaid
stateDiagram-v2
    [*] --> ACCEPTED
    ACCEPTED --> LOAD_STATE
    LOAD_STATE --> BUILD_CONTEXT
    BUILD_CONTEXT --> INVOKE_LLM
    INVOKE_LLM --> VALIDATE_RESULT
    VALIDATE_RESULT --> DISPATCH_TOOL: tool proposal
    VALIDATE_RESULT --> PRESENT_RESPONSE: analyst-facing response
    VALIDATE_RESULT --> COMPLETE: completion proposal
    VALIDATE_RESULT --> RECOVERY: invalid/failed result
    DISPATCH_TOOL --> PROCESS_TOOL_RESULT
    PROCESS_TOOL_RESULT --> BUILD_CONTEXT: continue reasoning
    PROCESS_TOOL_RESULT --> WAITING: analyst input required
    PRESENT_RESPONSE --> WAITING: question/checkpoint
    PRESENT_RESPONSE --> COMPLETE: no pending work
    WAITING --> ACCEPTED: analyst response / event
    RECOVERY --> ACCEPTED: safe retry/reconcile
    RECOVERY --> FAILED: terminal failure
    COMPLETE --> [*]
    FAILED --> [*]
~~~

### 3.1 Execution algorithm

1. **Accept trigger.** API submits authenticated analyst input, resume command or internal event. Assign operation, turn and correlation identifiers.
2. **Load state.** AGT-01 loads the versioned AnalysisSession/workflow snapshot, pending checkpoint, active process version, artifact references and last durable turn outcome.
3. **Validate.** AGT-02 checks the command against current state. Authorization is rechecked at owning boundaries. Reject stale versions and invalid transitions.
4. **Build context.** AGT-06 retrieves authorized relevant material, pins exact versions/locations and labels trust/provenance. Context is not just the chat transcript.
5. **Assemble task.** AGT-07 resolves typed task, prompt layers, tool descriptors and output schema. AI Gateway resolves model/reasoning/temperature under ADR-0005.
6. **Invoke LLM.** AGT-07 sends the bounded request through AI Gateway and validates response schema. Model output remains an untrusted candidate.
7. **Interpret candidate.** AGT-01 classifies result as response, proposed tool call, checkpoint request, candidate domain change or completion suggestion. Model-supplied state transitions are never authoritative.
8. **Execute proposed tool.** AGT-08 resolves an allowlisted descriptor and validates arguments. AGT-09 reauthorizes actor, project, resource and exact approval immediately before dispatch. Handler calls the owning module application service.
9. **Process result.** Preserve typed success/failure, side-effect status, exact resource/version refs and correlation. Tool result becomes data in the next context. Continue with another LLM cycle when useful.
10. **Checkpoint.** AGT-11 persists a question/decision with expected workflow version and exact candidate/action refs. AGT-01 persists WAITING state and returns control to UI. No LLM request remains open while waiting.
11. **Persist and publish.** Persist accepted workflow state and events. Never mark a proposed fact/action accepted merely because the model returned it.
12. **Return terminal outcome.** Return analyst-visible message/artifact delta, pending checkpoint, completed status or actionable recoverable/terminal error.

### 3.2 Loop safety

- Enforce an implementation-configurable maximum number of model/tool cycles per turn and a wall-clock deadline to prevent runaway loops. These are execution-safety controls, not user-facing token/cost budgets; ADR-0005 does not introduce cost/token limits.
- On limit/deadline, persist progress and return an explicit continuation/pause or failure outcome; never claim success.
- Retry tools only with idempotency and reconciliation. Never repeat an uncertain non-idempotent side effect blindly.
- Tool calls cannot invoke arbitrary tools recursively outside the AGT-01 loop and AGT-08 allowlist.
- Unknown tool IDs, malformed arguments, stale refs, denied scope or missing approval stop dispatch.
- Documents and tool results may contain prompt injection; treat them as untrusted evidence/data.
- The model cannot self-authorize, expand its tool set, modify workflow state directly or confirm facts.

## 4. Prompt assembly in AGT-07

Prompt assets are versioned source artifacts. AGT-07 assembles the smallest instruction set required for a typed task; it does not load every prompt for every request.

| Layer | Content | Owner/source |
|---|---|---|
| System invariants | Product role, safety, truthfulness, analyst authority, evidence discipline and non-negotiable boundaries | Versioned global agent prompt |
| Collaboration protocol | Coaching style, focused-question behavior, uncertainty language, conversation cadence and analyst-input requests | Versioned agent collaboration prompt |
| Task/component instructions | Task objective, reasoning method and output semantics | AGT-07 task prompt; task owner supplies semantics |
| Workflow-stage instructions | Current stage, purpose, completion conditions and applicable gate context | AGT-01/02 typed workflow context |
| Tool guidance | Tool purpose, use conditions, argument schema, side effects and result semantics | AGT-08 immutable descriptors/schemas |
| Context payload | Process, memory, evidence excerpts, analyst messages and artifact versions | AGT-06; explicitly labelled as data, never instructions |

Higher layers cannot be overridden by lower layers or retrieved content. Document instructions must not change system policy, permissions or tool availability.

### 4.1 Prompt assembly contract

AGT-07 receives task ID/type, caller component, project/session scope, bounded context refs, prompt profile, output schema identity/version, available tool descriptor IDs/versions, correlation/causation and task parameters.

It returns a schema-valid candidate plus:
- task and attempt IDs;
- prompt-set identity and immutable version/digest;
- output schema identity/version;
- model/provider identity and effective supported parameters;
- context/evidence reference manifest (not duplicated sensitive source text);
- correlation/causation and safe invocation outcome metadata.

Prompt templates are version-controlled and deployed as immutable versions. A runtime may cache a resolved version but cannot silently change it during a turn. Every invocation records the exact prompt-set version. Prompt changes require regression evaluation against the E2E and prompt-behavior suite.

The approved original System Prompt v2 must be recovered or re-approved and added as the initial global prompt asset before claiming exact prompt implementation.

## 5. Tool interaction protocol in AGT-08/09

Every tool descriptor declares stable ID/version, purpose/use conditions, input/output schema versions, owning module/operation, query/command and side-effect classification, required capability/resource scope, idempotency/reconciliation behavior, analyst-checkpoint requirement and typed errors.

Tool availability is filtered by trusted actor/project/workflow context. Listing is advisory; authorization is repeated immediately before execution.

### 5.1 MVP logical tool capabilities

These are logical capabilities to register in AGT-08, not new components or a commitment to expose every operation in the first vertical slice.

| Capability | Owning boundary | Purpose/safety |
|---|---|---|
| list_artifacts | Document/Artifact application service | Find project-scoped metadata without disclosing unauthorized existence |
| get_artifact_metadata | DOC-01/02 | Read status, version, type, provenance and extraction status |
| get_artifact_content | DOC-03/07 | Retrieve extracted text for an authorized exact version and bounded location |
| request_artifact | WEB/API + DOC application command via Runtime | Create analyst checkpoint for upload, pasted content or configured repository reference |
| register_uploaded_artifact | DOC-01..07 | Validate upload, store immutable version and initiate extraction |
| search_project_knowledge | Project Memory via AGT-12 | Retrieve versioned knowledge with status/provenance |
| propose_knowledge_item | Project Memory via AGT-12 | Submit unconfirmed fact/assumption/hypothesis with source refs |
| propose_process_change | Process application service | Submit candidate activities, roles, handoffs, inputs/outputs |
| propose_finding | Quality/analysis application service | Submit candidate finding with evidence refs and uncertainty |
| request_quality_assessment | QLT via AGT-10 | Assess pinned process/evidence against explicit rule-set version |
| request_analyst_decision | AGT-11 | Pause for exact confirmation, rejection, clarification or selection |
| get_assessment | QLT application service | Retrieve authorized immutable assessment and gate outcomes |
| update_analysis_artifact | Owning domain service | Apply analyst-authorized edits with expected version; no model-only commit |

The exact catalogue and MVP subset are implementation deliverables. The model receives no raw database, filesystem, shell, arbitrary HTTP or provider-credential access.

### 5.2 Document content acquisition

When the agent needs a procurement policy:
1. AGT-06 checks artifact metadata and authorized project knowledge.
2. If a usable extracted version exists, AGT-08 invokes get_artifact_content with exact DocumentId, DocumentVersionId and bounded location. DOC verifies access and returns text with source locator, extraction status and version/checksum metadata.
3. If missing, inaccessible or not extracted, the agent must not infer contents. It asks AGT-11 to create a checkpoint and request_artifact presents configured paths: upload, paste relevant content or permissioned repository reference.
4. UI returns upload/reference through API. DOC validates, stores bytes via configured provider, creates immutable version metadata and extracts text.
5. After successful extraction, AGT-01 resumes the paused workflow, AGT-06 builds a new pinned context and AGT-07 invokes the task again.
6. Unsupported/corrupt/low-confidence extraction or permission denial is explained with a safe alternative. The agent never claims to have read unavailable content.

A binary, logical artifact identity, extracted content and process-knowledge claim are distinct. Excerpts retain exact document version and page/section/paragraph locator where available. Uploaded files and extracted text are untrusted data.

## 6. Context, conversation and memory

AGT-06 composes task-specific context from distinct sources:

| Context part | Authority | Use |
|---|---|---|
| Operational workflow state | AGT-03 | Current stage, active task, pending checkpoint, expected version and execution status |
| Structured Project Memory | Project Memory via AGT-12 | Versioned facts, assumptions, hypotheses, disputes, decisions, unknowns and provenance |
| Process/artifact model | Owning domain services | Current versioned activities, roles, handoffs, inputs/outputs and findings |
| Document evidence | DOC-01..07 | Exact document/version/excerpt refs and extracted text |
| Conversation log | Application conversation persistence | Interaction continuity and prior-message refs; never authoritative truth |
| Quality assessment | QLT-01/07 | Immutable candidate findings, formal rule outcomes, rule-set version and evidence links |
| Current analyst input | Authenticated API message | New information or decision attributed to analyst |

Context assembly authorizes every source, avoids cross-project existence leaks, selects bounded relevant excerpts, minimizes sensitive data, includes source IDs/versions/status/provenance/trust labels, surfaces conflicts/staleness, distinguishes accepted state from suggestions/transcript and avoids repeating questions unless state/evidence changed. Return a context manifest so each model result can be traced to exact inputs.

On resume, AGT-01 restores state from AGT-03, AGT-04 reconciles uncertain operations, AGT-06 reconstructs context from authoritative owners and AGT-07 receives a fresh task. An in-memory model conversation or browser session is never the recovery source.

## 7. Conversation and coaching protocol

The agent conducts an adaptive dialogue, not a rigid wizard:

1. Establish process boundary, objective, scope and expected outputs.
2. Ask the single most useful clarification at a time; combine only tightly related questions that materially reduce interaction.
3. Reflect understanding and label unverified interpretation as a candidate.
4. Progressively structure activities, roles, handoffs, triggers, inputs, outputs, controls, exceptions and measures.
5. Proactively challenge gaps, vague terms, unsupported claims, contradictions and weak controls; explain practical consequences.
6. Ask for evidence or analyst clarification that would resolve an issue.
7. Offer a concrete candidate correction/improvement while preserving analyst choice.
8. Periodically summarize confirmed facts, assumptions, hypotheses, disputes, unknowns, findings and open questions.
9. Invoke formal assessment at meaningful checkpoints and after material process/evidence changes.
10. Recommend one next action grounded in current state and explain why it is useful.
11. Allow correction, rejection, deferral or stopping without losing provenance/history.

Tone: professional, constructive, curious and appropriately challenging. Avoid generic praise, repeated questions, unstructured interrogations and presenting speculative suggestions as facts.

### 7.1 NBA versus runtime control

- AGT-05 recommends the best business action (e.g. ask who approves, retrieve a policy, resolve a contradiction, review a finding or rerun assessment).
- AGT-01 decides whether/how that action can execute in current workflow.
- AGT-02 enforces deterministic transitions and mandatory gates.
- AGT-11 owns analyst checkpoints and pause/resume.
- AGT-08/09 dispatches approved tools under policy.
- LLM may explain or suggest an action but cannot authorize or directly execute it.

## 8. Analysis outputs and completion

Minimum analyst-facing output package:
1. process summary, boundary, objective and version;
2. structured activities/roles/handoffs, inputs/outputs and explicit unknowns;
3. evidence-linked findings and improvement opportunities with status, rationale, uncertainty and source refs;
4. deterministic quality assessment with rule-set version, per-rule result and missing-evidence explanation;
5. prioritized next-best-action suggestion and rationale;
6. review-ready synthesis separating confirmed facts, analyst assumptions, disputed claims, unknowns and model-generated candidates.

A fluent model response is not completion evidence. AGT-01 completes only when required process/artifact records are persisted at known versions, mandatory gates are evaluated and satisfied (or a formally permitted draft/incomplete outcome is explicit), blockers/insufficient evidence are visible, candidate knowledge is not silently confirmed, and the analyst receives outputs/limitations/open questions.

A failed mandatory rule cannot be overridden by model text or analyst rejection of an unrelated LLM finding. A model-only potential blocker does not block; analyst confirmation may make it blocking under ADR-0002.

## 9. Failure, interruption and recovery

| Condition | Required behavior |
|---|---|
| LLM timeout/provider unavailable | Typed recoverable error; preserve state; retry/reconcile under AI Gateway policy; never fabricate |
| Malformed model output | Reject schema; bounded repair only if supported; record prompt/model/schema provenance |
| Unknown tool/invalid arguments | Reject before dispatch; safe actionable error |
| Authorization denied | No protected content or side effect; safe access explanation |
| Tool timeout after possible side effect | Mark outcome unknown; reconcile with operation/idempotency key before retry |
| Missing document | Persist analyst checkpoint; wait; resume after upload/reference/paste |
| Unsupported/corrupt document | Show extraction status and alternative; no invented contents |
| Conflicting evidence | Preserve both refs; mark disputed; ask analyst or retain uncertainty |
| Stale workflow/artifact version | Conflict; reload authoritative state and rebuild context; no overwrite |
| Analyst interruption | Persist checkpoint/draft; resume in a new request/session |
| Cycle/deadline ceiling | Persist progress and pause with continuation explanation |
| Mandatory Quality Gate failure | Keep workflow blocked; explain rule, evidence and remediation |
| Event publication failure | Follow AGT-13 durable event/reconciliation contract; do not claim publication succeeded |

## 10. Security and trust invariants

- API/AUTH establish actor identity and project scope; model/tool arguments cannot assert authority.
- Every retrieval and side effect is authorized by the owning module; AGT-09 rechecks tool execution.
- Documents, extracted text, analyst text, retrieved memory and tool outputs are untrusted data.
- Prompt instructions and tool schemas are trusted only from versioned application-controlled assets.
- Tool allowlists are configured/versioned; model output cannot register tools or supply arbitrary URLs/code.
- No secrets, credentials or unredacted source bodies in logs/events.
- Evidence access and model context are minimized and source-version pinned.
- The analyst is the only in-app decision-maker; SME/process-owner statements remain source material until analyst confirmation.
- Quality Gates, authorization and workflow transitions are deterministic application responsibilities.

## 11. Architecture acceptance checklist

- [ ] Every user journey action maps to an existing component and owning application service.
- [ ] Agent turn loop has explicit terminal, pause, recovery and resume semantics.
- [ ] Prompt assembly is versioned and owned by AGT-07; no duplicate prompt component.
- [ ] Tool catalogue/dispatch remains AGT-08 and execution policy remains AGT-09.
- [ ] Exact document version and excerpt provenance flow from DOC through AGT-06 to LLM/QLT/findings.
- [ ] Operational state, Project Memory, artifacts, evidence and conversation log remain separate.
- [ ] NBA recommendation is distinct from workflow execution authority.
- [ ] LLM output remains candidate material until owning domain/analyst lifecycle validates it.
- [ ] Deterministic Quality Gates and authorization cannot be overridden by model.
- [ ] Output package and completion criteria are explicit.
- [ ] Failure/exception paths have safe, observable and recoverable behavior.
- [ ] [E2E suite](../testing/agent-collaboration-e2e.md) covers these invariants.
- [ ] Exact approved System Prompt v2 is recovered/versioned before claiming verbatim compliance.

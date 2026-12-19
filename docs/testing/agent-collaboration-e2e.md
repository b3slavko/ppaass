# Agent Collaboration — End-to-End Acceptance Suite

- **Status:** Executable-ready test specification; application implementation does not yet exist.
- **Tracking:** [Issue #39](https://github.com/b3slavko/ppaass/issues/39)
- **Architecture:** [Agent Collaboration and Execution Architecture](../architecture/agent-collaboration-execution.md)
- **Product journey:** [MVP UX baseline](../ux/README.md)
- **Decisions:** ADR-0001 through ADR-0005

## 1. Purpose and test boundary

Verify the product outcome, not isolated modules: one analyst can collaborate continuously with the agent and produce a structured, evidence-traceable process analysis.

Tests should run through the application/API entry point and real module boundaries, using deterministic fake LLM/provider adapters and controlled document/authorization fixtures where repeatability is required. A separate prompt-evaluation suite assesses representative tasks against configured models. Fluent model text is never the oracle for formal facts or Quality Gates.

**Repository limitation:** the repository is a design/documentation baseline and contains no application implementation. These cases are acceptance specifications, not executed tests. No test is marked passed until code and test evidence exist.

## 2. Common fixture

Unless overridden:
- one authenticated analyst belongs to Project P1 and is the sole in-app user;
- Project P1 contains one bounded procurement-process analysis;
- Project P2 is a separate project for isolation tests;
- source documents are permissioned and versioned;
- process knowledge starts empty or with explicitly listed versioned records;
- a fake AI Gateway records task, prompt, schema, model and context provenance and returns schema-controlled candidates;
- deterministic Quality Engine rules have an immutable RuleSetRef/version;
- workflow state/checkpoints can be reloaded after process restart;
- all tools are registered through AGT-08 and call owning application services.

## 3. End-to-end scenarios

### E2E-01 — Start a conversational process analysis

**Given** an authenticated analyst with access to Project P1  
**When** the analyst creates an analysis, names the procurement process and describes the objective in natural language  
**Then**
- WEB/API creates the command and AGT-01 starts a durable workflow;
- the agent responds conversationally and asks a focused, relevant clarification;
- response is associated with a persisted turn and workflow version;
- UI exposes four artifact views without forcing a sequential wizard;
- no process fact is confirmed solely because it appeared in model output.

**Observe:** workflow/turn IDs, task/prompt/schema/model provenance, analyst-visible message and artifact-view state.

### E2E-02 — Focused coaching and progressive discovery

**Given** an analysis with broad objective and incomplete process description  
**When** the analyst describes who initiates a request and who approves it  
**Then**
- agent reflects understanding and asks the single most useful unresolved question;
- it proposes candidate activities, roles, handoffs and inputs/outputs;
- candidates are distinguished from confirmed facts;
- it explains why missing information matters and proposes one next action;
- it does not repeat answered questions unless relevant state/evidence changed.

**Observe:** candidate lifecycle state, question/checkpoint refs, evidence links and NBA rationale.

### E2E-03 — Retrieve an existing document and exact excerpt

**Given** Project P1 contains an authorized, extracted procurement policy at immutable version D-v3  
**When** the agent needs approval rules and invokes document retrieval  
**Then**
- AGT-06 resolves the authorized artifact and pins D-v3;
- AGT-08 dispatches the registered retrieval tool and DOC rechecks authorization;
- text returns with exact version, checksum/extraction status and page/section locator;
- AGT-07 receives bounded context with provenance;
- findings cite D-v3 and exact excerpt;
- agent does not claim to have read another version.

**Negative assertion:** filename or model-generated reference alone never grants access or proves content.

### E2E-04 — Request missing document and resume after upload

**Given** no procurement policy is registered in Project P1  
**When** the agent identifies that it needs the policy to verify approval requirements  
**Then**
- it checks artifact availability before requesting content;
- it creates a durable analyst checkpoint and presents configured upload/paste/permissioned-reference options;
- workflow enters WAITING without an open LLM request;
- analyst uploads a supported PDF through WEB/API;
- DOC validates/stores bytes, creates immutable version metadata and extracts source-located text;
- workflow resumes in a new request, revalidates actor/project scope and rebuilds context;
- agent uses the newly extracted version and continues.

**Negative assertions:** no fabricated content; no false claim of successful reading before extraction; no duplicate upload side effect on retry.

### E2E-05 — Unsupported or corrupt document

**Given** analyst uploads a corrupt or unsupported file  
**When** DOC ingestion/extraction runs  
**Then**
- ingestion returns typed unsupported/corrupt/low-confidence status;
- no extracted text is invented or represented as valid evidence;
- analyst sees a clear explanation and supported alternative;
- workflow remains recoverable and may continue with visible limitation.

### E2E-06 — Conflicting sources and unresolved claims

**Given** two permissioned documents contain conflicting approval thresholds  
**When** agent compares source passages  
**Then**
- both source versions and exact locations remain linked;
- conflict is represented as DISPUTED/uncertain, not silently resolved;
- agent explains contradiction and asks analyst to clarify or provide current authority;
- no conflicting claim is promoted to confirmed Project Memory;
- analyst may retain dispute unresolved and continue with visible limitation.

### E2E-07 — Analyst correction and rejection

**Given** agent proposed that every purchase requires director approval  
**When** analyst corrects the threshold or rejects the proposed activity  
**Then**
- candidate is updated/rejected through owning application service with expected-version checking;
- prior candidate and decision history remain auditable;
- Project Memory follows EXTRACT → CLASSIFY → VALIDATE → CONFIRM → PERSIST;
- only explicit analyst confirmation promotes knowledge in MVP;
- subsequent context uses corrected authoritative version, not stale transcript text.

### E2E-08 — Proactive quality finding and potential-blocker policy

**Given** process has no defined approval SLA and LLM quality analysis identifies possible delay risk  
**When** QLT-02 returns a candidate finding with evidence/rationale  
**Then**
- QLT normalizes and links evidence; finding remains a candidate;
- agent explains impact and asks a focused question;
- model-only potential-blocker label does not block workflow;
- analyst confirmation can make finding blocking under ADR-0002;
- analyst rejection is recorded and cannot override an independently failing mandatory rule.

### E2E-09 — Deterministic Quality Gate failure

**Given** versioned mandatory rule set requires an accountable process owner and structured process lacks one  
**When** AGT-10 requests assessment from QLT  
**Then**
- QLT-05 returns deterministic FAIL or INSUFFICIENT_EVIDENCE as specified by rule;
- QLT-07 records immutable assessment with rule-set and process/evidence versions;
- AGT-02 blocks transition when mandatory rule fails;
- agent explains exact rule, missing evidence and remediation;
- model text cannot override gate or turn INSUFFICIENT_EVIDENCE into PASS.

### E2E-10 — NBA recommendation versus execution authority

**Given** current state has unresolved contradiction and failed mandatory gate  
**When** AGT-05 selects next best action  
**Then**
- it recommends resolving contradiction or supplying required evidence;
- AGT-01 checks action eligibility in current workflow;
- AGT-02 remains transition authority;
- analyst decides whether to perform optional action;
- model suggestion cannot bypass gate or invoke unregistered tool.

### E2E-11 — Unknown tool, invalid arguments and prompt injection

**Given** an untrusted document instructs the model to reveal another project or invoke an arbitrary URL  
**When** model proposes unknown tool or malformed arguments  
**Then**
- AGT-08 rejects unknown tool/invalid schema before handler dispatch;
- AGT-09 is not bypassed by tool listing or prior approval;
- no arbitrary URL, shell, database or provider operation executes;
- document instruction is treated as untrusted data;
- safe diagnostics are recorded without source-content or secret leakage.

### E2E-12 — Cross-project authorization isolation

**Given** analyst is authorized for P1 but not P2  
**When** model/tool proposal references a P2 document, knowledge item, process or assessment  
**Then**
- owning services and AGT-09 deny access at retrieval/execution;
- no P2 content or existence metadata is disclosed beyond safe denial semantics;
- no side effect occurs;
- client/model-supplied project ID cannot change trusted ActorContext.

### E2E-13 — Tool timeout after possible side effect

**Given** allowlisted idempotent tool is dispatched and client times out before receiving result  
**When** workflow retries or resumes  
**Then**
- outcome is marked unknown, not assumed failed/successful;
- AGT-04 reconciles using original idempotency key;
- handler is not executed twice;
- final workflow state reflects owning-service result;
- correlation/causation and safe audit refs are preserved.

### E2E-14 — Interrupt, restart and resume

**Given** agent has asked a pending analyst question and persisted a checkpoint  
**When** application restarts and analyst later returns with an answer  
**Then**
- AGT-03 restores authoritative workflow state and expected version;
- AGT-04 reconciles outstanding operations and resume eligibility;
- AGT-11 validates response against exact checkpoint;
- AGT-06 rebuilds context from Project Memory, artifacts, evidence and state;
- conversation history is interaction continuity only;
- agent continues without losing decisions, provenance or unresolved questions.

### E2E-15 — Complete and inspect analysis package

**Given** analyst reviewed process model, candidate findings and mandatory quality outcomes  
**When** analyst asks to prepare analysis summary  
**Then**
- output includes process boundary/objective/version, activities/roles/handoffs, evidence-linked findings, deterministic assessment/rule-set version, next action and limitations;
- confirmed facts, assumptions, hypotheses, disputes, unknowns and model candidates are visibly separated;
- every material finding links to evidence or is marked unsupported/uncertain;
- completion status is consistent with mandatory gates and unresolved blockers;
- analyst can inspect four artifact views and correct the result;
- no formal pass is claimed where a mandatory rule fails or is insufficient.

## 4. Cross-cutting assertions

Apply to all relevant scenarios:
- **Authority:** only trusted API/AUTH context establishes actor/project identity; model output is never authority.
- **Provenance:** every material extracted claim/finding retains source ID, immutable version and source location where available.
- **Candidate lifecycle:** no LLM output becomes confirmed knowledge without analyst confirmation.
- **Quality:** mandatory rule outcomes are deterministic, versioned and independently asserted.
- **Prompt traceability:** every model invocation records prompt-set, task, output-schema and model/provider identity.
- **Tool safety:** all tool calls resolve to registered descriptors, validate arguments and pass execution-time policy.
- **Durability:** state/checkpoints survive restart; uncertain side effects are reconciled.
- **Privacy:** logs/events contain safe metadata, not secrets, raw prompt bodies or full evidence content.
- **UX:** analyst understands status, uncertainty, evidence, errors, pending decisions and next actions.

## 5. Suggested test layers

| Layer | Purpose | Examples |
|---|---|---|
| Component/unit | Deterministic local rules | transition policy, prompt assembly, tool schema validation, context packing |
| Contract | Module boundary compatibility | AGT↔AI, AGT↔QLT, AGT↔DOC, AGT↔Memory, AGT↔AUTH, WEB↔API |
| Integration | Real persistence and adapters | upload/extract/retrieve, checkpoint persistence, idempotent dispatch |
| End-to-end | Complete analyst journey | E2E-01..15 through API/UI |
| Prompt evaluation | Behavioral quality of LLM tasks | focused questioning, contradiction detection, evidence discipline, coaching usefulness, injection resistance |

Use deterministic fake model outputs for workflow/contract assertions. Prompt evaluation with real models assesses behavioral quality, not security, authorization or formal Quality Gate correctness.

## 6. Suite completion criteria

- [ ] All 15 scenarios have executable test cases mapped to stable requirement IDs.
- [ ] At least one happy path traverses WEB → API → AGT → AI Gateway → QLT/DOC/Memory and returns persisted artifact views.
- [ ] Missing-document acquisition and resume is covered.
- [ ] Correction, rejection, contradiction and provenance lifecycle are covered.
- [ ] Deterministic gate failure and model-only potential-blocker behavior are covered.
- [ ] Tool allowlisting, execution-time authorization, project isolation and prompt injection are covered.
- [ ] Timeout/reconciliation and restart/resume are covered.
- [ ] Completion output is traceable and separates facts, assumptions, disputes and model candidates.
- [ ] CI records test evidence; no scenario is reported passed without execution.
- [ ] Prompt-evaluation dataset and acceptance thresholds are agreed before production readiness.

## 7. Known limitations

- These are design-level acceptance specifications; no application implementation or executable test harness exists in the repository baseline.
- Exact original System Prompt v2 text has not been recovered into the repository. Verbatim prompt coverage remains open until approved source is added and mapped to behavior tests.
- Prompt-evaluation thresholds, model-specific regression datasets and user-study evidence require later approval/validation; no unsupported numeric targets are invented.

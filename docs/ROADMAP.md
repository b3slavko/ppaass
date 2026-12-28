# Project Roadmap

- **Status:** Planning baseline
- **Issue:** [#12 — Define phased end-to-end project delivery plan](https://github.com/b3slavko/ppaass/issues/12)
- **Product:** Process Analysis Coach
- **Planning principle:** Deliver in small, reviewable increments; validate each phase before expanding scope.

This roadmap describes a proposed path from the current design baseline to a production-ready Process Analysis Coach. It is not a schedule, funding commitment, or statement that any planned capability is already implemented. Dates, staffing, budgets and quantitative service-level targets are intentionally left open until scope and operating context are agreed.

## 1. Starting point

The repository currently contains:
- an initial technology-neutral [domain model and application contracts](domain/README.md), tracked by [Issue #4](https://github.com/b3slavko/ppaass/issues/4) and completed through PR #11;
- an approved [target architecture](architecture/README.md), C4 views and five ADRs (ADR-0001 through ADR-0005), all **Accepted** by the project owner;
- an initial implementation backlog: [#5 persistence](https://github.com/b3slavko/ppaass/issues/5), [#6 workflow state machine](https://github.com/b3slavko/ppaass/issues/6), [#7 structured project memory](https://github.com/b3slavko/ppaass/issues/7), [#8 deterministic Quality Engine](https://github.com/b3slavko/ppaass/issues/8), [#9 AI Gateway](https://github.com/b3slavko/ppaass/issues/9) and [#10 first vertical slice](https://github.com/b3slavko/ppaass/issues/10).

The roadmap builds on these artifacts. It does not replace the detailed acceptance criteria in individual Issues.

## 2. Delivery phases

### Phase 0 — Product and architecture alignment

**Objective:** Confirm what the first useful product must do and resolve decisions that would otherwise create expensive rework.

**Scope**
- Validate the primary analyst persona, target process-analysis scenario and MVP boundaries.
- Conduct lightweight user research with representative analysts: tasks, context, pain points, accessibility needs and current workarounds.
- Map the core analyst journey and identify usability risks, user goals, key decisions and moments requiring human confirmation.
- Define UX principles and initial usability requirements for the MVP; keep visual styling and frontend technology choices open.
- Review the five proposed ADRs and explicitly accept, reject or revise the decisions needed for implementation.
- Confirm security, privacy, evidence-source, data-retention and human-approval expectations.
- Agree the initial deployment environment, operational constraints and success measures.
- Turn unresolved domain questions into explicit decisions or deferred scope.

**Deliverables**
- Agreed MVP use case and non-goals.
- Validated primary persona, core user journey, UX principles and initial usability requirements.
- ADR statuses updated only after explicit approval.
- Initial risk, assumption and decision log.
- Agreed acceptance measures for the MVP and pilot.

**Success criteria / exit gate**
- [ ] A representative end-to-end analyst scenario and its expected outputs are approved.
- [ ] The primary analyst journey, user goals, key usability risks and UX acceptance measures are documented and reviewed.
- [ ] Every architecture decision required by the next phase has an explicit status and rationale.
- [ ] Security/privacy, data retention and human-approval constraints are documented.
- [ ] MVP boundaries, key risks and measurable pilot outcomes have an accountable decision owner.

**Dependencies:** Existing domain and architecture documentation; stakeholder decisions.

### Phase 0.5 — Empirical user validation and thin prototype (mandatory pre-implementation gate)

**Objective:** Demonstrate, with representative beginner analysts and a realistic task, that the proposed analyst–agent experience improves the creation of a source-grounded first process draft before investing in the full persistence, workflow, memory and AI architecture.

**Scope**
- Conduct 3 moderated, task-based observation sessions with beginner or early-career process analysts. Recruit exactly three participants who resemble the intended primary user; record experience level and relevant context without collecting unnecessary personal data. Treat findings as formative and directional, not statistically representative.
- Use one realistic, permissioned and anonymized customer-service request-handling scenario. Prepare a small, deliberately imperfect set of source documents that expose gaps, outdated information or contradictions.
- Allow analysts to add PDF, TXT and WebVTT (.vtt) transcripts as sources in the prototype ([Issue #114](https://github.com/b3slavko/ppaass/issues/114)). Keep the evaluation corpus pre-approved and use the existing data and provider approvals.
- Build a thin, user-facing prototype without implementing the complete 56-component target architecture or production-grade backend. It must support one end task: produce a first, reviewable process draft and a list of open questions from the supplied sources.
- Use a lightweight process representation: ordered activities, roles/responsibilities, source references and explicit unknowns. Do not introduce BPMN or advanced process semantics.
- Test the approved conversation-first workspace while comparing it with a restrained structured-input/editing alternative. This is a validation probe, not an automatic reversal of the project owner's approved UX direction. Keep the four artifact views as candidate views and test which are actually useful.
- Observe and measure task completion time, unnecessary agent questions, incorrect interpretations, returns to source material, comprehension of status labels, correction effort and the analyst's ability to explain decisions.
- Validate the trust model: distinguish source-supported extraction, analyst interpretation/assumption, unresolved hypothesis, conflicting or unavailable evidence, and organizational confirmation still required.
- Keep the prototype deliberately disposable: no production persistence, cross-session memory, multi-source retrieval, autonomous approvals, broad orchestration or full Quality Engine implementation.
- Owner decision (2026-12-27, [ADR-0003](architecture/decisions/ADR-0003-structured-project-memory.md)): MVP uses risk-based knowledge autonomy (B); a future configurable full knowledge autonomy profile (C) uses the same policy interface. The original prototype exclusion above remains the historical baseline; a bounded Phase 0.5 operational-admission and review-by-exception slice was approved in PR #122 before participant readiness (tracked by #121). Neither profile waives human-reserved business decisions, provenance or mandatory quality gates. C implementation and activation are outside Phase 0.5. K-C (PR #127) measured 31.58% fewer manual knowledge approvals, below the proposed 80% target. The owner approved further B design (2026-12-28, #128); detailed design accepted in #129 and test-gated implementation #130/#131 merged. K-D comparison (#132) reached 84.21% fewer manual saves on original fixtures and 56.25% on expanded comparable fixtures; human time unmeasured. V2 MOCK opt-in and dedicated browser tests were delivered; H01 (#137) measured only 10% historical reduction and zero improvement over v1. Owner selected K-E capture-first design (#138) on 2026-12-28; [ADR-0007](architecture/decisions/ADR-0007-knowledge-capture-and-governance.md) accepted in #139, implementation is phased. K-E engineering/validation delivered bounded capture, advisory relations and governance view; #143 measured 95/95 valid candidate captures but no additional manual-save reduction over v2, E2 16 quarantined / 0 investigative eligible. Generalization and productivity not demonstrated. Owner closed #138 on 2026-12-28 as an engineering experiment with unmet productivity criteria, froze v3 development and selected Evidence-First as the sole V4 direction (#144). [ADR-0008](architecture/decisions/ADR-0008-evidence-first-knowledge-management.md) proposes task-oriented synthesis from source evidence, with draft/result-level review and unchanged human authority and formal gates. Detailed design, activation and readiness remain subject to separate approval. No parallel V4-A or further v3 optimization. V4 MOCK implementation and technical comparison (#151, merged f6e23de) showed 23.81% fewer workflow requests at equal required artifact outcomes and 11.11% fewer in the investigative cohort; semantic quality, equivalent-register approval target and human time remain unassessed. #152 proposes a bounded synthetic-only LIVE evaluation before any ordinary V4 activation or readiness decision, subject to separate design and run approval. See the [phase plan](phase-plans/phase-0.5-plan.md) and [measurement report](evaluation/knowledge-autopilot-kc.md).

**Deliverables**
- Research protocol, anonymized scenario and prepared source corpus with known source issues.
- Thin prototype and concise interaction alternatives tested.
- Observation notes and results for 3 sessions, including task outcomes and representative failure cases.
- Evidence-based recommendation on the MVP task, interaction model, required artifact views and minimum process representation.
- Revised product requirements, domain implications and prioritized implementation backlog.
- Go / iterate / stop recommendation before Phase 1 implementation.

**Success criteria / exit gate**
- [ ] 3 representative beginner-analyst sessions are completed, or the project owner explicitly accepts a documented recruitment limitation and revised evidence plan.
- [ ] Participants can complete the target task independently, without developer/author intervention, using the prototype.
- [ ] For at least 80% of material process decisions in the resulting draft, the participant can identify supporting source evidence or an explicitly marked assumption. Treat this as a proposed minimum gate to validate, not a claim about current performance.
- [ ] Participants can reliably distinguish source-supported information, analyst assumptions, unknowns/conflicts and items requiring organizational confirmation.
- [ ] Task time, unnecessary questions, interpretation errors, source revisits and status comprehension are recorded using an agreed observation protocol; findings are compared across sessions without implying statistical significance.
- [ ] No critical unsupported claim is presented as a confirmed fact; source excerpts/references are inspectable beside material interpretations.
- [ ] The project owner reviews the findings and explicitly chooses Go, Iterate or Stop. Phase 1 implementation cannot start on a Go decision alone unless the approved Phase 1 plan incorporates the findings.

**Dependencies:** Phase 0 product/architecture baseline; permissioned anonymized scenario and source corpus; access to representative analysts; Issue #18 evaluation method; relevant data-handling constraints from Issue #17.

### Phase 1 — Domain foundation and persistence

**Objective:** Turn the agreed domain contracts into a durable, testable data foundation.

**Scope**
- Implement the initial PostgreSQL schema, migrations and persistence mappings.
- Preserve project boundaries, process versioning, evidence provenance and audit-relevant metadata.
- Establish transaction, concurrency, migration and rollback conventions.
- Add repository implementations behind the domain/application ports.

**Primary backlog:** [Issue #5 — PostgreSQL schema and migrations](https://github.com/b3slavko/ppaass/issues/5).

**Deliverables**
- Versioned schema and reproducible migrations.
- Persistence adapters and repository implementations.
- Mapping and integration tests.
- Documented local database setup and recovery procedure.

**Success criteria / exit gate**
- [ ] A clean environment can create the database from migrations without manual schema changes.
- [ ] Critical domain relationships and project-scope invariants are enforced by tests and appropriate database constraints.
- [ ] Process version history and evidence/provenance references can be persisted and retrieved.
- [ ] Migration upgrade and documented rollback/recovery procedures are verified.
- [ ] Persistence tests run in CI.

**Dependencies:** Phase 0 decisions; completed domain baseline (#4); successful Phase 0.5 Go decision and accepted validation findings.

### Phase 2 — Deterministic core capabilities

**Objective:** Implement the business-critical behavior that must remain predictable and independent of LLM output.

**Scope**
- Implement workflow states, transitions, guards, interruption and resume behavior.
- Implement structured project-memory lifecycle, provenance, confidence/status and supersession.
- Implement versioned deterministic quality rules and explainable findings.
- Integrate these capabilities with persistence through stable application contracts.

**Primary backlog**
- [Issue #6 — Workflow state machine](https://github.com/b3slavko/ppaass/issues/6).
- [Issue #7 — Structured project memory](https://github.com/b3slavko/ppaass/issues/7).
- [Issue #8 — Deterministic Quality Engine](https://github.com/b3slavko/ppaass/issues/8).

These workstreams may proceed in parallel after the relevant contracts and persistence interfaces are stable. Integration order must respect their shared state and data dependencies.

**Deliverables**
- Tested workflow state machine and persistence integration.
- Traceable project-memory services and retrieval interface.
- Versioned quality rules, assessment results and remediation guidance.
- Unit, contract and integration test coverage for core invariants.

**Success criteria / exit gate**
- [ ] Every documented workflow transition has a test; invalid transitions are rejected predictably.
- [ ] Workflow state survives restart and can resume from a persisted checkpoint.
- [ ] Knowledge items retain provenance and history; confirmed knowledge is never silently overwritten by a suggestion.
- [ ] Identical normalized inputs and rule-set versions produce identical quality results.
- [ ] Every quality finding identifies its rule, severity, explanation and evidence/reference or explains missing evidence.
- [ ] Core capability contracts pass in CI.

**Dependencies:** Phase 1 persistence; Phase 0 policies for approval, evidence and quality.

### Phase 3 — AI integration and end-to-end MVP vertical slice

**Objective:** Connect language-model capabilities to the deterministic core and demonstrate one complete analyst journey.

**Scope**
- Implement a provider-neutral AI Gateway with structured-output validation, timeouts, error handling and observability.
- Keep provider-specific behavior behind adapters; keep secrets out of source control.
- Orchestrate the agreed analyst scenario through application services, workflow, memory and quality components using an explicit durable agent-turn loop (LLM/tool cycles, analyst checkpoints, pause, recovery and resume).
- Implement versioned prompt assembly within AGT-07 and allowlisted tool discovery/dispatch through AGT-08 with execution-time policy enforcement through AGT-09.
- Support evidence-aware document retrieval and acquisition, including exact source-version/location provenance and safe resume after analyst upload.
- Preserve the distinction between operational state, structured Project Memory, artifacts/evidence, quality assessments and conversation history.
- Validate the complete continuous analyst–agent journey against the [Agent Collaboration architecture](architecture/agent-collaboration-execution.md) and [E2E acceptance suite](testing/agent-collaboration-e2e.md).
- Design the end-to-end interaction flow, information architecture and key screen states before or alongside implementation.
- Produce low- or mid-fidelity prototypes for the core analyst journey and review them with stakeholders/representative users.
- Establish a lightweight UI foundation (design tokens/components/patterns) sufficient for a coherent MVP; defer premature visual-system or framework commitments.
- Implement one usable interaction entry point and the minimum interface needed to complete the scenario, consistent with the reviewed interaction design.
- Ensure model suggestions are validated and do not bypass authorization, human confirmation or Quality Gates.

**Primary backlog**
- [Issue #9 — Central AI Gateway](https://github.com/b3slavko/ppaass/issues/9).
- [Issue #10 — First Process Analysis Coach vertical slice](https://github.com/b3slavko/ppaass/issues/10).

**Deliverables**
- AI Gateway and at least one configured provider adapter.
- A working end-to-end MVP path.
- Reviewed interaction flows/prototypes and a documented lightweight UI foundation for the MVP.
- Persisted project/workflow context, structured findings and next-best-action response.
- Versioned prompt/task/schema/model provenance and guarded application-tool interaction.
- Automated end-to-end tests covering document acquisition, coaching, evidence, analyst decisions, Quality Gates, authorization, interruption/recovery and completion.

**Success criteria / exit gate**
- [ ] The agreed happy-path scenario runs end to end through the application entry point as a continuous analyst–agent conversation, not a sequential wizard.
- [ ] The agent turn loop supports multiple LLM/tool cycles, durable analyst checkpoints, pause, restart and resume without treating transcript as source of truth.
- [ ] Prompt assembly is versioned within AGT-07; tools are allowlisted in AGT-08 and authorized at execution through AGT-09.
- [ ] Document retrieval/acquisition preserves exact version and source-location provenance; missing, inaccessible or failed extraction never produces fabricated content.
- [ ] Core interaction flows and key screen states have been reviewed against the Phase 0 user journey and usability requirements.
- [ ] Project and workflow state survive application restart.
- [ ] AI responses conform to validated contracts; provider failures and malformed output are handled safely.
- [ ] Mandatory Quality Gate outcomes are produced by deterministic rules; LLM expert findings remain evidence-linked candidates and do not replace formal assessment.
- [ ] The analyst receives an actionable next best action grounded in current workflow state and quality findings.
- [ ] E2E tests cover the happy path, missing-document acquisition, contradiction/correction/rejection, deterministic gate failure, tool authorization/prompt injection, timeout reconciliation, restart/resume and analysis completion.
- [ ] Integration tests cover the happy path and failure/recovery paths; prompt-behavior evaluation is separate from deterministic security and gate assertions.
- [ ] No provider SDK dependency leaks into the domain layer.

**Dependencies:** Phase 2 core capabilities; stable application contracts; Phase 0 provider, privacy and approval decisions.

### Phase 4 — Product validation and controlled pilot

**Objective:** Establish that the MVP is useful, understandable and safe in realistic process-analysis work.

**Scope**
- Run usability sessions with representative analysts and realistic, permissioned process material using task-based scenarios.
- Observe task completion, comprehension, navigation, error recovery, trust calibration and the clarity of evidence/human-approval controls.
- Validate extraction quality, evidence traceability, coaching usefulness and quality-rule relevance.
- Test incomplete, contradictory and low-quality source material, as well as interruption and recovery.
- Refine interaction design, terminology, onboarding and analyst review/approval controls.
- Prioritize changes based on observed evidence rather than adding speculative features.

**Deliverables**
- Pilot protocol and task-based usability test scenarios, including success measures and observation guidance.
- User feedback and evaluation report.
- Prioritized improvement backlog with linked Issues.
- Updated product requirements and acceptance measures.

**Success criteria / exit gate**
- [ ] Pilot participants complete the agreed core task without developer intervention.
- [ ] Usability findings are prioritized by severity and frequency; critical usability blockers are fixed or explicitly accepted before wider rollout.
- [ ] Representative users can understand system status, distinguish suggestions from confirmed facts, and locate supporting evidence and approval actions.
- [ ] Every material model-generated claim shown as a finding or knowledge candidate can be traced to source evidence or is explicitly marked unsupported/uncertain.
- [ ] Analysts can identify, correct or reject model suggestions before they become confirmed project knowledge.
- [ ] Critical usability, safety and data-handling issues are resolved or explicitly block wider rollout.
- [ ] Pilot outcomes are compared with the measures agreed in Phase 0, and a go/no-go decision is recorded.

**Dependencies:** Phase 3 MVP; access to representative users and approved test material.

### Phase 5 — Production readiness and operational hardening

**Objective:** Make the validated product supportable, secure, observable and recoverable in its intended environment.

**Scope**
- Complete authentication/authorization integration and enforce project-level access boundaries.
- Verify accessibility and interaction consistency for the supported user journeys (including keyboard operation, focus visibility, semantic structure and readable contrast as applicable).
- Review threat model, prompt-injection defenses, untrusted document handling, secret management and data-retention controls.
- Add operational monitoring, structured logs, traces, health checks and actionable alerts.
- Verify backup/restore, migration safety, failure recovery, performance and cost behavior.
- Establish CI/CD, environment configuration, release and rollback procedures.
- Define support ownership, incident handling and operational documentation.

**Deliverables**
- Production deployment and environment configuration.
- Security and privacy review evidence.
- Accessibility/usability review findings and documented remediation or accepted exceptions.
- Dashboards, alerts, runbooks and recovery procedures.
- Release, rollback and support procedures.

**Success criteria / exit gate**
- [ ] Authorization tests prove that users cannot access another project's data by changing identifiers or references.
- [ ] Accessibility and interaction-consistency checks cover the agreed critical user journeys; blocking issues are resolved or explicitly accepted with rationale.
- [ ] Security review has no unresolved critical/high findings; accepted residual risks have an owner and rationale.
- [ ] Backup restoration and application recovery are demonstrated in a test environment.
- [ ] CI/CD deploys a versioned release to the target environment and supports a documented rollback.
- [ ] Operational dashboards and alerts cover availability, errors, latency and AI-provider failures/cost signals.
- [ ] Agreed performance, availability, retention and recovery targets are tested and documented.

**Dependencies:** Phase 4 validation; agreed deployment, identity, security and operating requirements.

### Phase 6 — Release, adoption and continuous improvement

**Objective:** Introduce the product to its intended users and evolve it through measured feedback.

**Scope**
- Conduct a controlled release and user onboarding, supported by clear in-product guidance and help content.
- Monitor adoption, task outcomes, quality findings, model behavior, operational reliability and cost.
- Triage feedback into defects, product improvements and new capability proposals.
- Review quality rules, prompts, model/provider changes and architecture decisions under version control.
- Expand scope only when evidence and capacity justify it.

**Deliverables**
- Release and onboarding materials.
- Product/operations review cadence and metrics, including relevant usability/adoption signals and user feedback.
- Maintained improvement backlog and release notes.
- Updated ADRs and roadmap as decisions evolve.

**Success criteria / exit gate**
- [ ] Release approval and rollback readiness are documented.
- [ ] Target users can access the product and complete the supported workflow with agreed support.
- [ ] Product and operational metrics are collected and reviewed by named owners, including agreed user-experience/adoption indicators.
- [ ] User feedback and observed friction are reviewed regularly and converted into prioritized, traceable improvements.
- [ ] Feedback and incidents are converted into prioritized, traceable Issues.
- [ ] Model, prompt and quality-rule changes are versioned and evaluated before release.
- [ ] A post-release review records outcomes, lessons and the next delivery priorities.

**Dependencies:** Phase 5 production readiness and explicit release approval.

## 3. Phase overview and dependency flow

| Phase | Main outcome | Depends on |
|---|---|---|
| 0. Alignment | Approved product, UX and architecture baseline | Existing design baseline |
| 0.5. User validation | Evidence that a thin prototype helps beginner analysts complete the target task | Phase 0; representative users and anonymized scenario and approved source corpus |
| 1. Domain & persistence | Durable data foundation | Phase 0; successful Phase 0.5 Go decision; domain baseline |
| 2. Deterministic core | Workflow, memory and quality capabilities | Phase 1 |
| 3. AI & MVP slice | One working end-to-end analyst journey | Phase 2; AI Gateway |
| 4. Pilot | Evidence of usefulness, usability and safety | Phase 3 |
| 5. Production readiness | Secure, observable and recoverable deployment | Phase 4 |
| 6. Release & evolution | Controlled adoption and measured improvement | Phase 5 |

The sequence is a set of exit gates, not a requirement that every activity be strictly serial. Work may overlap where interfaces, decisions and dependencies are stable. A later phase must not be declared complete merely because its code has been written; its exit criteria must be demonstrated.

## 4. Cross-phase quality principles

Apply these principles throughout delivery:

1. **Separated authority:** distinguish (a) material support in a source, (b) the analyst's acceptance of an interpretation as reasonable, and (c) organizational confirmation by an authorized process owner/SME. The analyst must not be presented as an organizational approver when they lack that authority.
2. **Evidence first:** show source type, version/date when known, a nearby excerpt or precise reference, extraction/OCR uncertainty where applicable, and whether evidence is current, unavailable, incomplete or conflicting. Never make a citation look stronger than the underlying evidence.
3. **Deterministic control:** authorization, workflow transitions and Quality Gates are enforced by application/domain logic, not by LLM instructions.
4. **Traceability:** requirements, decisions, Issues, PRs, tests and releases should be linkable.
5. **Security by design:** project isolation, least privilege, secret handling and untrusted-document boundaries are tested, not assumed.
6. **Incremental delivery:** prefer a small vertical slice with observable value over implementing all modules in isolation.
7. **Reproducibility:** schema, rules, prompts, model configuration and releases are versioned sufficiently to explain behavior.
8. **User-centered design:** design around analyst goals and real workflows; validate important interaction choices with representative users before treating them as requirements.
9. **Low-friction decisions:** source-grounded, low-risk extraction may be prefilled without repeated confirmation; group minor uncertainties, show one primary question and support confirm/correct/unknown/defer. Do not ask the analyst to reconfirm unchanged information on every turn.
10. **Explainable quality and recommendations:** prioritize a small number of concrete problems, each with rule, evidence, consequence, one suggested action and the party responsible. Show the recommended next action with 1–2 reasonable alternatives and why the system prefers it.
11. **Recoverability:** make save-and-exit, continue-with-limitations and cancel explicit; retain draft state, open decisions and failed-upload recovery, and invalidate/re-run assessments when their inputs change.
12. **Usability and accessibility:** make system state, uncertainty, evidence, errors and human-approval boundaries understandable; check accessibility and interaction consistency across critical journeys.

## 5. Two-level planning and continuous roadmap control

The project must maintain two complementary planning levels:

1. **Overall plan — this file (`docs/ROADMAP.md`).** It is the stable, end-to-end view of all phases, their outcomes, dependencies and exit gates.
2. **Active-phase plan — `docs/ACTIVE_PHASE.md`.** This is the detailed execution plan for the one phase currently being prepared or delivered. It is created before work on that phase begins, updated as evidence and decisions emerge, and archived or replaced when the phase closes and the next phase is prepared. At most one phase is active at a time unless the project owner explicitly approves parallel phases.

The active-phase plan must include, at minimum:
- phase identifier, name, status and link to this roadmap;
- objective, context, assumptions, constraints and explicit out-of-scope items;
- deliverables and work breakdown into reviewable tasks;
- linked GitHub Issues, dependencies and proposed PR sequence;
- acceptance criteria and measurable success/exit criteria;
- validation strategy, required tests and evidence expected to demonstrate completion;
- risks, open decisions and human approvals required;
- progress, deviations from the overall roadmap and the reason for each deviation;
- UX/UI applicability assessment for the phase, including user journeys, interaction/design artifacts, accessibility considerations and usability validation where user-facing behavior is in scope.

### Agent operating cycle

Before starting a phase, the agent MUST:
1. Read `AGENTS.md`, this roadmap, the current active-phase plan (if any), relevant ADRs, domain/architecture documents and linked Issues/PRs.
2. Compare the repository's actual state with the overall roadmap; distinguish completed, in-progress, blocked and not-started work using repository evidence.
3. Prepare `docs/ACTIVE_PHASE.md` for the proposed phase with its scope, task breakdown, dependencies, deliverables, validation and measurable success criteria. For user-facing work, explicitly assess UX/UI needs, design artifacts, accessibility and usability validation. Map substantial tasks to GitHub Issues and plan focused PRs; create missing Issues before implementation.
4. Identify assumptions and consequential decisions. Present options, consequences and a recommendation to the project owner and wait for approval where required by `AGENTS.md`.
5. Request human approval of the detailed phase plan before implementation begins. Approval of the overall roadmap or an earlier phase is not approval of this phase plan.

During execution, the agent MUST:
- Reconcile actual progress against both plans at the start and end of each substantial work session and before opening a PR.
- Keep task status, linked Issues/PRs, validation evidence, risks and blockers current in `docs/ACTIVE_PHASE.md`.
- Re-check the overall roadmap whenever scope, dependency, sequencing, acceptance criteria or a phase assumption changes.
- Propose a correction when repository evidence shows that the overall roadmap is stale or infeasible. Explain the impact and alternatives; obtain human approval for material changes, then update this roadmap through a focused PR. Never silently rewrite agreed scope or success criteria.
- Stop and seek a decision when a material architecture, security, data, cost or user-facing decision is not already covered by an accepted decision.

At phase completion, the agent MUST:
- Verify every phase exit criterion against merged changes, test results, review/pilot evidence or explicit decision records; do not mark a criterion complete based only on implementation claims.
- Summarize deviations, unresolved risks and lessons, and update the overall roadmap if the approved plan or sequencing changed.
- Mark the active-phase plan complete and retain it as history (for example, move it to `docs/phase-plans/` through a PR); then prepare the next phase's detailed plan and obtain approval before starting it.

The overall roadmap remains the single source of truth for the end-to-end direction; the active-phase plan is the single source of truth for current execution detail. GitHub Issues track actionable work, and PRs provide reviewed implementation increments. Do not duplicate full task descriptions between these artifacts.

## 6. Roadmap maintenance rules

- Keep this document at phase and outcome level; put implementation tasks and detailed acceptance criteria in GitHub Issues and the active-phase plan.
- Every substantial change should have an Issue and a focused PR, following [AGENTS.md](../AGENTS.md).
- Link Issues to the phase they support and record cross-Issue dependencies explicitly.
- Close a phase only when its exit criteria are evidenced in merged PRs, tests, pilot results or an explicit decision record.
- Update this roadmap through a PR when scope, sequencing, phase gates or material assumptions change.
- Do not add target dates or effort estimates without an agreed capacity and delivery model.
- Record architecture decisions in ADRs; a roadmap update does not itself approve an ADR.

## 6. Explicitly not committed by this roadmap

The roadmap does not currently commit to:
- a fixed delivery date, budget, staffing level or vendor;
- enterprise integrations, BPMN conformance, RACI governance or external task execution;
- multi-tenant SaaS scale, microservices or a distributed deployment;
- a specific model/provider, quality score threshold or service-level objective before validation;
- automatic approval or execution of process changes by an LLM.

These may be considered through evidence-backed Issues and, where consequential, ADRs.

## 7. Roadmap acceptance checklist

- [x] Delivery phases cover alignment through controlled release and continuous improvement.
- [x] Each phase defines objective, scope, deliverables, dependencies and measurable exit criteria.
- [x] Existing MVP Issues #5–#10 are mapped to the relevant implementation phases.
- [ ] A mandatory pre-implementation user-validation gate is defined with an observable task, thin prototype, representative-user sessions and a Go/Iterate/Stop decision.
- [x] Pilot, security, operations and rollout are included.
- [x] Proposed decisions and future capabilities are not presented as implemented facts.
- [x] The roadmap is explicitly a planning baseline, not a dated commitment.

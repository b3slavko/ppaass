# Phase 0 Plan — Product and Architecture Alignment

- **Status:** Complete — design-baseline scope only; closure evidence recorded below
- **Phase:** 0
- **Roadmap:** [Project Roadmap](ROADMAP.md#phase-0--product-and-architecture-alignment)
- **Tracking Issue:** [#14 — Phase 0 alignment](https://github.com/b3slavko/ppaass/issues/14) (exit review remains tracked there)
- **Phase 0.5 successor plan:** [Phase 0.5 Plan](phase-0.5-plan.md)
- **Exit evidence:** [PR #57](https://github.com/b3slavko/ppaass/pull/57), [PR #56](https://github.com/b3slavko/ppaass/pull/56), [W0.3 security baseline PRs #51–#54](https://github.com/b3slavko/ppaass)
- **Prepared through:** roadmap baseline and UX/UI planning guidance merged in [PR #23](https://github.com/b3slavko/ppaass/pull/23)
- **Execution status:** Phase 0 design-baseline work is complete. This plan is retained as the historical execution record; it does not claim empirical validation or authorize Phase 1 implementation.

## 1. Purpose and expected outcome

Phase 0 establishes an approved product and architecture baseline before implementation begins. It must remove or explicitly bound decisions that could cause expensive rework in persistence, workflow, project memory, quality evaluation, AI integration and the analyst experience.

At phase exit, the project should have:

1. One approved primary analyst persona and representative end-to-end MVP scenario.
2. Explicit MVP scope, non-goals and expected analyst-facing outputs.
3. A documented, evidence-informed analyst journey, UX principles and initial usability requirements.
4. Explicit dispositions for ADR-0001 through ADR-0005 (accepted, revised, rejected or deferred), with approval and rationale recorded.
5. Documented data, evidence, security, privacy, access-control and human-approval constraints.
6. Confirmed initial deployment and operational constraints.
7. Approved MVP and pilot evaluation measures, including a method for baselines and target setting.
8. A reviewed handoff to Phase 1, with unresolved decisions assigned to an owner and a later decision point.
9. A coherent C4 architecture baseline covering Level 3 component decomposition for every in-scope application container and Level 4 design documentation for every identified component, with explicit traceability and documented exclusions.

This is a planning document, not evidence that these outcomes have been achieved.

## 2. Current-state assessment

Repository inspection after merging PR #23 found:

- `main` contains the overall roadmap, agent guidance, domain baseline, C4 architecture views and five ADRs.
- PR #23 is merged. UX/UI activities are now part of the roadmap, and `AGENTS.md` requires UX/UI assessment in active-phase plans for user-facing work.
- The repository contains documentation baselines only; no application implementation artifacts were found in the reviewed project structure. Treat planned capabilities as not implemented.
- ADR-0001 through ADR-0005 are all **Accepted** by the project owner; their decision records and the ADR index are aligned.
- Issue #14 is the Phase 0 exit tracker; #17 is complete as a Phase 0 design-baseline work item, and #18 is the remaining active Phase 0 evaluation work item. Issue #16 (ADR disposition) is complete. Issue #26 deliverables were merged through [PR #28](https://github.com/b3slavko/ppaass/pull/28). C4 L3/L4 and traceability are complete. Contract batches B0–B9 cover all 56 components and have passed an integrated documentation review. The project owner accepted the delivered contract documentation set and Issue #29 was closed as completed; the contracts remain design artifacts, not implemented behavior. Issues #5–#10 remain the implementation backlog and must not be treated as completed.
- The former Phase 0 plan was present only on the branch associated with closed, unmerged PR #19. This document supersedes that draft on `main`, incorporating the merged UX/UI planning requirements.

### Existing inputs

| Input | Current status | Use in Phase 0 |
|---|---|---|
| `docs/domain/README.md` | Initial domain baseline | Validate vocabulary, invariants and open modeling questions |
| `docs/architecture/README.md` and C4 views | Proposed target architecture | Validate boundaries and deployment assumptions |
| ADR-0001…ADR-0005 | Accepted | Preserve accepted decisions; update only through explicit successor decisions |
| Issues #5…#10 | Open implementation backlog | Check readiness and dependencies; do not start implementation |
| Issues #14, #17, #18 | Open Phase 0 tracking/work items | Track Phase 0 exit, constraints, evaluation and validation-gate preparation; Issue #26 is complete through merged [PR #28](https://github.com/b3slavko/ppaass/pull/28) |
| `docs/ROADMAP.md` | Planning baseline, including UX/UI work | Phase outcomes and exit gate |
| `AGENTS.md` | Current agent operating rules | Planning, human approval and UX/UI review requirements |

## 3. Scope

### In scope

- Primary analyst persona, stakeholder roles and representative analyst journey.
- Lightweight discovery with representative analysts/stakeholders: tasks, context, pain points, current workarounds, constraints and accessibility needs.
- The core analyst journey from source/process information capture through structured findings, quality feedback and next best action; include decision points, uncertainty and exception paths.
- Initial UX principles and usability requirements for the MVP, including understandable system status, visible evidence/provenance, uncertainty, correction/rejection of suggestions and explicit human approval boundaries.
- Low-fidelity, static UI wireframes delivered as standalone HTML files. The wireframes should cover the agreed critical analyst journey and key screens/states, be reviewable in a browser without a build tool, and make navigation between the main steps understandable. Use lightweight CSS (including responsive behavior where useful); do not introduce a frontend framework, production application code or backend dependencies. Small amounts of JavaScript are permitted only when essential to demonstrate a prototype interaction, and must not be mistaken for implemented product behavior.
- MVP outcome, scope boundaries, non-goals and minimum usable outputs.
- Review and disposition of the five existing ADRs.
- Complete C4 Level 3 component documentation for every application container in the approved Level 2 view (Web Application, Backend API, Authorization and Project Policy, Agent Runtime, Quality Engine, AI Gateway, Document Service and Background Worker where retained; data stores are documented through their interfaces, responsibilities and data boundaries).
- C4 Level 4 design documentation for every component identified at Level 3. Use implementation-neutral code-level views (for example, module/package/class and key sequence views) to show responsibilities, interfaces, important dependencies, data structures and control flow where meaningful. Avoid speculative class-by-class designs where implementation choices are not yet approved.
- A component catalogue and traceability matrix linking Level 2 containers → Level 3 components → Level 4 design elements → relevant ADRs, domain concepts and planned implementation Issues.
- Domain policy questions that affect Phase 1 or the MVP: process representation, process versioning, knowledge confirmation, evidence provenance/retention and quality-rule ownership.
- Data classification assumptions, project isolation, access-control expectations, human approval and treatment of untrusted documents.
- Hybrid deployment boundaries and initial operational constraints.
- AI-provider constraints relevant to data handling, portability, cost visibility and later integration; vendor selection only if demonstrably needed now.
- MVP and pilot success measures, including usability/task outcome measures, baseline approach and go/no-go evidence.
- Phase exit review and handoff to Phase 1.
- Prepare a separate, owner-approved Phase 0.5 plan for empirical user validation and a thin prototype before any Phase 1 implementation.

### Explicitly out of scope

- Application code, API endpoints, UI implementation or infrastructure provisioning.
- Exhaustive source-code/API signatures, final class designs or implementation-specific Level 4 detail for technology choices that remain undecided; document options, constraints and open decisions instead.
- High-fidelity visual design, detailed design system, frontend framework selection, production UI implementation or production-grade interactive prototypes. These are Phase 3 activities. Phase 0 HTML wireframes are deliberately low-fidelity discovery/validation artifacts, not production UI.
- PostgreSQL schema, migrations or pgvector implementation (Issue #5).
- Workflow state machine implementation (Issue #6).
- Project Memory implementation or retrieval implementation (Issue #7).
- Quality Engine rules/implementation (Issue #8).
- AI Gateway/provider integration (Issue #9).
- End-to-end vertical slice implementation (Issue #10).
- Production security certification, legal opinion, regulatory compliance sign-off or a live pilot. Appropriate specialists and accountable stakeholders must be involved where needed.
- Detailed design of future phases beyond decisions needed to unblock the next phase.

## 4. Assumptions and constraints

1. Initial context remains **hybrid**, **small scale**, with **quality as the primary priority**. Phase 0 must translate this direction into concrete data-location, access and operating constraints rather than silently treating it as a complete deployment design.
2. The modular-monolith direction is accepted under ADR-0001, including enforced module boundaries and evidence-based service extraction.
3. In the MVP, exactly one analyst is the sole in-app user and decision-maker for each analysis. Process owners and SMEs are offline information sources; they are not in-app reviewers or approvers. The analyst remains subject to organizational authority outside the application.
4. LLM output is untrusted candidate material. It cannot itself confirm facts, authorize access, execute privileged actions or override deterministic Quality Gates.
5. PostgreSQL is the accepted transactional source of truth; pgvector remains optional and requires a concrete retrieval use case (ADR-0004).
6. No provider, hosting service, legal regime, data-retention duration, numerical target or budget is assumed without evidence and approval.
7. UX discovery should use representative users and permissioned material. Do not collect unnecessary personal, confidential or sensitive process data.
8. Phase 0 defines user needs and interaction principles, not a final visual language or frontend technology. HTML wireframes are disposable/iterable design artifacts and do not select or constrain the eventual frontend stack.
9. Work proceeds through the existing Issues and focused PRs. No implementation phase begins before this plan is approved.
10. C4 Level 3/4 documentation describes the proposed target architecture, not implemented software. Its depth must be sufficient to guide Phase 1–3 without prematurely freezing details that belong to implementation.

## 5. Work breakdown and execution sequence

W0.1–W0.4 are **complete as Phase 0 design baselines**: W0.1 is explicitly desk-based (not empirical user validation); W0.2 covers ADR-0001–0005, C4 L3/L4, traceability and all 56 component contracts; W0.3 is complete as a data/security/evidence design baseline; W0.4 is complete through merged PR #56 and closed Issue #18. The project owner accepted the delivered 56-component contract documentation set and Issue #29 is closed. These contracts remain design artifacts, not implementation evidence. W0.5 has an evidence-based exit review and Phase 0.5 handoff prepared in [the Phase 0 exit review and Phase 0.5 plan](phase-plans/phase-0-exit-review-and-phase-0.5-plan.md), pending explicit project-owner approval. W0.6's protocol, three-session template and Go/Iterate/Stop framework are prepared, but the Phase 0.5 plan, recruitment, prototype work and data processing are not yet authorized. Phase 1 implementation Issues #5–#10 remain blocked.

| ID | Workstream | Issue | Planned output | Depends on | Status |
|---|---|---|---|---|
| W0.1 | Persona, scenario, analyst journey, HTML wireframes and MVP boundaries | [#15](https://github.com/b3slavko/ppaass/issues/15) | Approved persona, stakeholder roles, current-state tasks/pain points, core journey, low-fidelity standalone HTML wireframes for the critical journey, UX principles, usability requirements, outputs, scope and non-goals | Representative analyst/stakeholder availability | **Complete (Phase 0 baseline)** — approved direction and accepted research limitation documented in [PR #24](https://github.com/b3slavko/ppaass/pull/24) and [UX baseline](ux/README.md); representative-user validation moved to the mandatory pre-implementation Phase 0.5 gate |
| W0.2 | Architecture decisions, C4 L3/L4, traceability and component contracts | [#16](https://github.com/b3slavko/ppaass/issues/16) (ADR dispositions — complete); [#26](https://github.com/b3slavko/ppaass/issues/26) (L4 and traceability — complete); [#29](https://github.com/b3slavko/ppaass/issues/29) (contract standard and 56 contracts — complete) | Accepted ADR dispositions; L3 views for all 8 in-scope application containers (56 components); L4 design and traceability for all 56; contract standard and 56 component contract records across B0–B9 | W0.1 and policy inputs | **Complete** — L3 [PR #27](https://github.com/b3slavko/ppaass/pull/27), L4 [PR #28](https://github.com/b3slavko/ppaass/pull/28), contract standard/plan [PR #30](https://github.com/b3slavko/ppaass/pull/30), execution batches [PRs #33, #34, #38, #42, #44, #46, #48 and #50](https://github.com/b3slavko/ppaass); integrated review in [B9 report](architecture/contracts/b9-integrated-review.md). Project owner accepted the delivered contract documentation set; Issue #29 closed. |
| W0.3 | Data, evidence and operational constraints | [#17](https://github.com/b3slavko/ppaass/issues/17) | Data/trust boundaries, evidence policy, human controls, hybrid constraints and specialist review needs; include UX implications of evidence visibility and approval controls | W0.1; relevant stakeholders | **Complete (Phase 0 design baseline)** — documented in [PRs #51–#54](https://github.com/b3slavko/ppaass); Issue #17 closed. Deferred owner/specialist approvals remain gates before real-data or production activation. |
| W0.4 | MVP and pilot success measures | [#18](https://github.com/b3slavko/ppaass/issues/18) | Metric definitions, collection/baseline method, task/usability measures, pilot evaluation and go/no-go evidence | W0.1; W0.3 | **Complete (evaluation design)** — [PR #56](https://github.com/b3slavko/ppaass/pull/56) merged; Issue #18 closed. No empirical sessions or thresholds approved. |
| W0.5 | Phase 0 exit review and handoff | [#14](https://github.com/b3slavko/ppaass/issues/14) | Evidence-based Phase 0 closure, unresolved-risk register and handoff to the validation gate | W0.1–W0.4 and contract owner review (#29) | **Prepared for project-owner approval** — see [exit review and Phase 0.5 plan](phase-plans/phase-0-exit-review-and-phase-0.5-plan.md). |
| W0.6 | Prepare and execute the mandatory pre-implementation validation gate | New Phase 0.5 execution Issue to be created only after plan approval | Exactly 3 moderated sessions; anonymized customer-service scenario and PDF corpus; thin prototype; M01–M12 measures; Go/Iterate/Stop evidence | W0.1; W0.3; W0.4; explicit project-owner approval and applicable data/security prerequisites | **Preparation complete; execution not authorized.** The detailed plan is submitted for approval in the Phase 0 exit review. |

### Proposed PR sequence

1. **PR A — Product and UX discovery baseline:** document the persona, stakeholder roles, current analyst tasks/pain points, representative journey, expected outputs, human decision points, UX principles, usability/accessibility needs, MVP scope and non-goals; add low-fidelity standalone HTML wireframes for the critical analyst journey (proposed location: `docs/ux/wireframes/`). Link to Issue #15. The HTML files should include concise usage/context notes, screen/state coverage and links between relevant screens; keep them easy to open locally in a browser without a build step.
2. **PR B — Architecture and C4 decomposition:** ADR dispositions are complete in [Issue #16](https://github.com/b3slavko/ppaass/issues/16), and the eight L3 views plus 56-component catalogue are merged in [PR #27](https://github.com/b3slavko/ppaass/pull/27). The Level 4 design documentation for all 56 L3 components and the L2→L3→L4→ADR→Domain→Issue traceability matrix were merged in [PR #28](https://github.com/b3slavko/ppaass/pull/28), linked to [Issue #26](https://github.com/b3slavko/ppaass/issues/26). This workstream is complete. Preserve accepted ADRs; any material new decision requires explicit project-owner approval.
3. **PR C — Constraints and governance:** document data classification, evidence handling, retention, access/human-approval expectations, untrusted-input controls, hybrid operating constraints and their implications for analyst-facing evidence and approval interactions. Link to Issue #17.
4. **PR D — Evaluation baseline:** add MVP/pilot measurement definitions and the evaluation protocol, including task completion, comprehension, evidence use and trust/approval clarity where measurable. Link to Issue #18.
5. **PR E — Contract owner review and Phase 0 closure:** completed through the accepted B0–B9 documentation set and closed Issue #29. The remaining W0.5 exit review and Phase 0.5 handoff are documented in [the Phase 0 exit review](phase-plans/phase-0-exit-review-and-phase-0.5-plan.md), pending project-owner approval.

PRs may be combined only if doing so improves review without mixing unrelated decisions. No PR may mark a decision accepted without its explicit approval record.

## 6. Decision register — options requiring human input

The following are decision prompts, not pre-approved decisions. Recommendations are starting points for discussion.

| Decision | Options and consequences | Initial recommendation | Required approver |
|---|---|---|---|
| Primary user | Process analyst as primary user; process owner/SME as co-user; or multiple equal personas. Multiple primary personas expand MVP scope and UX complexity. | Start with one primary analyst persona; treat SME/process owner as reviewer/approver unless research shows otherwise. | Project owner / product stakeholders |
| MVP scenario | Narrow interview/document-to-process-analysis journey; process-map review/improvement journey; or broad process-management lifecycle. Broader scope increases integration and governance work. | One narrow, representative journey: capture source material → structure process activities/roles → identify gaps/findings → deterministic quality feedback → analyst next action. | Project owner / representative analysts |
| Analyst experience priorities | Optimize first for speed/low friction, transparency/control, or guided learning. These priorities affect interaction flow and information density. | Prioritize transparency, evidence traceability and analyst control; reduce friction without hiding uncertainty or approval boundaries. Validate with analysts. | Project owner / representative analysts |
| Process notation | Ordered activities with limited relations; BPMN-compatible graph; or free-form model. BPMN improves expressiveness but increases modeling and validation complexity. | Begin with ordered activities and only the relations required by the approved scenario; revisit BPMN after user validation. | Product/domain stakeholders |
| Versioning granularity | Immutable whole-process snapshots vs independently versioned subprocesses. Fine-grained versioning adds merge and consistency complexity. | Whole-process immutable snapshots for MVP, consistent with the domain baseline. | Product/domain stakeholders |
| Knowledge confirmation | Analyst confirms all; role/type/risk-based approval; or SME/process-owner confirmation for selected claims. A single global approver may be too restrictive. | Keep suggestions non-confirmed; define configurable, type/risk-based human confirmation with explicit authority. | Process owner / governance stakeholders |
| Evidence storage | Store source copies; retain references only; or hybrid by source type. Copies improve availability but create retention, permission and deletion obligations. | Prefer authorized references and metadata initially; copy source content only where there is a clear use case and approved retention/access policy. | Data owner / security / legal as applicable |
| Data retention | Fixed retention; project-configurable retention; source-system governed retention. Each option changes deletion and audit behavior. | Preserve source-system authority where possible; define explicit retention for derived records and audit metadata after stakeholder review. | Data owner / privacy or legal specialist |
| Quality rule ownership | Centrally managed rules; project-configurable rules; or hybrid. Configurability increases governance and reproducibility needs. | Centrally versioned baseline rules for MVP; defer project overrides until a validated need exists. | Product/domain stakeholders |
| Deployment boundary | Hybrid with selected data/services on-premises and managed services; fully self-hosted; or managed cloud. Each has different operations, data residency and cost implications. | Retain hybrid as the planning direction, then explicitly decide which data and components may cross each boundary. | Project owner / IT / security |
| AI provider strategy | Single provider initially; provider-neutral adapter with one selected provider; or multi-provider from the start. Multi-provider increases testing and operational cost. | Keep a provider-neutral gateway contract but begin with one approved provider; do not build multi-provider routing without a requirement. | Project owner / security / procurement as applicable |
| Pilot success thresholds | Set numeric targets now; establish baseline first; or use qualitative gate only. Arbitrary targets can mislead. | Agree metric definitions and collection first; set numeric thresholds after baseline/analyst review unless credible baseline data already exists. | Product owner / pilot sponsor |

A decision can be marked **Deferred** only when its impact on Phase 1 is bounded and it has an owner plus a revisit trigger/phase.

## 7. Expected deliverables

- Product/MVP definition with persona, stakeholder roles, scenario, expected outputs, boundaries and non-goals.
- Analyst discovery summary: tasks, pain points, current workarounds, accessibility needs and core journey.
- UX principles and initial usability requirements, including evidence visibility, uncertainty communication, correction/rejection and human approval.
- Low-fidelity HTML UI wireframes for the agreed critical analyst journey, including the key screens/states and navigable links between them; the files are design artifacts, not production implementation.
- Updated ADRs and ADR index with explicit status and approval evidence; or a decision log explaining why an ADR remains Proposed/Deferred.
- Complete C4 Level 3 component decomposition for every application container in the approved Level 2 scope, including responsibilities, interfaces, dependencies and external interactions.
- Level 4 design documentation for every Level 3 component, covering its logical structure, key types/modules, contracts, important data and control flows where useful; mark implementation-dependent details as provisional.
- A component catalogue and traceability matrix connecting L2 containers, L3 components, L4 elements, ADRs, domain concepts and implementation Issues.
- Data, evidence, privacy/security and human-approval constraints document.
- Hybrid deployment and operational constraints summary.
- MVP/pilot measurement specification and evaluation protocol, including relevant UX measures.
- Phase 0 decision/risk/assumption log with unresolved items and owners.
- Phase 0 closure evidence and a Phase 1 handoff.

## 8. Acceptance criteria and exit gate

**Status note (2026-12-20):** The evidence disposition for each criterion is consolidated in [Phase 0 Exit Review](phase-plans/phase-0-exit-review-and-phase-0.5-plan.md). This section is retained as the original exit checklist; use the review document as the current status record. Phase 0 closure and Phase 0.5 execution remain subject to explicit project-owner approval.

Phase 0 is complete only when all criteria below are evidenced:

- [ ] **Scenario approved:** a representative analyst scenario specifies user goals, system behavior, human decision points, inputs, outputs and at least one exception/uncertainty path.
- [ ] **MVP boundary approved:** inclusions, non-goals and expected MVP outputs are explicit and approved.
- [ ] **User needs understood:** representative analyst input is documented, or limitations in access to representative users are explicitly recorded and accepted by the project owner.
- [ ] **Journey and UX baseline reviewed:** the core analyst journey, key pain points, UX principles and usability requirements are documented and reviewed.
- [ ] **HTML wireframes reviewed:** standalone HTML files cover the agreed critical journey and its key screens/states, can be opened in a browser without a build step, provide understandable navigation between screens, and have been reviewed with the project owner and, where available, representative analysts. Findings and resulting changes are recorded. The wireframes are explicitly labeled as low-fidelity concepts, not implemented product behavior.
- [ ] **Trust and control needs explicit:** the requirements explain how users distinguish suggestions from confirmed facts, inspect evidence, correct/reject suggestions and identify required approval actions.
- [ ] **Accessibility needs considered:** relevant accessibility needs and initial usability/accessibility acceptance considerations are documented; no unsupported conformance claim is made.
- [ ] **C4 Level 3 coverage complete:** every in-scope application container in the approved Level 2 view has a component decomposition, or an explicit rationale for being treated as a simple container with no meaningful internal components. Responsibilities, interfaces, dependencies and trust/data boundaries are clear.
- [x] **C4 Level 4 coverage complete:** every component identified at Level 3 has corresponding Level 4 design documentation, or an explicit rationale why a code-level view is not meaningful at this stage. The documentation identifies key modules/types, contracts, data/control flows and unresolved implementation choices without pretending they are implemented. Delivered through merged PR #28; structural coverage was checked for all 56 components.
- [ ] **Component contract coverage complete and accepted:** the contract standard and all 56 component records are present across B0–B9, with integrated consistency review completed; the records remain Draft until the project owner explicitly accepts them. Issue #29 remains open pending that review/acceptance.
- [ ] **Architecture traceability complete:** a catalogue/matrix maps all L2 containers to L3 components and L4 elements and links them to relevant ADRs, domain concepts and implementation Issues; no component is silently omitted.
- [ ] **ADR disposition complete:** ADR-0001 through ADR-0005 each have an explicit status and rationale; approvals are recorded and the index is consistent.
- [ ] **Domain policies bounded:** process notation/versioning, knowledge confirmation, evidence policy and quality-rule ownership are decided or explicitly deferred with owner, impact and revisit trigger.
- [ ] **Data/security constraints documented:** data categories, project access boundaries, untrusted-document treatment, model data minimization and human-approval requirements are documented; specialist review needs are assigned.
- [ ] **Hybrid/operational constraints documented:** data placement, environment boundaries, secret handling, backup/recovery expectations and operational ownership assumptions are sufficiently clear for Phase 1 planning.
- [ ] **Measures approved:** MVP/pilot measures have definitions, collection methods, owners and an approved threshold or baseline-setting method; relevant UX measures are included where feasible.
- [ ] **Traceability complete:** each material decision links to its Issue/PR/ADR and records approver/date or explicit deferred status.
- [ ] **Validation gate prepared:** a detailed Phase 0.5 plan, research protocol, anonymized scenario, PDF corpus plan, prototype boundary, observation metrics and Go/Iterate/Stop criteria are prepared and approved.
- [ ] **Handoff approved:** Phase 0 closure is evidenced; the next active plan is Phase 0.5, not the persistence implementation phase. A detailed Phase 1 plan is prepared and approved only after a successful Phase 0.5 Go decision.
- [ ] **No premature implementation:** no Phase 1 implementation has begun before Phase 0 exit approval.

Evidence must come from merged PRs, approved decision records and documented stakeholder review—not from open PRs, draft text or an agent's assertion.

## 9. Validation and evidence strategy

- Review every deliverable for consistency with `AGENTS.md`, `docs/ROADMAP.md`, the domain baseline, C4 views and ADRs.
- Validate C4 coverage systematically: enumerate Level 2 containers, verify one Level 3 decomposition per applicable container, enumerate all Level 3 components, and verify Level 4 documentation or a recorded exclusion for each.
- Check consistency of component names, responsibilities, interfaces and dependencies across L2/L3/L4; check links from the component catalogue to diagrams, ADRs, domain concepts and Issues.
- Keep Level 4 at logical/code-structure design level. Do not invent concrete class signatures or technology choices that depend on ADRs still awaiting approval.
- Check all relative Markdown links and Issue/PR references.
- Verify ADR status consistency between each ADR and the index.
- For product/UX decisions, retain evidence of the analyst input or review method, assumptions, findings and approval. Do not represent an unvalidated hypothesis as a user requirement.
- Open each HTML wireframe in a browser and inspect all linked screens/states; check basic responsive behavior and keyboard-reachable links/controls. Record any manual limitations. Do not claim automated accessibility conformance from this lightweight review.
- For product/policy decisions, retain a decision record with options considered, chosen outcome, rationale, approver and date.
- For pilot measures, verify that each metric can actually be collected from the planned workflow without unnecessary sensitive-data capture.
- No application tests are expected in Phase 0 because this phase is documentation and decision alignment only. Do not report application tests as passed.
- Run Markdown/link checks if an available repository workflow or local tool exists; otherwise record the limitation in the relevant PR.

## 10. Risks, dependencies and mitigations

| Risk / dependency | Impact | Mitigation / response |
|---|---|---|
| No representative analyst/stakeholder input | MVP and UX may solve the wrong problem | Identify interview/review participants before approving the scenario; record unavailable perspectives and limitations |
| UX assumptions mistaken for validated needs | Rework and poor adoption | Label hypotheses, capture evidence and review key journey with representative analysts |
| ADRs accepted without understanding consequences | Expensive architectural rework | Review alternatives and guardrails; require explicit decision-owner approval |
| Unclear data sensitivity or retention | Privacy/security exposure and rework in ingestion/storage | Involve data/security/legal owners; defer ingestion decisions if unresolved |
| Hybrid deployment interpreted too broadly | Unclear data boundaries and operational ownership | Define data/component placement and trust boundaries explicitly |
| Overly broad MVP | Delayed validation and implementation complexity | Select one representative journey and document non-goals |
| Evidence and approval controls are hard to understand | Analysts may over-trust suggestions or miss required decisions | Make evidence visibility, uncertainty and approval actions explicit UX requirements; validate during pilot |
| Accessibility needs are discovered too late | Costly interaction rework and exclusion | Capture known needs during discovery; validate critical journeys in later design and pilot phases |
| HTML wireframes are mistaken for implemented UI or become an accidental technology commitment | Stakeholders may assume functionality or frontend choices that are not approved | Label wireframes as conceptual; keep them static/low-fidelity and technology-neutral; explicitly defer production UI and framework decisions to Phase 3 |
| C4 L3/L4 documentation becomes speculative or inconsistent | Prematurely frozen design, gaps between containers/components, or expensive implementation rework | Derive decomposition from approved L2 boundaries and domain/ADR evidence; maintain a coverage matrix; label assumptions and unresolved choices; review all levels together |
| Arbitrary success thresholds | Misleading pilot outcome | Define measures first; establish baseline before committing numerical thresholds |
| Unclear human authority | Model suggestions may be treated as approved facts/actions | Specify approval roles and keep model output non-authoritative |
| Missing specialist reviewers | False confidence in security/legal decisions | Record specialist review as a prerequisite; do not claim certification |

## 11. Required human decisions and approval gates

The project owner/stakeholders must approve:

1. The primary analyst persona and representative MVP scenario.
2. MVP boundaries and explicit non-goals.
3. The core analyst journey, UX priorities, initial usability requirements and low-fidelity HTML wireframes.
4. The disposition of ADRs and any material architecture decision.
5. Data/evidence retention, privacy, access and human-approval policies.
6. The hybrid deployment/data-boundary assumptions.
7. The MVP/pilot evaluation measures and go/no-go approach.
8. Phase 0 exit and authorization to prepare/start the Phase 0.5 validation gate. Phase 1 implementation requires a separate Go decision and approved Phase 1 plan.

Where legal, privacy, security, procurement, accessibility or enterprise IT expertise is required, the project owner must identify the accountable reviewer. The agent must not substitute its own judgment for that approval.

## 12. Progress log

| Date | Update | Evidence |
|---|---|---|
| 2026-12-19 | Phase 0 plan refreshed on `main` after PR #23 merged; UX/UI discovery, journey and usability requirements incorporated. | [PR #23](https://github.com/b3slavko/ppaass/pull/23); Issues #14–#18 |
| 2026-12-19 | ADR-0001 through ADR-0005 explicitly accepted by the project owner; ADR index aligned. | [ADR index](architecture/decisions/README.md); Issue #16 |
| 2026-12-19 | C4 Level 3 complete for all 8 in-scope application containers (56 components); L4 coverage and full traceability for all 56 components merged in PR #28. | [PR #27](https://github.com/b3slavko/ppaass/pull/27); [PR #28](https://github.com/b3slavko/ppaass/pull/28); [Issue #26](https://github.com/b3slavko/ppaass/issues/26) |
| 2026-12-19 | Project owner approved the Phase 0 plan; Phase 0 execution is authorized. This approval does not approve individual ADRs or authorize Phase 1 implementation. | Project-owner approval in project conversation |
| 2026-12-19 | Added low-fidelity standalone HTML UI wireframes to Phase 0 scope and exit criteria; implementation was pending at the time of this planning update. | `docs/ACTIVE_PHASE.md`; Issue #15 |
| 2026-12-19 | Expanded Phase 0 architecture work to require complete C4 Level 3 decomposition for all in-scope application containers and Level 4 design documentation for every identified component, with a coverage/traceability matrix. No diagrams or component specifications have been created by this plan update. | `docs/ACTIVE_PHASE.md`; Issue #16 |
| 2026-12-19 | Started W0.1 with a clearly labeled desk-based persona/scenario/MVP hypothesis and a static, navigable HTML wireframe. No analyst interviews or usability sessions are claimed. | [PR #24](https://github.com/b3slavko/ppaass/pull/24); [UX discovery draft](ux/README.md); [HTML wireframe](ux/wireframes/mvp-analyst-journey.html); Issue #15 |
| 2026-12-19 | Project owner approved the single-analyst conversational workspace, four artifact views and MVP direction; accepted the desk-based research limitation and froze further wireframe iteration in Phase 0. Representative-user validation and ergonomic refinement were originally deferred to development/pilot. | Project-owner decisions in project conversation; [PR #24](https://github.com/b3slavko/ppaass/pull/24); Issue #15 |
| 2026-12-20 | Incorporated analyst feedback by adding a mandatory pre-implementation validation gate (Phase 0.5). The approved conversation-first direction remains the baseline, but the prototype will test it against a restrained structured alternative. No Phase 1 implementation is authorized until the prototype is evaluated and a Go decision is recorded. | Analyst feedback received 2026-12-20; updated [Project Roadmap](ROADMAP.md) and this plan |
| 2026-12-20 | Completed contract batches B0–B9 for all 56 C4 L3 components and completed the integrated cross-contract review. The project owner accepted the delivered contract documentation set; Issue #29 was closed as completed. | [Contract integrated review](architecture/contracts/b9-integrated-review.md); Issue #29; merged PRs #30, #33, #34, #38, #42, #44, #46, #48 and #50 |
| 2026-12-20 | Completed W0.3 as a Phase 0 design baseline after auditing all five acceptance criteria; deferred owner/specialist approvals and real-data activation gates remain explicit. | [Issue #17](https://github.com/b3slavko/ppaass/issues/17); [PRs #51–#54](https://github.com/b3slavko/ppaass) |\n| 2026-12-20 | Started W0.4 MVP and pilot success measures. | [Issue #18](https://github.com/b3slavko/ppaass/issues/18) |

Update this log and the workstream status table during each substantial Phase 0 session. Do not mark work complete until its evidence is linked.

## 13. Change control

- Keep `docs/ROADMAP.md` at phase/outcome level and this file at Phase 0 execution detail.
- Routine planning-document maintenance follows the exception in `AGENTS.md`; it does not require a separate Issue or PR. Keep changes traceable with a concise commit message.
- Material changes to Phase 0 scope, exit criteria, dependencies or decision recommendations require project-owner approval.
- Keep Issues actionable and avoid duplicating this plan's full narrative in each Issue.
- Do not begin Phase 0.5 research/prototype execution until its detailed active-phase plan is approved.
- Do not begin Phase 1 implementation until Phase 0 is formally closed, Phase 0.5 has produced an explicit Go decision, and the Phase 1 plan is approved.


## Phase 0 completion record (2026-12-20)

**Disposition:** Phase 0 is complete only as a product, architecture and governance design baseline. The project-owner exit review is recorded in [PR #57](https://github.com/b3slavko/ppaass/pull/57); the PR remains subject to review and merge. The Phase 0.5 validation gate is mandatory before Phase 1 implementation.

| Workstream | Outcome | Evidence / limitation |
|---|---|---|
| W0.1 Product and UX | Complete as an owner-approved desk-based baseline | [PR #24](https://github.com/b3slavko/ppaass/pull/24); no empirical analyst validation. |
| W0.2 Architecture and contracts | Complete as design artifacts | ADR-0001–0005; C4 L3/L4 and traceability in [PR #27](https://github.com/b3slavko/ppaass/pull/27) and [PR #28](https://github.com/b3slavko/ppaass/pull/28); 56 contracts B0–B9 accepted as documentation, not implementation. |
| W0.3 Data, evidence and security | Complete as design baseline | [PR #51–#54](https://github.com/b3slavko/ppaass); owner/specialist approvals, retention periods, legal basis and provider data-class approvals remain outstanding. |
| W0.4 Evaluation design | Complete as evaluation design | [PR #56](https://github.com/b3slavko/ppaass/pull/56); M01–M12 and three-session template; no empirical results or approved numerical thresholds. |
| W0.5 Exit review and handoff | Prepared for owner approval | [PR #57](https://github.com/b3slavko/ppaass/pull/57); Issue #14 remains the tracking record. |

### Phase 0 exit limitations and mandatory gates

- Persona, journey and UX ergonomics remain desk-based hypotheses; no representative-user sessions have been conducted.
- C4 and component contracts are documentation baselines; no implementation or diagram-rendering evidence is implied.
- No browser, accessibility, integration, penetration, load, restore or production-readiness tests are claimed.
- Named accountable owners, specialist approvals, data classification decisions, retention periods, legal basis and external AI provider/data-class approvals remain unresolved.
- The 80% traceability threshold remains unapproved.
- Phase 1 implementation Issues #5–#10 remain blocked until Phase 0.5 receives a Go decision and a separate Phase 1 plan is approved.

The detailed Phase 0.5 work, including the approved prototype component register (42 Core / 4 Light / 10 Out), is maintained separately in [Phase 0.5 Plan](phase-0.5-plan.md).

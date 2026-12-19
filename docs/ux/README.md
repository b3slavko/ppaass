# Product and UX Discovery — Phase 0 / W0.1

- **Status:** Project-owner-approved Phase 0 product/UX baseline; representative-user validation deferred to development and pilot
- **Related work:** [Issue #15](https://github.com/b3slavko/ppaass/issues/15)
- **Phase plan:** [Phase 0](../ACTIVE_PHASE.md)
- **Wireframe:** [MVP analyst journey (standalone HTML)](wireframes/mvp-analyst-journey.html)
- **Evidence status:** Desk-based hypothesis reviewed and accepted by the project owner. No representative analyst interviews, observed task walkthroughs or usability sessions have been conducted; this limitation is explicit and remains a validation item for development/pilot.

## 1. Purpose and evidence boundary

This document turns the existing Process Analysis Coach concept and domain baseline into a reviewable product hypothesis. It is intended to make stakeholder discussion concrete, not to claim that user research has validated the proposed persona, pain points or workflow.

Evidence used:
- The project goal and previously documented Process Analysis Coach concept.
- The technology-neutral [domain model and application contracts](../domain/README.md).
- The approved Phase 0 plan and its explicit recommendation to prioritize transparency, evidence traceability and analyst control.

Evidence not yet available:
- Interviews or observation with representative process analysts.
- Confirmation of the analyst's current tools, task frequency, pain points and time costs.
- Validation of the proposed workflow and wireframes with analysts or process owners.
- Accessibility requirements from intended users or the target organization.

All statements about user needs below are therefore **hypotheses to validate** unless explicitly marked as an existing project constraint.

## 2. Confirmed MVP product direction

The project owner confirmed the following UX and scope decisions on 2026-12-19:

- The primary work surface is a continuous analyst–agent conversational workspace.
- The four existing wireframe screens are retained as structured artifact views accessible from that workspace; they are not a sequential wizard.
- Each analysis has exactly one analyst. That analyst is the only in-product user, supplies all information and context, and makes all analysis decisions.
- Multi-analyst collaboration and separate in-product reviewer/approver roles are outside MVP scope.

These decisions define the current design baseline. The project owner approved retaining the four artifact views and the conversational workspace direction, and confirmed that further wireframe optimization is deferred until development, when ergonomics can be improved using feedback and ideas from actual users. This approval is not evidence of completed user research.

### Project-owner disposition (2026-12-19)

The project owner accepted this desk-based product/UX baseline as the Phase 0 direction and closed the current wireframe-design activity. The HTML wireframe is frozen as a conceptual reference; no further mockup iteration is planned in Phase 0. UX ergonomics and detailed interaction refinements will be revisited during development using feedback from intended users. This disposition accepts the research limitation for this phase; it does not convert persona or workflow hypotheses into empirically validated user needs.

## 3. Proposed primary persona

### Process analyst — primary user (provisional)

**Goal:** Understand and improve a business process using incomplete or heterogeneous source material, while retaining control over interpretation and recommendations.

**Typical responsibilities (hypothesis):**
- Collect process descriptions from interviews, documents and existing process artifacts.
- Structure activities, roles, handoffs, inputs and outputs.
- Identify ambiguity, missing information, risks and improvement opportunities.
- Explain findings to process owners and obtain confirmation where required.
- Produce traceable analysis outputs and propose next steps.

**Likely constraints (hypothesis):**
- Source material may be incomplete, inconsistent or out of date.
- Process knowledge may be distributed across people and documents.
- The analyst must distinguish observed facts from assumptions and AI-generated suggestions.
- Recommendations need evidence and may require review by a process owner or subject-matter expert.

**Needs to validate:** role seniority, process-analysis method, notation familiarity, common source types, collaboration model, accessibility needs, expected deliverable formats and authority to confirm business facts.

### MVP collaboration boundary: one analyst per analysis

An MVP analysis has exactly one assigned analyst as its sole in-product user and decision-maker. That analyst supplies all context and source material, answers the agent's questions, corrects generated candidates, and makes every analysis decision. The MVP does not include multi-analyst collaboration, shared editing, role-based review queues, or separate in-product approver personas.

Process owners, SMEs, sponsors, security/data owners and IT operators may exist around the analyst as offline information sources or organizational stakeholders. They are not additional users participating in the same MVP analysis. The analyst gathers and enters any relevant information from them and remains responsible for recording its provenance and status. The MVP does not provide direct collaboration or approval flows for these external stakeholders. This boundary does not grant the analyst authority to make organizational decisions outside their remit; it only defines who interacts with the MVP.

## 4. Proposed MVP scenario

**Scenario:** One analyst works with the Process Analysis Coach agent in a continuous conversational workspace to prepare a structured assessment of one bounded business process from permissioned documents and/or information gathered by the analyst. The agent asks focused questions, structures candidate activities and roles, identifies gaps and evidence-linked findings, invokes deterministic quality assessment, and proposes the next useful action. The analyst supplies all information, resolves ambiguity and makes every decision.

### Preconditions

- The analyst is authorized to work in the selected project.
- Source material is permissioned for the intended use.
- The process boundary and analysis objective are stated.
- The system can preserve source references and distinguish source facts from generated candidates.

### Main journey

1. **Create an analysis context.** The analyst selects a project, names the process and states the analysis objective.
2. **Register source material.** The analyst adds or references documents/interview notes and checks that the material is in scope. The system records provenance metadata; source access is not inferred from a filename or model output.
3. **Structure the process.** The system may propose ordered activities, roles, handoffs and inputs/outputs. The analyst edits, accepts or rejects each candidate and can mark unknowns.
4. **Review findings.** The system presents candidate gaps, risks or improvement opportunities with evidence references, explanation and uncertainty. The analyst inspects the supporting passage/source and corrects or rejects unsupported suggestions.
5. **Evaluate quality.** A deterministic quality assessment evaluates the structured process against a named, versioned rule set. Results explain missing or insufficient information; model-generated text does not override the assessment.
6. **Choose the next action.** The system recommends one actionable next step grounded in current gaps and workflow state. The analyst decides whether to perform it, request clarification or stop.
7. **Inspect artifacts and conclude.** The analyst opens the generated process structure, findings and quality assessment as dedicated artifact views, corrects them through the conversation or direct editing, and prepares an output for use outside the MVP. All analysis decisions remain with the sole analyst.

### Exception and uncertainty paths

- **Missing or inaccessible source:** show the source as unavailable; do not fabricate extracted content. Allow the analyst to replace the reference or continue with a visible limitation.
- **Conflicting sources:** show both provenance trails and mark the claim as disputed/uncertain; do not silently apply last-write-wins.
- **Low-confidence or unsupported candidate:** retain it as a suggestion or hypothesis, show why evidence is insufficient, and allow correction/rejection.
- **Quality gate not met:** explain the missing input and propose a next action; do not present the process as passed.
- **Permission denied:** stop access to the project/source and explain the authorization boundary without revealing protected content.
- **Analyst interruption:** preserve an understandable draft/review state; exact persistence and recovery behavior remains subject to architecture decisions.

## 5. Expected MVP outputs

The proposed minimum analyst-facing outputs are:

1. A process summary with explicit scope and version.
2. A structured activity/role/handoff representation with unknowns visible.
3. A list of findings and improvement opportunities, each linked to evidence or explicitly marked unsupported.
4. A deterministic quality assessment with rule-set version, result explanations and missing-evidence indicators.
5. A prioritized next-best-action suggestion with rationale.
6. A review-ready summary that separates confirmed facts, analyst assumptions, disputed claims and model-generated candidates.

These are proposed product outputs, not implemented capabilities.

## 6. MVP boundaries

### Include in the MVP hypothesis

- Exactly one analyst per analysis; that analyst is the sole in-product user, information provider and decision-maker.
- One conversational analyst–agent workspace as the primary interaction surface.
- Four dedicated artifact views: analysis setup/context, process structure, findings/evidence, and quality/next action.
- One project and one bounded process context per analysis.
- Source references and provenance metadata for permissioned material.
- Structured, editable process activities and roles; use a lightweight ordered representation initially.
- Candidate findings with visible evidence, uncertainty and human review.
- Deterministic, versioned quality rules and explainable results.
- One context-aware next-best-action recommendation.
- A review-ready summary with clear status distinctions, prepared by the analyst for use outside the MVP.

### Explicit non-goals

- Full BPMN modeling/conformance or process simulation.
- Enterprise process repository, portfolio management or process mining.
- Automated execution of process changes or external tasks.
- Autonomous approval/confirmation of business facts.
- Automatic access to enterprise repositories or identity directories without an approved integration.
- Broad document-management, collaboration or workflow automation platform.
- Multi-agent orchestration or multi-provider AI routing as an MVP requirement.
- Benefits realization tracking, advanced dashboards or predictive analytics.
- Production UI design-system or frontend framework selection in Phase 0.

## 7. UX principles and initial usability requirements

| Principle | Requirement / observable behavior |
|---|---|
| Evidence before assertion | Every material candidate finding shows a source reference or an explicit unsupported/uncertain state. |
| Suggestions are not facts | Distinguish model-generated candidates, analyst assumptions, disputed claims and human-confirmed facts visually and textually. |
| Analyst remains in control | Provide clear edit, accept, reject and defer actions; no suggestion becomes confirmed solely because a model produced it. |
| Explain quality results | Each quality result identifies the rule/version, outcome and missing or insufficient input. |
| Make uncertainty actionable | State what is unknown, why it matters and what the analyst can do next. |
| Preserve context | Keep project, process version, source provenance and current analysis status visible. |
| Prevent silent destructive changes | Show meaningful status/version changes and require confirmation for consequential actions. |
| Conversation as the primary workspace | Keep the analyst–agent conversation central; use focused prompts, concise answers, contextual evidence and visible decision requests. The agent should ask rather than silently fill material gaps. |\n| Artifacts remain inspectable | Keep the four artifact views accessible from the workspace; they are persistent, structured representations of the analysis, not the primary navigation flow. |\n| Reduce cognitive load | Present one primary next action at a time; progressively disclose detailed evidence and rule explanations. |
| Accessible by default | Use semantic headings/controls, keyboard-reachable navigation, visible focus, readable contrast, non-color status labels and responsive layouts. Validate with representative users and applicable accessibility guidance later. |
| Honest system status | Separate completed, in-progress, blocked, failed and awaiting-human-review states; do not imply background work or synchronization has completed without evidence. |

## 8. Wireframe coverage

The [standalone HTML wireframe](wireframes/mvp-analyst-journey.html) is organized around one primary work area plus four artifact views:

| Surface | User goal | Key states represented |
|---|---|---|
| Main work area — analyst ↔ agent | Explain the task, provide information, answer agent questions, inspect suggestions and decide what happens next | Agent asks for missing context; source-backed proposal; uncertainty; analyst decision; waiting/working states |
| Artifact 01 — Analysis context | Inspect project/process scope and registered source material | Scope, objective, source provenance and access status |
| Artifact 02 — Process structure | Inspect candidate activities, roles and unknowns | Suggested vs analyst-reviewed; missing role/owner |
| Artifact 03 — Findings and evidence | Inspect evidence-linked candidates | Needs review; disputed/unsupported; analyst decision |
| Artifact 04 — Quality and next action | Understand deterministic quality outcome and recommendation | Pass/attention/blocked; next action awaiting analyst decision |

The four existing screens are retained as artifact views, not sequential wizard steps. The conversational work area is the default landing surface and the primary interaction model. The wireframe is static and illustrative; it does not implement a real agent, persistence, authorization or quality evaluation.

## 9. Open questions for review

| Question | Initial recommendation | Required input |
|---|---|---|
| Does the conversational workspace make it easy for the sole analyst to supply context, answer questions and control the analysis? | Validate with a representative analyst using a realistic, sanitized task. | Representative analyst |
| What is the first process-analysis method and output format? | Start with structured activities/roles and a review-ready report; defer BPMN. | Analysts / domain stakeholders |
| Which source types must the first journey support? | Choose one or two permissioned source types after observing current practice. | Analysts / data owner |
| How should the sole analyst record facts they cannot personally verify? | Preserve source provenance and distinguish reported, inferred, disputed and analyst-confirmed information; organizational authority remains outside the MVP's user-role model. | Project owner / governance |
| Is the proposed end-to-end journey representative and valuable? | Validate using a recent, bounded process-analysis task. | Representative analysts / sponsor |
| What must the review-ready summary contain? | Process scope, activities, roles, evidence-linked findings, quality results and next action. | Analysts / process owners |
| Which accessibility requirements or assistive technologies are relevant? | Gather organizational standards and user needs before detailed UI design. | Intended users / accessibility reviewer |

## 10. Discovery and review plan

The Phase 0 review is complete as a desk-based baseline and project-owner direction, with the following explicit limitation:

1. The project owner reviewed and approved the single-analyst boundary, conversational workspace, four artifact views and MVP direction on 2026-12-19.
2. No representative analyst was available for an interview, observed task walkthrough or usability session during this workstream.
3. The project owner accepted this limitation for Phase 0 and deferred validation to development/pilot.
4. The persona, current-state pain points and detailed usability assumptions remain hypotheses until validated with intended users.
5. During development, usability findings and resulting changes must be recorded in focused Issues/PRs; do not treat the current HTML wireframe as production behavior or a frontend commitment.

### Review record

| Review | Status | Evidence / outcome |
|---|---|---|
| Desk-based concept draft | Complete | Existing project concept and domain baseline |
| Project-owner review | Complete | Project owner approved the interaction direction and accepted the desk-based baseline on 2026-12-19; see the disposition above and Issue #15. |
| Representative analyst review | Deferred | No representative analyst interview or observed task walkthrough was conducted in Phase 0; project owner accepted this limitation and deferred validation to development/pilot. |
| Wireframe walkthrough | Deferred | Mockup iteration is frozen for Phase 0; ergonomics will be revisited with actual user feedback during development. |

## 11. References

- [Phase 0 execution plan](../ACTIVE_PHASE.md)
- [Project roadmap](../ROADMAP.md)
- [Domain model and application contracts](../domain/README.md)
- [Issue #15 — analyst persona, MVP scenario and product boundaries](https://github.com/b3slavko/ppaass/issues/15)

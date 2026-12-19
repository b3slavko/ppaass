# Product and UX Discovery — Phase 0 / W0.1

- **Status:** Draft proposal for project-owner and representative-analyst review
- **Related work:** [Issue #15](https://github.com/b3slavko/ppaass/issues/15)
- **Phase plan:** [Phase 0](../ACTIVE_PHASE.md)
- **Wireframe:** [MVP analyst journey (standalone HTML)](wireframes/mvp-analyst-journey.html)
- **Evidence status:** Desk-based hypothesis only; no representative analyst interviews or usability sessions have been conducted for this draft.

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

## 2. Proposed primary persona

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

### Secondary stakeholders

| Stakeholder | Proposed responsibility | Boundary |
|---|---|---|
| Process owner / SME | Supplies context; reviews process facts and findings; confirms decisions within delegated authority | Not assumed to be the primary day-to-day user |
| Project sponsor | Defines desired outcome and accepts MVP/pilot scope | Does not automatically approve process facts |
| Security / data owner | Defines permitted data, access, retention and source handling | Must approve relevant data policies |
| IT / platform operator | Confirms deployment, identity, backup and operational constraints | Not a product persona unless research shows otherwise |

This stakeholder split is provisional and requires project-owner confirmation.

## 3. Proposed MVP scenario

**Scenario:** An analyst prepares a structured assessment of one bounded business process from permissioned documents and/or interview notes, reviews candidate process activities and roles, examines evidence-linked findings, and receives a deterministic quality assessment plus a suggested next action.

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
7. **Share/review.** The analyst prepares a structured analysis summary for process-owner/SME review. Confirmation of business facts remains an explicit human decision.

### Exception and uncertainty paths

- **Missing or inaccessible source:** show the source as unavailable; do not fabricate extracted content. Allow the analyst to replace the reference or continue with a visible limitation.
- **Conflicting sources:** show both provenance trails and mark the claim as disputed/uncertain; do not silently apply last-write-wins.
- **Low-confidence or unsupported candidate:** retain it as a suggestion or hypothesis, show why evidence is insufficient, and allow correction/rejection.
- **Quality gate not met:** explain the missing input and propose a next action; do not present the process as passed.
- **Permission denied:** stop access to the project/source and explain the authorization boundary without revealing protected content.
- **Analyst interruption:** preserve an understandable draft/review state; exact persistence and recovery behavior remains subject to architecture decisions.

## 4. Expected MVP outputs

The proposed minimum analyst-facing outputs are:

1. A process summary with explicit scope and version.
2. A structured activity/role/handoff representation with unknowns visible.
3. A list of findings and improvement opportunities, each linked to evidence or explicitly marked unsupported.
4. A deterministic quality assessment with rule-set version, result explanations and missing-evidence indicators.
5. A prioritized next-best-action suggestion with rationale.
6. A review-ready summary that separates confirmed facts, analyst assumptions, disputed claims and model-generated candidates.

These are proposed product outputs, not implemented capabilities.

## 5. MVP boundaries

### Include in the MVP hypothesis

- One analyst-led process-analysis journey.
- One project and one bounded process context per analysis.
- Source references and provenance metadata for permissioned material.
- Structured, editable process activities and roles; use a lightweight ordered representation initially.
- Candidate findings with visible evidence, uncertainty and human review.
- Deterministic, versioned quality rules and explainable results.
- One context-aware next-best-action recommendation.
- A review-ready summary with clear status distinctions.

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

## 6. UX principles and initial usability requirements

| Principle | Requirement / observable behavior |
|---|---|
| Evidence before assertion | Every material candidate finding shows a source reference or an explicit unsupported/uncertain state. |
| Suggestions are not facts | Distinguish model-generated candidates, analyst assumptions, disputed claims and human-confirmed facts visually and textually. |
| Analyst remains in control | Provide clear edit, accept, reject and defer actions; no suggestion becomes confirmed solely because a model produced it. |
| Explain quality results | Each quality result identifies the rule/version, outcome and missing or insufficient input. |
| Make uncertainty actionable | State what is unknown, why it matters and what the analyst can do next. |
| Preserve context | Keep project, process version, source provenance and current analysis status visible. |
| Prevent silent destructive changes | Show meaningful status/version changes and require confirmation for consequential actions. |
| Reduce cognitive load | Present one primary next action at a time; progressively disclose detailed evidence and rule explanations. |
| Accessible by default | Use semantic headings/controls, keyboard-reachable navigation, visible focus, readable contrast, non-color status labels and responsive layouts. Validate with representative users and applicable accessibility guidance later. |
| Honest system status | Separate completed, in-progress, blocked, failed and awaiting-human-review states; do not imply background work or synchronization has completed without evidence. |

## 7. Wireframe coverage

The [standalone HTML wireframe](wireframes/mvp-analyst-journey.html) covers these conceptual screens in one navigable document:

| Screen | User goal | Key states represented |
|---|---|---|
| 01 — Analysis setup | Define project/process context and source material | Ready to continue; source access/provenance reminder |
| 02 — Process structure | Review candidate activities, roles and unknowns | Suggested vs analyst-reviewed; missing role/owner |
| 03 — Findings review | Inspect evidence-linked candidates | Needs review; disputed/unsupported; accept/edit/reject |
| 04 — Quality and next action | Understand deterministic quality outcome and choose next step | Pass/attention/blocked; recommendation awaiting analyst decision |

The wireframe is static and illustrative. Links demonstrate navigation only; no backend, persistence, authorization or real AI/quality evaluation is implemented.

## 8. Open questions for review

| Question | Initial recommendation | Required input |
|---|---|---|
| Is the process analyst the single primary MVP persona? | Yes; treat process owner/SME as reviewer unless discovery indicates otherwise. | Project owner and representative analysts |
| What is the first process-analysis method and output format? | Start with structured activities/roles and a review-ready report; defer BPMN. | Analysts / domain stakeholders |
| Which source types must the first journey support? | Choose one or two permissioned source types after observing current practice. | Analysts / data owner |
| Who may confirm process facts and knowledge claims? | Explicit human authority by claim/risk type; never infer authority. | Process owner / governance |
| Is the proposed end-to-end journey representative and valuable? | Validate using a recent, bounded process-analysis task. | Representative analysts / sponsor |
| What must the review-ready summary contain? | Process scope, activities, roles, evidence-linked findings, quality results and next action. | Analysts / process owners |
| Which accessibility requirements or assistive technologies are relevant? | Gather organizational standards and user needs before detailed UI design. | Intended users / accessibility reviewer |

## 9. Discovery and review plan

Before treating the persona, pain points or scenario as approved:

1. Review this proposal with the project owner and at least one representative process analyst, if available.
2. Walk through a recent, permissioned process-analysis task; record steps, artifacts, workarounds, decisions and exceptions without collecting unnecessary sensitive content.
3. Ask the analyst to complete the wireframe journey using a realistic but sanitized example. Observe comprehension, evidence inspection, correction/rejection and next-action selection.
4. Record findings, changed assumptions and unresolved questions in this document or a linked decision record.
5. Obtain explicit project-owner approval for persona, scenario, MVP boundary and wireframe baseline. Record the approver and date; keep the issue open until its acceptance criteria are evidenced.

### Review record

| Review | Status | Evidence / outcome |
|---|---|---|
| Desk-based concept draft | Complete | Existing project concept and domain baseline |
| Project-owner review | Pending | To be recorded |
| Representative analyst review | Pending | Participant and method to be recorded; if unavailable, record limitation and obtain explicit acceptance |
| Wireframe walkthrough | Pending | Tasks, observations and resulting changes to be recorded |

## 10. References

- [Phase 0 execution plan](../ACTIVE_PHASE.md)
- [Project roadmap](../ROADMAP.md)
- [Domain model and application contracts](../domain/README.md)
- [Issue #15 — analyst persona, MVP scenario and product boundaries](https://github.com/b3slavko/ppaass/issues/15)

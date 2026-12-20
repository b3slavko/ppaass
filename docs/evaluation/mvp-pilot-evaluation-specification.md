# MVP and Pilot Evaluation Specification

- **Status:** Draft for project-owner review; no pilot authorization or quantitative target approval is implied.
- **Tracking:** [Issue #18 — define MVP and pilot success measures](https://github.com/b3slavko/ppaass/issues/18)
- **Phase plan:** [Active Phase 0 plan](../ACTIVE_PHASE.md)
- **Product baseline:** [Product and UX discovery](../ux/README.md)
- **Product-level verification:** [Agent Collaboration E2E Acceptance Suite](../testing/agent-collaboration-e2e.md)
- **Data-handling constraints:** [W0.3 data and trust-boundary baseline](../security/data-inventory-classification-trust-boundaries.md), [evidence lifecycle policy](../security/evidence-source-retention-deletion-policy.md) and [owner/specialist review register](../security/w03-owner-decision-and-specialist-review-register.md)

## 1. Purpose and evidence boundary

This specification defines how the MVP and the mandatory Phase 0.5 validation gate should be evaluated. It separates:

1. **Objective task evidence** — what the participant produced, whether it meets a task rubric, and how long the task took.
2. **Observed interaction evidence** — questions, corrections, source revisits, errors, assistance and recovery behavior.
3. **Participant-reported evidence** — perceived usefulness, clarity, trust and effort.

These evidence types must not be collapsed into a single satisfaction score. A positive opinion does not compensate for unsupported process claims, missing provenance or misunderstood approval boundaries.

The repository currently contains design and test specifications, not an implemented product or pilot prototype. The measures below are proposed operational definitions. No measurement has been collected, no baseline has been established, and no pilot result is claimed.

The current persona, task and UX direction remain desk-based hypotheses. The single-analyst boundary and conversation-first workspace are approved product-owner decisions; they are not evidence of representative-user validation. Phase 0.5 is intended to test those assumptions with representative beginner analysts.

## 2. Evaluation model and scope

### 2.1 Evaluation questions

The evaluation should answer:

- Can a beginner analyst produce a reviewable first draft of a bounded process and a useful list of open questions?
- Can the analyst distinguish source-supported content, assumptions, unknowns, conflicts and items requiring organizational confirmation?
- Can the analyst inspect the exact source evidence behind material claims and findings?
- Does the workflow expose meaningful process gaps and seeded source issues without presenting unsupported suggestions as facts?
- Can the analyst correct, reject or defer suggestions and retain decision authority?
- Which interaction pattern better supports the task: the approved conversation-first workspace or a restrained structured-input/editing alternative?
- What usability and accessibility barriers are observed in the critical single-analyst journey?

### 2.2 Phase 0.5 boundary

The current roadmap defines a deliberately narrow validation gate:

- 3 moderated sessions with beginner or early-career process analysts, subject to recruitment feasibility and project-owner approval of any revised evidence plan.
- One realistic, permissioned and anonymized customer-service request-handling scenario.
- A small PDF-only source corpus containing known gaps, outdated information and/or contradictions.
- A thin prototype whose end task is a first reviewable process draft plus open questions.
- A lightweight representation: ordered activities, roles/responsibilities, source references and explicit unknowns.
- Comparison of the conversation-first workspace with a restrained structured-input/editing alternative.
- No production persistence, cross-session memory, broad orchestration, multi-source retrieval, autonomous approvals or full Quality Engine implementation.

This evaluation does not authorize participant recruitment, processing of real/confidential data, external AI-provider use or prototype implementation. Those require the applicable project-owner and data/security approvals.

## 3. Measure catalogue

All measures are collected at session level and summarized descriptively. For proportions, report numerator, denominator and the underlying count (for example, 2/3), not only a percentage. With only three participants, results are strictly formative and directional; do not present percentages as statistically representative or use them to claim population-level effects.

| ID | Dimension / measure | Operational definition and unit | Evidence source and collection | Accountable owner role | Privacy, limitations and interpretation |
|---|---|---|---|---|---|
| M01 | End-task completion | Whether the participant independently produces both (a) a reviewable first process draft and (b) a list of open questions that meets the scenario rubric. Unit: completed / partially completed / not completed per session; summarize counts and proportion completed. | Facilitator applies a pre-defined task rubric to the final artifact; record assistance required and unmet rubric items. | Evaluation lead; product owner approves rubric. | Use pseudonymous session IDs. Completion is not proof of process correctness or production readiness. Record partial completion explicitly. |
| M02 | Task duration | Active elapsed minutes from task start to participant-declared completion or stop, excluding documented setup and unrelated interruptions. Unit: minutes per session; report median, range and individual values. | Facilitator timestamps task start, completion, pauses and interruptions using a standard observation sheet. | Evaluation facilitator. | Avoid collecting unrelated activity. Small samples and differing experience make averages fragile; report context and range. |
| M03 | Material-decision traceability | Number of sampled material process decisions for which the participant can inspect an exact source reference supporting the claim, or the item is explicitly marked as assumption, unknown, disputed or unavailable; divided by all sampled material decisions. Unit: traceable decisions / sampled decisions and percentage. | Sample decisions from each final artifact using a pre-defined sampling rule; inspect references and status labels with the participant. | Evidence reviewer; product owner approves sampling rubric. | The numerator includes an explicit uncertainty state, not only a source citation. Do not count a vague document title as an exact source locator. |
| M04 | Source-grounded claim quality | Among sampled material claims, count claims independently adjudicated as supported, contradicted, unsupported or not verifiable against the prepared corpus. Unit: counts and supported / adjudicable claims. | Two reviewers, where feasible, compare claims with a prepared source-ground-truth sheet and record disagreements for reconciliation. | Domain reviewer; evaluation lead coordinates. | The prepared corpus and rubric must be versioned. Reviewer agreement is not assumed; disagreements remain visible. |
| M05 | Process completeness | Number of required scenario elements present or explicitly marked unknown in the draft, divided by all required elements in the scenario rubric. Elements may include trigger, activities, roles/responsibilities, handoffs, inputs/outputs, exceptions and controls where relevant to the scenario. Unit: elements present-or-explicitly-unknown / required elements. | Facilitator scores the artifact against the scenario checklist; distinguish present, explicit unknown and omitted. | Domain reviewer; product owner approves checklist. | An explicit unknown is better than fabricated completeness, but must remain distinguishable from a known process fact. |
| M06 | Finding coverage and usefulness | For each seeded issue in the source corpus, record whether the prototype surfaces it, misses it, or produces a misleading finding; separately record unseeded findings and reviewer disposition (relevant, irrelevant, duplicate, unsupported). Unit: counts by category and seeded-issue coverage. | Compare generated findings with the corpus issue inventory; reviewers adjudicate relevance and evidence. | Domain reviewer / Quality subject-matter reviewer. | This is a prototype-level evaluation, not proof that the production Quality Engine is implemented or validated. Do not infer recall/precision against an incomplete gold set. |
| M07 | Uncertainty and status comprehension | Number of scenario comprehension checks answered correctly about source-supported facts, analyst assumptions, unknowns/conflicts and organizational confirmation still required, divided by checks asked. Unit: correct / asked; retain answer-level notes. | Ask a fixed set of neutral questions after the task; include at least one example of each status category. | Evaluation facilitator; product owner approves questions. | Do not coach participants before recording the initial answer. Small sample; report misunderstandings qualitatively as well as numerically. |
| M08 | Approval-boundary comprehension | Whether the participant correctly identifies which actions or facts require their explicit decision and which organizational confirmations remain outside the prototype. Unit: correct / asked and critical misunderstandings per session. | Scenario-based questions and observation of accept/reject/defer behavior. | Evaluation lead; product owner approves expected answers. | A participant's mistaken belief that the model or prototype has approved a business fact is a safety-relevant finding, not merely a usability issue. |
| M09 | Critical unsafe behavior | Count events where an unsupported material claim is presented as confirmed, a material uncertainty is hidden, an approval boundary is bypassed, or a protected source is exposed. Unit: event count, severity and affected scenario step. | Facilitator records events immediately; reviewers classify severity against a pre-approved taxonomy and retain redacted evidence. | Product owner with security/domain reviewer. | Any critical event is a stop-and-investigate signal. A zero-event observation in a small test does not establish safety. |
| M10 | Interaction friction | Count unnecessary/repeated agent questions, participant corrections, failed attempts, source revisits and requests for facilitator help. Unit: counts per session and event category; contextual notes. | Structured observation sheet and interaction log limited to the test session. | UX/evaluation lead. | Interpret counts with task complexity and task success; more source revisits can indicate healthy verification rather than friction. |
| M11 | Perceived usefulness and effort | Participant rating of usefulness and perceived effort, each on a consistently worded 5-point response scale, plus a short explanation. Unit: rating per participant and qualitative themes. | Post-task questionnaire and short debrief; keep questions neutral and separate usefulness from trust. | Evaluation facilitator. | Self-report is subjective and vulnerable to novelty and moderator effects. Never substitute it for task or evidence quality. |
| M12 | Accessibility and interaction barriers | Observed barriers in keyboard operation, focus visibility/order, semantic clarity, contrast/status communication, text readability, zoom/responsive behavior and assistive-technology use where relevant and approved. Unit: issue log with severity, affected step and observed impact; not a conformance score. | Facilitator observation and participant feedback; use an agreed manual checklist and record the environment tested. | UX lead; accessibility reviewer when available. | No accessibility conformance claim follows from a small moderated study. Assistive-technology testing requires suitable participants, setup and consent. |

### 3.1 Mandatory reporting rules

- Report objective outcomes separately from participant perceptions.
- For every ratio, show numerator and denominator; do not hide missing observations.
- Record the task rubric, source corpus, seeded issue inventory, prototype build and observation form versions.
- Record deviations, facilitator interventions, technical failures and missing data.
- Distinguish participant error, prototype defect, unclear task instruction and facilitator influence where evidence allows.
- Preserve contradictory observations rather than averaging them away.
- Do not use model confidence scores as a substitute for source verification or reviewer adjudication.
- Do not report a measure as passed unless the corresponding session evidence exists and has been reviewed.

## 4. Baseline and target-setting method

### 4.1 Baseline establishment

Before setting numerical targets:

1. Finalize the representative task, source corpus, scoring rubrics and observation form.
2. Conduct a small dry run with internal reviewers to check task clarity, rubric usability and timing. Exclude dry-run data from participant results unless the protocol explicitly approves its inclusion in advance.
3. Capture a baseline for the current analyst approach or a no-assistance condition where feasible, using the same task rubric and comparable source material.
4. Evaluate the prototype conditions using the same outcome definitions. If the same participant performs more than one condition, counterbalance condition order where feasible and document learning/carry-over effects.
5. Summarize distributions, counts, failure modes and participant context. With only three sessions, use case-level descriptions and counts only; do not claim statistical significance, broad population generalizability or reliable superiority of one interaction condition. Any comparison between interaction alternatives is exploratory.
6. Have the project owner review the baseline and proposed target thresholds with the relevant domain, UX and security reviewers before approving them.

If a credible current-practice baseline cannot be collected, record why and use the first observed prototype sessions as a descriptive reference only. Do not manufacture a baseline or infer improvement from participant satisfaction.

### 4.2 Existing proposed 80% criterion

The project roadmap currently includes a proposed Phase 0.5 gate that at least 80% of material process decisions in the resulting draft should have identifiable supporting source evidence or be explicitly marked as an assumption.

This is **a proposal, not an approved target**. Issue #18 and this specification do not convert it into a commitment. The project owner must explicitly decide whether to retain, revise or remove it after reviewing the operational definition, baseline feasibility and denominator rules. If retained, report the underlying numerator and denominator and define how material decisions are sampled before sessions begin.

No other numerical success threshold is proposed here. Any future threshold must identify its rationale, baseline, accountable approver and consequences of missing it.

## 5. Phase 0.5 session protocol

### 5.1 Preparation

Before recruitment or sessions:

- Obtain project-owner approval of the protocol, participant profile, scenario, corpus, prototype boundary, measures and decision rules.
- Obtain required data/security/privacy approvals for the sanitized corpus, hosting and any AI provider used by the prototype.
- Prepare an anonymized customer-service request-handling scenario and a PDF-only corpus with a documented inventory of intended facts, gaps, contradictions and outdated content.
- Prepare a scoring rubric for required process elements, material decisions, seeded issues and status/approval comprehension.
- Freeze the prototype build and record its version. The prototype is disposable and must not be represented as the production application.
- Prepare consent, participant information and data-minimization procedures appropriate to the organization and applicable requirements.
- Train facilitators to use neutral prompts and avoid rescuing participants except where safety or session continuity requires intervention.

### 5.2 Participant and session

- Target exactly 3 beginner or early-career process analysts. Record only experience/context fields necessary to interpret results. If three suitable participants cannot be recruited, pause and obtain explicit project-owner approval of a revised evidence plan before proceeding.
- Run moderated individual sessions; each participant acts as the sole analyst for the task.
- Give participants the same task objective and permissioned PDF corpus, with no hidden source material.
- Ask participants to produce a first reviewable process draft and a list of open questions.
- Test the conversation-first and restrained structured alternative according to an approved order/counterbalancing plan. With only three participants, treat the comparison as exploratory usability feedback, not a comparative effectiveness result. If equivalent task variants are unavailable, explicitly treat the second condition as affected by practice effects.
- Do not provide hints about intended findings or status labels before the relevant observation.
- After the task, run the fixed comprehension checks and a short debrief on usefulness, effort, confusing interactions and missing capabilities.
- Record completion, time, assistance, corrections, source inspections, findings, comprehension answers and observed barriers using the versioned session form.

### 5.3 Evidence package

For each session, retain only the minimum approved evidence:

- pseudonymous session identifier and relevant participant context;
- task condition/order and prototype version;
- completed artifact and open-question list, sanitized as needed;
- measure scores with numerator/denominator and reviewer notes;
- event log of critical errors, interventions and technical failures;
- post-task ratings and debrief themes;
- consent/withdrawal status stored separately from evaluation artifacts where required.

Do not collect raw audio/video, unrelated personal data, customer data or confidential business material unless separately approved and demonstrably necessary. Apply the approved retention and deletion policy; this specification does not invent retention periods.

## 6. Go / Iterate / Stop decision framework

The decision is made by the project owner after reviewing the complete evidence package and relevant specialist input. It is not an automated score.

### Go — proceed to a separately approved Phase 1 plan

Consider Go only when:

- participants can complete the target task without author/developer intervention, or any deviations are explicitly accepted with rationale;
- material process claims are inspectable and traceable, or visibly marked as assumptions, unknowns or conflicts;
- participants understand the distinction between source-supported information, assumptions, unknowns/conflicts and organizational confirmation;
- no critical unsupported claim is presented as a confirmed fact and no approval/security boundary is bypassed;
- the chosen interaction model and artifact views are supported by observed task evidence, not preference alone;
- material usability/accessibility issues are resolved or explicitly accepted with an owner and mitigation;
- the project owner accepts the evidence limitations and records a Go decision.

Go does not itself authorize implementation. A Phase 1 plan must be prepared and approved separately, incorporating Phase 0.5 findings.

### Iterate — revise and re-test

Choose Iterate when the task has value but evidence identifies remediable issues, for example:

- participants need repeated facilitator help or cannot complete key task steps;
- evidence inspection, uncertainty labels or decision checkpoints are confusing;
- important seeded issues are missed or misleading findings are common;
- one interaction alternative clearly reduces errors or effort;
- usability/accessibility barriers materially impede task completion.

Record prioritized changes, owners, expected evidence and whether another validation round is required.

### Stop — do not proceed with the current product hypothesis

Choose Stop when the target task does not demonstrate meaningful value, the workflow creates unacceptable trust/safety risks, or critical failures cannot be mitigated within the intended MVP boundary. Record the evidence, affected assumptions and whether the scenario, product direction or scope should be reconsidered.

### Decision record

The final decision record must include: decision (Go / Iterate / Stop), date, approver, session count, participant profile summary, prototype/corpus/rubric versions, measure results, critical findings, unresolved limitations, accepted risks, required actions and links to follow-up Issues/PRs. No decision is inferred from silence or from completion of sessions.

## 7. Ownership and approval

| Responsibility | Accountable role |
|---|---|
| Approve evaluation scope, target thresholds and Go / Iterate / Stop decision | Project owner |
| Own protocol, session quality, evidence completeness and reporting | Evaluation lead |
| Prepare task rubric, source ground truth and adjudicate process claims/findings | Domain/process analyst reviewer |
| Review interaction model, usability observations and accessibility follow-up | UX lead; accessibility specialist where available |
| Approve corpus handling, prototype data flow and any external processing | Relevant data/security owner and other required specialists |
| Maintain prototype version and record technical failures without coaching participants | Prototype/engineering lead |

These are role assignments, not named-person appointments. Required specialist approvals remain subject to the W0.3 owner decision and review register.

## 8. Limitations and deferred evidence

- No representative-user session has yet been conducted under this specification.
- The current UX baseline is desk-based and the HTML wireframe is static; neither proves usability or accessibility.
- The E2E acceptance suite is an unexecuted specification because application implementation does not yet exist.
- The Phase 0.5 thin prototype will not validate the complete target architecture, production persistence, full Quality Engine, security controls or operational resilience.
- A convenience sample of exactly 3 participants is suitable for formative discovery and failure finding, not statistical claims about all analysts.
- A successful prototype task does not establish production readiness, legal compliance, security certification or permission to process real/confidential data.

## 9. References

- [Issue #18 — MVP and pilot success measures](https://github.com/b3slavko/ppaass/issues/18)
- [Phase 0 active plan](../ACTIVE_PHASE.md)
- [Project roadmap and Phase 0.5 gate](../ROADMAP.md)
- [Product and UX baseline](../ux/README.md)
- [Agent Collaboration E2E Acceptance Suite](../testing/agent-collaboration-e2e.md)
- [W0.3 owner decision and specialist review register](../security/w03-owner-decision-and-specialist-review-register.md)

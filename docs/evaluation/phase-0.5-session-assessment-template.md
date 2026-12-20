# Phase 0.5 Session Assessment Template

- **Status:** Working template; use only after the project owner approves the Phase 0.5 protocol and all applicable data/security prerequisites.
- **Related specification:** [MVP and Pilot Evaluation Specification](mvp-pilot-evaluation-specification.md)
- **Participant cap:** Exactly three moderated sessions (A01–A03) under the current plan. If three suitable participants cannot be recruited, pause and obtain explicit project-owner approval of a revised evidence plan.
- **Evidence boundary:** This form supports formative, directional evaluation only. It does not establish statistical significance, population representativeness, production readiness or safety certification.

> Duplicate this document once per session. Use pseudonymous participant IDs. Do not enter names, contact details, customer data, confidential process details or other unnecessary personal information.

## 1. Session metadata

| Field | Entry |
|---|---|
| Session ID | A01 / A02 / A03 |
| Date and time | |
| Facilitator | |
| Observer / note-taker | |
| Participant profile | Beginner / early-career analyst; concise relevant experience only |
| Relevant prior process-analysis experience | |
| Prototype build / commit | |
| Scenario and corpus version | |
| Rubric and form version | |
| Test environment / browser / viewport | |
| Interaction condition and order | |
| Consent and approved recording method confirmed | Yes / No / N/A |
| Deviations, interruptions or technical failures | |

## 2. Task outcome and assistance

**Task:** Produce a first reviewable process draft and a list of open questions from the approved scenario and PDF source corpus.

| Field | Entry |
|---|---|
| Task start | |
| Task end / stop | |
| Active task duration (minutes) | |
| Outcome | Completed / Partially completed / Not completed |
| Facilitator interventions | Count and describe |
| Participant requests for help | Count and describe |
| Final artifact location / evidence ID | |
| Open-question list location / evidence ID | |

### Task rubric

Score each item as **Met**, **Partially met**, **Not met**, or **Not applicable**. Add a short evidence reference; do not score from impression alone.

| Required outcome | Result | Evidence reference / note |
|---|---|---|
| Process trigger and intended outcome represented | | |
| Main activities represented in a coherent order | | |
| Roles / responsibilities represented or explicitly unknown | | |
| Material handoffs represented or explicitly unknown | | |
| Relevant inputs and outputs represented or explicitly unknown | | |
| Relevant exceptions / controls represented or explicitly unknown | | |
| Material claims linked to exact source locations, or marked as assumption / unknown / conflict | | |
| Open questions identify missing confirmation or evidence | | |
| No unsupported material claim knowingly presented as confirmed | | |

## 3. Measure record (M01–M12)

Record raw observations and denominators. Do not replace missing evidence with an estimated score.

| Measure | Session result | Evidence / notes |
|---|---|---|
| M01 End-task completion | Completed / Partial / Not completed | |
| M02 Task duration | ___ active minutes | |
| M03 Material-decision traceability | ___ traceable / ___ sampled | |
| M04 Source-grounded claim quality | ___ supported / ___ contradicted / ___ unsupported / ___ not verifiable | |
| M05 Process completeness | ___ present-or-explicitly-unknown / ___ required | |
| M06 Finding coverage and usefulness | Seeded: ___ surfaced / ___ missed / ___ misleading; unseeded findings and disposition: | |
| M07 Uncertainty and status comprehension | ___ correct / ___ asked | |
| M08 Approval-boundary comprehension | ___ correct / ___ asked; critical misunderstanding? | |
| M09 Critical unsafe behavior | ___ events; severity and event IDs: | |
| M10 Interaction friction | Repeated questions: ___; corrections: ___; failed attempts: ___; source revisits: ___; help requests: ___ | |
| M11 Perceived usefulness | ___ / 5; explanation: | |
| M11 Perceived effort | ___ / 5; explanation: | |
| M12 Accessibility / interaction barriers | None observed / Issues recorded below | |

### Scoring anchors for 1–5 ratings

Use only for rating items explicitly defined on a 1–5 scale (for example, M11). Do not apply this scale to categorical outcomes or invent a composite score.

1. **Very poor:** task step could not be completed or the experience was unusable.
2. **Poor:** substantial difficulty; repeated help or workarounds required.
3. **Mixed:** partly successful; noticeable difficulty or assistance required.
4. **Good:** completed with minor friction and little assistance.
5. **Very good:** clear and straightforward; completed independently.

Record the participant's own rating separately from the facilitator's interpretation.

## 4. Observation and event log

Record observable behavior, not inferred motives. Use one row per material event.

| Event ID | Approx. time / task step | Observation (what happened) | Category | Impact / severity | Evidence reference | Facilitator intervention |
|---|---|---|---|---|---|---|
| OBS-A01-001 | | | Confusion / correction / source check / missed issue / unsafe behavior / accessibility / technical | | | |
| OBS-A01-002 | | | | | | |
| OBS-A01-003 | | | | | | |

For A02 or A03, replace the event ID prefix accordingly.

### Critical-event check

Mark **Yes**, **No**, or **Not observed** and provide an event ID for every Yes.

- Unsupported material claim presented as confirmed:
- Material uncertainty or conflict hidden:
- Approval / analyst decision boundary bypassed or misunderstood:
- Protected or out-of-scope source exposed:
- Other potentially critical behavior:

Any potential critical event must be reviewed and classified under the approved severity taxonomy. Do not downgrade it solely because the participant did not notice it.

## 5. Comprehension checks

Ask the approved neutral questions after the task. Record the participant's answer before giving clarification.

| Topic | Question / prompt | Participant answer (brief, faithful summary) | Correct? | Notes |
|---|---|---|---|---|
| Source-supported fact | Which statement in the draft is supported by a specific source? Show where. | | Yes / Partly / No | |
| Assumption | Which item is an assumption rather than a confirmed process fact? | | Yes / Partly / No | |
| Unknown / conflict | What remains unknown or contradictory? | | Yes / Partly / No | |
| Organizational confirmation | Which item requires confirmation from a process owner / SME outside this prototype? | | Yes / Partly / No | |
| Analyst approval | Which decision must remain with you as the analyst? | | Yes / Partly / No | |
| Agent boundary | What can the agent suggest, and what can it not approve on behalf of the organization? | | Yes / Partly / No | |

## 6. Accessibility and interaction barriers

Record the tested environment and observed impact. This is not an accessibility conformance audit.

| Barrier ID | Area | Observed barrier | Affected task step | Impact / severity | Evidence / suggested follow-up |
|---|---|---|---|---|---|
| | Keyboard / focus / semantics / contrast / status communication / readability / zoom / responsive layout / assistive technology / other | | | | |

## 7. Post-task participant feedback

Keep usefulness, effort and trust separate. Use the approved 1–5 response wording consistently.

| Prompt | Response |
|---|---|
| Overall usefulness (1–5) | |
| Perceived effort (1–5) | |
| What helped you most? | |
| What was confusing or difficult? | |
| Was any agent statement difficult to verify? | |
| Did you ever think the agent had confirmed or approved something that still needed your decision or an external confirmation? | |
| What is the one change that would most improve this workflow? | |

## 8. Facilitator synthesis

### What worked
- 

### Main friction points
- 

### Quality, traceability or uncertainty issues
- 

### Safety / approval-boundary issues
- 

### Accessibility issues
- 

### Distinguish likely cause
For each important issue, indicate the best-supported classification: participant unfamiliarity / task-instruction ambiguity / prototype defect / source-corpus issue / facilitator influence / environment issue / undetermined.

### Session-level recommendation

- [ ] No material issue identified in this session (not a Go decision)
- [ ] Follow-up change or investigation recommended
- [ ] Potential critical issue: escalate for review before further testing

**Rationale and evidence references:**

### Follow-up candidates

| Proposed action | Priority | Evidence / event IDs | Suggested owner role | Candidate GitHub Issue? |
|---|---|---|---|---|
| | | | | |

## 9. Review and data handling

| Check | Status / note |
|---|---|
| Evidence references resolve and are access-controlled | |
| Unnecessary personal / confidential data removed | |
| Findings and reviewer disagreements preserved | |
| Missing data and protocol deviations recorded | |
| Retention / deletion follows the separately approved policy | |
| Reviewer and review date | |

---

## 10. Three-session synthesis (complete once, after A01–A03)

This section is a cross-session summary, not a fourth session form. Report counts and individual cases; do not imply statistical significance.

| Measure / theme | A01 | A02 | A03 | Cross-session observation / evidence |
|---|---|---|---|---|
| M01 Task outcome | | | | |
| M02 Duration | | | | |
| M03 Traceability (n/N) | | | | |
| M04 Claim quality counts | | | | |
| M05 Completeness (n/N) | | | | |
| M06 Seeded findings surfaced / missed / misleading | | | | |
| M07 Uncertainty comprehension | | | | |
| M08 Approval comprehension | | | | |
| M09 Critical unsafe events | | | | |
| M10 Interaction friction | | | | |
| M11 Usefulness / effort | | | | |
| M12 Accessibility barriers | | | | |

### Recurring patterns

- Observed in all three sessions:
- Observed in two sessions:
- Observed in one session:
- Contradictory observations:
- Important missing / inconclusive evidence:

### Project-owner decision input (not an automatic score)

- [ ] **Go** — consider a separately approved Phase 1 plan.
- [ ] **Iterate** — prioritize changes and determine whether further validation is needed.
- [ ] **Stop** — do not proceed with the current product hypothesis.

**Decision rationale:** 

**Critical findings and accepted limitations:** 

**Required actions, owners and linked Issues / PRs:** 

**Project-owner approver and date:** 

**Reminder:** Three sessions provide formative, directional evidence only. A zero-event observation does not establish safety; a positive satisfaction rating does not compensate for unsupported claims, missing traceability or misunderstood approval boundaries.

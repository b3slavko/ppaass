# Phase 0.5 Plan — Prototype and Analyst Validation

- **Status:** Approved by the project owner on 2026-12-20 for the complete Phase 0.5 scope and exactly-three-session validation protocol. This approval does not approve the proposed 80% traceability threshold, satisfy data/security/provider prerequisites, authorize processing of real/confidential data or external AI dispatch, or constitute a Phase 1 Go decision.
- **Tracking:** [Issue #14 — Phase 0 alignment](https://github.com/b3slavko/ppaass/issues/14); prototype implementation tracking: [Issue #58 — W0.7](https://github.com/b3slavko/ppaass/issues/58). Issue #58 remains the prototype parent; synthetic/mock implementation has progressed through W0.7.6. Participant sessions are on hold pending W0.7.7 and required approvals.
- **Predecessor:** [Phase 0 Plan](phase-0-plan.md)
- **Evaluation specification:** [MVP and Pilot Evaluation Specification](../evaluation/mvp-pilot-evaluation-specification.md)
- **Session record:** [Phase 0.5 Session Assessment Template](../evaluation/phase-0.5-session-assessment-template.md)
- **Plan date:** 2026-12-20

### Objective

Test whether a beginner analyst can create a reviewable, source-grounded first process draft and a useful list of open questions with a thin analyst–agent prototype, while understanding evidence status, uncertainty and approval boundaries.

### Fixed scope

- **Participants:** exactly 3 beginner or early-career process analysts, each in an individual moderated session. Results are formative and directional only.
- **Scenario:** one anonymized customer-service request-handling process.
- **Corpus:** a small, pre-approved corpus with known omissions, outdated content and/or contradictions. The owner approved analyst uploads of PDF, TXT and WebVTT transcripts in [Issue #114](https://github.com/b3slavko/ppaass/issues/114). The session corpus and data handling remain subject to the existing approvals.
- **Task:** produce a first reviewable process draft and a list of open questions.
- **Representation:** ordered activities, roles/responsibilities, source references and explicit unknowns. No BPMN.
- **Interaction probe:** compare the approved conversation-first workspace with a restrained structured-input/editing alternative. Treat the comparison as exploratory usability feedback, not comparative effectiveness.
- **Measures:** M01–M12 from the evaluation specification; retain raw counts, denominators, event evidence and reviewer disagreements.
- **Decision:** project owner chooses Go, Iterate or Stop after reviewing all three session records and specialist input.

### Prototype implementation scope — approved component register

**Project-owner decision (2026-12-20): Approved.** The prototype shall implement the following 56-component scope from the C4 catalogue. The status describes the required depth in this constrained prototype, not production completeness. All components remain modules within the modular-monolith prototype; the register does not require separate deployable services.

- **Core:** a working, minimal implementation of the component's responsibility and relevant contract, exercised by the single validation scenario.
- **Light:** a deliberately limited implementation or test adapter. It must preserve the boundary but is not production-grade.
- **Out:** no implementation in this prototype. Calls that would cross the excluded boundary must be absent, disabled or replaced by an explicitly documented local test fixture.

| C4 container | Component ID | Component | Prototype status |
|---|---|---|---|
| WEB | WEB-01 | Workspace Shell | Core |
| WEB | WEB-02 | Conversation Panel | Core |
| WEB | WEB-03 | Artifact View Host | Core |
| WEB | WEB-04 | Process Model View | Core |
| WEB | WEB-05 | Findings and Quality View | Core |
| WEB | WEB-06 | Evidence Viewer | Core |
| WEB | WEB-07 | API Client | Core |
| API | API-01 | API Router | Core |
| API | API-02 | Authentication Adapter | Light |
| API | API-03 | Request Context Resolver | Core |
| API | API-04 | Application Use-case Facade | Core |
| API | API-05 | Contract and DTO Mapper | Core |
| API | API-06 | Request Integrity Handler | Light |
| AUTH | AUTH-01 | Identity Claims Mapper | Core |
| AUTH | AUTH-02 | Project Membership Resolver | Core |
| AUTH | AUTH-03 | Authorization Policy Evaluator | Core |
| AUTH | AUTH-04 | Resource Scope Guard | Core |
| AUTH | AUTH-05 | Authorization Audit Publisher | Light |
| AGT | AGT-01 | Workflow Orchestrator | Core |
| AGT | AGT-02 | Transition Policy | Core |
| AGT | AGT-03 | Workflow State Repository | Core |
| AGT | AGT-04 | Workflow Recovery Manager | Out |
| AGT | AGT-05 | Next Best Action Selector | Core |
| AGT | AGT-06 | Context Builder | Core |
| AGT | AGT-07 | LLM Task Coordinator | Core |
| AGT | AGT-08 | Tool Registry and Executor | Core |
| AGT | AGT-09 | Tool Policy Guard | Core |
| AGT | AGT-10 | Quality Gate Coordinator | Core |
| AGT | AGT-11 | Human Checkpoint Manager | Core |
| AGT | AGT-12 | Project Memory Access | Out |
| AGT | AGT-13 | Agent Event Publisher | Out |
| QLT | QLT-01 | Quality Analysis Coordinator | Core |
| QLT | QLT-02 | LLM Quality Analyst | Core |
| QLT | QLT-03 | Finding Normalizer | Core |
| QLT | QLT-04 | Evidence Linker | Core |
| QLT | QLT-05 | Deterministic Rule Evaluator | Core |
| QLT | QLT-06 | Rule Set Registry | Core |
| QLT | QLT-07 | Assessment and Gate Resolver | Core |
| AI | AI-01 | Task Model Configuration | Core |
| AI | AI-02 | Provider Capability Registry | Core |
| AI | AI-03 | Request Router | Core |
| AI | AI-04 | OpenAI-compatible Provider Adapter | Core |
| AI | AI-05 | Response Normalizer and Validator | Core |
| AI | AI-06 | AI Observability and Secret Manager | Light |
| DOC | DOC-01 | Document Identity Registry | Core |
| DOC | DOC-02 | Document Version Manager | Core |
| DOC | DOC-03 | Document Storage Port | Core |
| DOC | DOC-04 | Local File Storage Provider | Core |
| DOC | DOC-05 | SharePoint Synchronization Adapter | Out |
| DOC | DOC-06 | S3-compatible Storage Provider | Out |
| DOC | DOC-07 | Document Ingestion and Extraction | Core |
| WRK | WRK-01 | Job Intake | Out |
| WRK | WRK-02 | Job Dispatcher | Out |
| WRK | WRK-03 | Job Executor | Out |
| WRK | WRK-04 | Job Recovery Manager | Out |
| WRK | WRK-05 | Job State Repository | Out |

**Coverage:** 42 Core, 4 Light, 10 Out (56/56 catalogue IDs classified).

#### Required behavior within the component scope

- The WEB workspace provides conversation, process artifact, findings/quality and evidence views, including analyst editing and explicit accept/reject actions.
- The API/AUTH path establishes a local test analyst and project context, checks project/resource scope at the application boundary and emits minimal audit records. It is not production identity federation or enterprise membership management.
- AGT executes one bounded workflow for one analyst and one analysis. State is persisted for that analysis only; there is no cross-session/project knowledge memory. Tool execution is allowlisted and guarded. Analyst checkpoints are mandatory for confirmation of proposed process facts.
- QLT performs both LLM-assisted expert review and a small, versioned deterministic rule set. Findings are normalized, linked to evidence where available, and distinguish supported claims, unsupported claims, unknowns and formal rule failures. This is a narrow working slice of all seven QLT components, not the full product rule catalogue or complete Quality Engine capability.
- AI uses one explicitly configured OpenAI-compatible provider/model for the required task types. Configuration, capability checks, routing, provider adaptation and structural response validation remain separate logical responsibilities. AI-06 is limited to safe secret injection and basic metadata telemetry; no quota or cost enforcement is introduced.
- DOC currently ingests the pre-approved PDF corpus, records immutable document versions, extracts text and preserves page references. The approved follow-up in [Issue #114](https://github.com/b3slavko/ppaass/issues/114) adds analyst uploads for PDF, TXT and WebVTT with versioned source locations. DOC-03 is a provider-neutral port with DOC-04 as its only prototype implementation.
- WRK is not implemented. Required work is synchronous/in-process for the prototype; long-running/background job semantics are not part of this validation.

#### Explicit implementation boundaries

- No production authentication, enterprise identity integration, production authorization administration or production audit infrastructure.
- No AGT-04 recovery subsystem, AGT-12 project memory lifecycle or AGT-13 event/outbox publication.
- No SharePoint synchronization, S3 provider, ingestion beyond the approved upload formats and data boundaries, or cross-source retrieval.
- No background worker, queue, distributed orchestration or independently deployed microservices.
- No production-grade secrets platform, telemetry backend, compliance controls or operational hardening. The Light implementations must not be represented as satisfying those requirements.
- No complete implementation of the 56 contracts, production rule catalogue, full MVP or production security posture. The prototype implements only the scenario-required behavior while preserving the approved module boundaries.

The 42/4/10 classification is a scope baseline. Any proposed change to a component's status, or any dependency that would require implementing an Out component, must be recorded as a scope change and approved before implementation.

### Explicit exclusions

- No production persistence or cross-session/project memory. Minimal persistence for the current test analysis is required through AGT-03.
- No full 56-component architecture implementation.
- No multi-source retrieval or broad orchestration. The Quality Engine components are included as a constrained vertical slice: only the single-scenario findings and small rule set described in the approved component register.
- No autonomous approvals or automatic confirmation of business facts.
- No real/confidential customer or process data unless separately approved.
- No production-readiness, security-certification, legal-compliance or accessibility-conformance claim.

### Preconditions before any participant session

- Project owner approves this plan, protocol, participant profile, scenario, corpus, prototype boundary, measures and decision method.
- Named accountable owners and required specialists approve applicable data, privacy, security, provider and retention arrangements.
- Consent and data-minimization materials are ready.
- Prototype build, corpus, rubric and session template are version-pinned.
- A dry run checks task instructions and rubric usability; dry-run data is excluded from participant results unless explicitly approved in advance.
- If exactly three suitable participants cannot be recruited, pause. A changed sample size or participant profile requires explicit project-owner approval of a revised evidence plan.

### Proposed session sequence

1. **Prepare:** approve scenario/corpus, rubric, prototype, data flow and consent; record versions.
2. **Dry run:** validate task clarity, facilitator neutrality, instrumentation and safety boundaries.
3. **A01–A03:** conduct three individual moderated sessions using the approved interaction-order plan; record task output, open questions, assistance, evidence use, corrections, comprehension and critical events.
4. **Review:** reconcile source-grounded claims and seeded issues; preserve reviewer disagreement and missing evidence.
5. **Synthesize:** complete the three-session assessment template and summarize M01–M12 with numerators/denominators where applicable.
6. **Decide:** project owner records Go / Iterate / Stop, rationale, accepted limitations, follow-up owners and linked Issues.

### Go / Iterate / Stop

**Go** only if the task evidence supports independent completion, material claims are traceable or visibly uncertain, analysts understand status/approval boundaries, no critical unsafe event remains unresolved, and material usability/accessibility issues are fixed or explicitly accepted with owner and mitigation. Go authorizes preparation of a Phase 1 plan, not implementation.

**Iterate** if the task has value but remediable friction, comprehension, traceability, quality or accessibility issues remain. Create prioritized follow-up Issues and define what evidence will demonstrate resolution.

**Stop** if the task lacks meaningful value or the prototype creates unacceptable trust/safety risks that cannot be mitigated within the MVP boundary. Reconsider the scenario, product hypothesis or scope before proceeding.

A zero-event observation across three sessions is not proof of safety. Satisfaction scores cannot compensate for unsupported claims, hidden uncertainty or misunderstood approval boundaries.

## 2. W0.7 implementation work breakdown

The approved prototype implementation is tracked under [parent Issue #58](https://github.com/b3slavko/ppaass/issues/58) and decomposed into focused work packages:

| Sequence | Scope | Issue |
|---|---|---|
| W0.7.1 | Technical baseline, stack decision and application foundation | [#59](https://github.com/b3slavko/ppaass/issues/59) |
| W0.7.2 | Constrained PDF evidence/document pipeline | [#60](https://github.com/b3slavko/ppaass/issues/60) |
| W0.7.3 | Bounded agent workflow and analyst checkpoints | [#61](https://github.com/b3slavko/ppaass/issues/61) |
| W0.7.4 | Constrained quality analysis and AI Gateway boundary | [#62](https://github.com/b3slavko/ppaass/issues/62) |
| W0.7.5 | Analyst workspace | [#63](https://github.com/b3slavko/ppaass/issues/63) |
| W0.7.6 | End-to-end integration, technical verification and dry run | [#64](https://github.com/b3slavko/ppaass/issues/64), [#71](https://github.com/b3slavko/ppaass/issues/71) |
| W0.7.7 | Prototype product alignment and repeat verification | [#82](https://github.com/b3slavko/ppaass/issues/82) |

The work-package dependencies and acceptance criteria are authoritative in their respective Issues. #59 is first and must obtain explicit project-owner approval of the technology stack before technology-specific implementation. #61 and #62 may proceed in parallel after shared foundations are stable. #63 integrates them; #64 is the initial technical gate; W0.7.7 is now required before W0.8. External AI dispatch and real/confidential data remain prohibited until their separate approvals.

### W0.7.7 — Concept approved (2026-12-20)

Owner selected option C (product alignment) after the [manual dry-run report](../testing/w0.7-manual-dry-run.md), merged in PR #81. Baseline results: 9 PASS, 2 FAIL, 1 PENDING; #71.1–71.6 merged, 71.7/71.8 remain open. The original task and protocol above are retained as the historical approved baseline; the revised task and rubric must be approved before participant sessions.

**Revised product objective:** support an analyst in describing AS-IS, identifying business problems, recommending improvements and, where useful, drafting TO-BE. Conversation remains the coaching channel; quality checks are contextual. Source provenance remains mandatory where applicable but is not a primary work stage. Business findings and analysis-quality findings must be distinct.

| Work package | Deliverable / acceptance evidence | Status |
|---|---|---|
| W0.7.7.1 | Diagnose DR-07/08, actionable gate feedback, repeatable VS Code startup and safe synthetic corpus setup; retest failures and disposition DR-12 | PR #83 merged; local retest pending |
| W0.7.7.2 | Reviewed journey, artifact model, UX mockup, contract impact analysis; named source selection, source-to-finding and finding-to-recommendation links; owner approves bounded design | PR #84 merged; concept approved |
| W0.7.7.3 | Implement approved minimal AS-IS/findings/recommendations/optional TO-BE slice, contextual quality and human confirmation; automated risk-based tests and CI | Ready for detailed contracts |
| W0.7.7.4 | Revised scenario, rubric and session template; repeat manual dry-run, integration/browser verification, readiness report and explicit owner decision | Pending implementation |

All work packages tracked in [#82](https://github.com/b3slavko/ppaass/issues/82), with separate focused PRs. #71/#64 evidence and residual risks must be reconciled; do not mark unresolved manual tests passed. No participant sessions until W0.7.7 acceptance and applicable prerequisites. Preserve exactly three participants, existing measures pending explicit revision, 42 Core / 4 Light / 10 Out, modular monolith, no BPMN, no unauthorized external AI or real/confidential data, and no Phase 1 implementation. Detailed design, contract changes and revised evaluation criteria require separate owner approval. Risks: scope creep, unclear distinction between business and quality findings, inadequate source linkage, and misleading gate feedback.

## 3. Approval decisions requested

The project owner is asked to explicitly decide:

1. Accept Phase 0 as complete **for design-baseline scope**, with the limitations and residual gates in this review.
2. Approve the Phase 0.5 scope and exactly-three-session protocol described here and in the evaluation specification.
3. Approve, revise or remove the proposed 80% material-decision traceability criterion before sessions. **Recommendation:** retain it only as a provisional candidate threshold for explicit review after baseline feasibility is checked; do not treat it as approved until the owner records a decision.
4. Confirm that no Phase 1 implementation begins before Phase 0.5 Go and separate Phase 1 plan approval.
5. Confirm that recruitment, prototype implementation and any data/provider processing remain blocked until their listed prerequisites are approved.

**Approval record (to be completed after the owner decision):**

| Decision | Status | Approver / date | Notes |
|---|---|---|---|
| Phase 0 design-baseline exit | Pending | | |
| Phase 0.5 plan and protocol | Approved | Project owner / 2026-12-20 | Complete scope and exactly-three-session protocol approved. |
| 80% traceability proposal | Pending | | Separate decision required; not included in this approval. |
| Data/security/provider prerequisites | Pending | | Must be approved before applicable real/confidential data handling or external AI processing and before participant sessions. |
| Phase 1 implementation hold | Approved | Project owner / 2026-12-20 | No Phase 1 implementation before Phase 0.5 Go and separate Phase 1 plan approval. |

## 4. Follow-up work after approval

Only after this plan is approved:

1. Execute W0.7 through parent Issue #58 and child Issues #59–#64; keep the local/synthetic-data and mock-provider boundary until required approvals exist.
2. Obtain applicable named-owner and specialist approvals; prepare the approved corpus, consent and session materials.
3. After the prototype technical gate, W0.7.7 readiness approval and revised protocol approval, execute exactly three sessions, publish the evidence report and obtain the explicit Go / Iterate / Stop decision.
4. If Go, prepare a separate Phase 1 plan and obtain approval before opening implementation work on Issues #5–#10.

## 5. Evidence references

- [Issue #15 — Product and UX baseline](https://github.com/b3slavko/ppaass/issues/15)
- [Issue #16 — ADR dispositions](https://github.com/b3slavko/ppaass/issues/16)
- [Issue #17 — Data/evidence/security design baseline](https://github.com/b3slavko/ppaass/issues/17)
- [Issue #18 — MVP and pilot evaluation measures](https://github.com/b3slavko/ppaass/issues/18)
- [Issue #26 — C4 Level 4 and traceability](https://github.com/b3slavko/ppaass/issues/26)
- [Issue #29 — Component contract programme](https://github.com/b3slavko/ppaass/issues/29)
- [PR #51–#54 — W0.3 security/evidence baselines](https://github.com/b3slavko/ppaass)
- [PR #56 — Evaluation specification and session template](https://github.com/b3slavko/ppaass/pull/56)

### Mandatory live LLM readiness for W0.7.7 (owner clarification)

W0.7.7.3 must integrate the real OpenAI API into the actual coaching and quality workflow, with explicit MOCK/LIVE configuration, configurable task models, secure environment-based credentials, and no silent fallback to mock. Automated tests and CI remain mock-only. W0.7.7.4 must include an explicitly authorized live synthetic functional dry-run, verifying provider/model provenance and actionable provider failure handling. All three W0.8 analyst sessions must use LIVE mode; no session may start until live integration and data/provider authorization are verified. No external dispatch is authorized by this planning change alone.

### 82.3 implementation sequence

- 82.3.1: artifact/API/live AI contract refinement — PR #85 owner accepted and merged (2d13a23e); CI 50684726931 passed.
- 82.3.2: live AI composition and mock-only automated verification — PR #86 owner accepted and merged (e0a8bf8c); CI 50689398480 passed. A05 structured proposals explicitly deferred to 82.3.5; authorized live run remains 82.4.
- 82.3.3: versioned artifact domain and migration — PR #87 accepted and merged (ba261cbe); CI 50803905536 passed.
- 82.3.4: scoped source catalogue and links — [PR #88](https://github.com/b3slavko/ppaass/pull/88) accepted by the owner and squash merged on 2026-12-21 (30e8f682). All four [CI jobs](https://github.com/b3slavko/ppaass/actions/runs/50873887535) passed at 1f57859. Owner selected [D01 B and D02 B](../development/pdf-document-pipeline.md). 82.3.4 complete. Prototype acceptance pending.
- 82.3.5: workspace, coaching and contextual quality integration. [Conversation trial and JSON export](../development/analyst-workspace.md) completed under #82; PRs #89–#92 merged. Synthetic data only. Owner selected project persistence and manual export of turns, context, prompt versions and decisions. No participant readiness decision yet.
  - DR-LIVE-01 completed by owner. Seven successful calls produced two distinct questions. Owner approved a separate Markdown conversation contract, PAC 2.0, feedback-aware context and local readiness checks for DR-LIVE-02 in PR #89. Retain the existing model, trust boundary, context budget and manual decisions. No participant readiness or automatic live dispatch.
  - DR-LIVE-02 owner reported no conversation concerns. The next request exceeded the context limit. Owner selected variant B for DR-LIVE-03 under #82 / PR #89. Keep full project history and export, summarize older exchanges locally and retain recent turns within the existing budget. Verify continuity before participant testing.
  - DR-LIVE-03 continued for 21 turns. Owner chose variant B for DR-LIVE-04 under #82 / PR #89. Prioritize a draft before refinement and add analyst-controlled trial memory with traceable revisions, conflict handling and no automatic approval of model output. Product versioning remains deferred.
  - DR-LIVE-04 found divergence between chat and registered decisions. Owner selected variant B for DR-LIVE-05 (#82 / PR #89). Propose new or revised entries for arbitrary topics in the same response, flag conflicts and describe impact. Only an explicit analyst action can apply a proposal. No automatic artifact modifications.
  - DR-LIVE-05 failed twice on a deadline change. Owner chose variant C (#82 / PR #89). Require strict Structured Outputs on PAC trial requests, validate cards independently, maintain safe failure diagnostics and known usage, and allow explicit manual retry only. Retest returned five replies. Seven invalid quotes and one generic topic exposed memory gaps.
  - DR-LIVE-06 (#82, PR #89). Owner selected B with separate analysis and process registers, source validation, conflict checks and independent business status. LIVE exposed two names for one complaint rule and wrong classification.
  - DR-LIVE-07 (#82, PR #89). Owner selected B. Stable entry IDs, editable destination, source from the analyst turn and separate recommendations. LIVE exposed accidental replacement of the business context by a response rule.
  - DR-LIVE-08 (#82, PR #89). Owner selected C, separate extraction and deliberate replacement with history restoration. Windows launch uses root .env and Uvicorn reload. Live verified extraction and stored rejection. Coach misreported the current rule.
  - DR-LIVE-09 (#82, PR #89). Owner selected B. Direct register summaries, reference validation and a bounded synthetic LIVE runner. LIVE passed the register summary. Follow-up found extra cards and ambiguous rejection wording.
  - DR-LIVE-10 (#82, PR #89). Synthetic LIVE rejection regression passed in five calls in one workflow. No cards for KPI advice or email drafts. The active two-day rule survived and the final reply explained the five-day rejection. Ready for PR review.
  - DR-LIVE-11 (#82, PR #89). Owner trial exposed partial extraction and an unknown provider outcome. Added diagnostics and guidance for unavailable stakeholder meetings. Synthetic replay used three calls and confirmed an alternative based on correspondence. Dense notes still require a coverage check.
  - A05 follow-up. Integrate a PAC process problem with a versioned AS-IS step, a PDF page and a business finding draft. Review and confirmation remain analyst actions.
  - Recommendation follow-up. Link one confirmed finding to a recommendation draft, reopen it after a change to the finding, and navigate back to the exact source page. A06 remains separate.
  - A06 follow-up. Contextual review and completion of versioned analyses with explicit blocker decisions. Synthetic MOCK acceptance covers stale assessments, carry-forward and read-only state. The end-to-end LIVE readiness run remains 82.4.

Contract review completed; 82.4 retains authorized live dry-run and local retests.

### PR #87 audit follow-up

Owner accepted variant A: A01–A05 in 82.3.3; A06 (v2 completion and current quality gate) explicitly deferred to 82.3.5. PR #87 accepted and merged; CI 50803905536 passed.

### PR #92 review follow-up

R01: persist contextual AI coverage counts, expose partial coverage in the workspace and retain it in assessment history/export. Formal mandatory rule policy is unchanged. Regression verification passed all four CI jobs ([run 51434815730](https://github.com/b3slavko/ppaass/actions/runs/51434815730)). Owner accepted PR #92 and squash merged it on 2026-12-23 (efb52b7). 82.3.5 complete. Next active step: 82.3.6 — workspace UX consolidation (#93), before 82.4 authorized synthetic LIVE functional dry-run, local regression retests and readiness evidence. Participant sessions remain blocked pending readiness decision.


### 82.3.6 — Workspace UX consolidation (owner-approved variant B)

Owner approved variant B on 2026-12-23. Track execution in [Issue #93](https://github.com/b3slavko/ppaass/issues/93), under #82. 82.3.5 remains complete. 82.3.6 is a prerequisite for 82.4 and participant readiness.

| Package | Scope | Status |
|---|---|---|
| UX-A | Shared shell, primary entry and navigation | Complete — PR #94 merged; CI 51440471334 passed |
| UX-B | Artifact host and four dedicated views | Complete — PR #95 merged; CI 51455189728 passed |
| UX-C | Authoritative next action and status | Complete — PR #96 merged; CI 51459265801 passed |
| UX-D | Contextual version-pinned evidence inspector | Complete — PR #97 merged; CI 51464478271 passed |
| UX-E.1 | Bootstrap foundation, responsive shell and keyboard access | Complete — PR #98 merged; CI 51471036577 passed |
| UX-E.2 | Migrate active workspace components and consolidate custom CSS | Complete — PR #99 merged; CI 51472629737 passed |
| UX-F | Regression E2E and documentation | Complete — PR #100 merged; CI 51543303992 passed |

Acceptance criteria and focused PR boundaries are recorded in #93. Estimated 34–56 engineering hours. Preserve current v2 workflow, explicit analyst decisions, drafts, history, source provenance, completion lock, export, formal quality policy and mock-only CI. No new business capabilities or paid calls. Separate approval required for domain/API changes if authoritative next-action data is insufficient. Exactly three participant sessions remain blocked until 82.4 readiness and applicable approvals. Empirical UX validation remains pending.

Owner approved Bootstrap variant B on 2026-12-24. UX-E is split into UX-E.1 (PR #98) and UX-E.2 (separate PR). Additional preliminary migration effort 12–20 engineering hours; revised overall estimate 46–76 hours, subject to overlap. UX-F remains the final regression and documentation gate. No backend changes or LIVE calls.

### 82.4 — Authorized synthetic LIVE functional dry-run (active)

82.3.6 completed by owner acceptance of PR #100 (111ed805); CI 51543303992 passed all four jobs, including 17 browser tests. Functional scope accepted; independent visual and empirical usability validation remain pending. LIVE dispatch conditionally authorized by owner; see 82.4.1.

Authorized DR-LIVE-12: one synthetic analysis, local environment, configured OpenAI-compatible provider and approved task models, no real or confidential data. Preflight configuration and record model identifiers without secrets. Exercise coaching, dense-note extraction coverage, analyst decisions, AS-IS and exact PDF evidence, finding and recommendation revisions, contextual quality and explicit blocker resolution, completion and JSON trace. Verify provider provenance, no silent fallback, actionable errors and unknown-outcome reconciliation. Stop on unknown outcome, unexpected disclosure, authorization mismatch or exhausted approved call budget; no automatic retry. Authorized maximum 30 external requests including extraction and quality (owner revision on 2026-12-26); owner approved provider, locally configured models and budget; successful preflight remains mandatory before dispatch. Record observed coverage, usage where available, deviations and readiness recommendation. Participant sessions remain blocked pending explicit readiness decision.

### 82.4.1 — Authorization and preflight (2026-12-26)

Owner authorized DR-LIVE-12 variant B, OpenAI API, locally configured models, synthetic data only, maximum 12 external requests. Dispatch is conditional on successful preflight. Repository inspection found that `scripts/run_live_trial.py` covers the earlier six-request conversation regression only, not the full DR-LIVE-12 artifact/quality/completion journey. `.env.example` documents LIVE configuration; actual local configuration, model identifiers and runtime readiness are not verified. No external requests made. Preflight remains BLOCKED until full scenario coverage, enforced request budget and local runtime readiness are verified. Next: focused runner/preflight PR under #82, mock-only CI; then authorized local execution and readiness report. No participant or Phase 1 authorization.

### 82.4.1b — Automated LIVE runner and budget (complete)

Owner clarified that manual LIVE dry-runs have no numeric request limit; automated LIVE tests require an explicit per-run limit. DR-LIVE-12 was initially approved with a maximum of 12 (superseded by the 82.4.2 authorization below). [PR #101](https://github.com/b3slavko/ppaass/pull/101) accepted under owner-authorized autonomous closure and squash merged at `26752f3f` on 2026-12-26. [Final PR CI](https://github.com/b3slavko/ppaass/actions/runs/51987172437) passed all four jobs (151 backend tests, 49 PostgreSQL tests, 17 browser tests, frontend checks). Isolated runner, hard adapter budget, bounded synthetic corpus, dense-note coverage and provenance checks, formal gate and controlled explicit blocker resolution are implemented and mock-transport validated. See [operator guide](../testing/dr-live-12.md). Actual local runtime preflight and LIVE results remain unverified; zero paid requests during PR development.

**Next active step: 82.4.3.** DR-LIVE-16 completed the authorized synthetic LIVE verification for 82.4.2 with PASS and no deviations. The project owner must review the evidence and explicitly decide readiness before the three analyst sessions.

### 82.4.2 — Revised LIVE authorization (2026-12-26)

Owner increased the maximum for the authorized synthetic DR-LIVE-12 run from 12 to 30 provider request attempts. Existing constraints remain: local environment, configured OpenAI models, synthetic data only, positive preflight, no automatic retry or restart to evade the budget. The expected functional path is unchanged (10 requests). Execution is BLOCKED in the current agent runtime: no local checkout or configured API credential available, and localhost PostgreSQL is unreachable. The user's local runtime has not been verified. Zero provider calls made. Run from the prepared local repository with `uv run --locked python scripts/run_automated_live.py --live --max-calls 30 --output dr-live-12-trace.json`; collect the JSON trace and stdout/stderr (no secrets) for 82.4.3. No participant readiness authorization.

#### 82.4.2 — Windows/WSL launcher remediation

Owner accepted [PR #102](https://github.com/b3slavko/ppaass/pull/102), squash merged at `f276c2f` on 2026-12-26. The fix removes shell-mediated `wslpath` conversion, passes the absolute Windows path to WSL `--cd`, and uses `--exec`; Windows Docker preference and distro selection are preserved. [Final PR CI](https://github.com/b3slavko/ppaass/actions/runs/51992843824) passed all five jobs, including five native-stub regression cases on Windows PowerShell 5.1. Launcher code remediation is complete; actual WSL/Docker and Windows localhost PostgreSQL connectivity still require the owner's local retest. 82.4.2 remains active: retest the launcher, then run DR-LIVE-12 following positive local preflight with the approved 30-attempt ceiling. No paid calls made; #82 and participant readiness remain open.

#### 82.4.2 — DR-LIVE-12 execution 1 (2026-12-26): FAIL / ITERATE

Owner confirmed successful Windows/WSL launcher retest after PR #102. Synthetic LIVE run `1afda06b-91e6-4a3b-be2e-68ce4eae4181` passed configuration, isolated backend, workflow creation and PDF preflight. All three configured tasks use gpt-4.1-mini; observed COACH/EXTRACTOR snapshot gpt-4.1-mini-2025-04-14. Trace reconciled with 5/30 provider attempts (3 COACH, 2 EXTRACTOR), 41,014 total reported tokens, no unknown outcome; 25 attempts remain arithmetically within the original ceiling, but another run requires explicit authorization and must not silently reset the aggregate budget.

Four opening cards and two-day rule were recorded; on the contradictory five-day rule the coach correctly described the conflict and cited entry 8, but no extraction was dispatched (`extraction: null`, zero proposals, successful coach invocation and valid references). Code inspection of `LiveAgentTaskAdapter.suggest_next_questions` confirms that normal TRIAL extraction depends on the coach's `extract_knowledge` boolean; this false-negative is inferred from the valid reply and missing extraction, not captured directly as a raw flag. The runner correctly failed closed. Existing two-day entry preserved; no artifact/quality/completion stage reached.

Proposed remediation: separate extraction routing from the coach's optional flag for knowledge-bearing normal messages, retain deterministic local summary and explicit analyst decisions; assess trade-off with existing coach-only request behavior before approving the implementation. Add mock regression reproducing successful coach response with false extraction intent on a contradictory rule, verify candidate and preserved prior state, no invented cards for advice-only messages, distinguish skipped/failed/partial extraction in diagnostic trace. No paid calls during remediation. Next focused PR under #82 after owner routing decision; readiness remains ITERATE, participant sessions blocked.

#### 82.4.2 — Independent extraction routing remediation (owner-approved B)

Owner approved variant B after DR-LIVE-12. Focused PR under #82: independent extraction for all ordinary validated LIVE coach replies, empty successful extraction for advice-only messages, existing zero-call register summaries, preserved human approval and fail-closed budget/unknown outcomes. Keep coach flag as advisory trace only and record actual routing, distinguish not-run/failed/partial/success, strengthen extractor instructions and reproduce the observed conflict with a false coach flag in mock-transport end-to-end CI. Update ADR-0006 and operator guide. No paid calls during development; 5/30 consumed in DR-LIVE-12, a separately authorized retest must stay within the remaining 25 aggregate attempts. Readiness remains ITERATE.

#### 82.4.2 — Independent extraction remediation complete; DR-LIVE-13 authorized

Owner accepted [PR #103](https://github.com/b3slavko/ppaass/pull/103); squash merged at `8f64403`. [Final PR CI](https://github.com/b3slavko/ppaass/actions/runs/52011839823) passed all five jobs. Independent extraction after validated ordinary LIVE coach replies, advisory flag and routing diagnostics, empty successful extraction and local zero-call summaries are implemented. The original conflict regression passed with mock transport; real semantic performance remains unverified. No paid calls during remediation.

Owner explicitly authorized one DR-LIVE-13 retest, same synthetic scenario and locally configured OpenAI models, conditional on positive local preflight. DR-LIVE-12 used 5 attempts; DR-LIVE-13 is limited to 25 additional attempts (aggregate maximum 30). Expected retest path: ten requests. No automatic retry or restart; preserve prior trace. Use a separate output file: `uv run --locked python scripts/run_automated_live.py --live --max-calls 25 --output dr-live-13-trace.json`. The runner's hard ceiling applies to this isolated process; reconcile actual usage against the aggregate allowance before any future authorization. Local operator execution pending; 82.4.2 stays active, readiness ITERATE, #82 open. 82.4.3 follows trace analysis; no participant or Phase 1 authorization.

#### 82.4.2 — DR-LIVE-13 (2026-12-26): FAIL / ITERATE, opening classification mismatch

Run `dfba723c-e9a9-4601-be89-05e49e96988a`, after merged PR #103, passed preflight, synthetic PDF check, real COACH/EXTRACTOR invocation provenance and independent routing on its first turn. Both tasks succeeded with no warnings; the advisory coach flag was true. All four opening statements were represented in separate cards, but the business need was classified PROCESS/NEED instead of the expected ANALYSIS/NEED. The other three area/category pairs matched. The runner's exact set assertion stopped before any card approval; register remains empty. The false-flag contradictory-rule case from DR-LIVE-12 and subsequent stages were not reached in LIVE. No unknown outcome. Reported usage: 2/25 attempts, 13,598 tokens (11,680 coach; 1,918 extractor), 12,094 ms first turn. Aggregate reconciled use: 7/30; 23 attempts arithmetically remain, no further run authorized yet.

Code review: `extractor.md` explicitly illustrates the expected ANALYSIS/NEED but also defines ANALYSIS as how the analysis is conducted; a business change need can be interpreted as process-related. `Proposal` accepts either area with NEED and the existing explicit destination selection permits analyst correction; no universal hard invariant was established. Strict runner assertion conflates semantic coverage, classification accuracy and technical execution. Proposed remediation for owner decision: retain explicit expected taxonomy, clarify its boundary, assess opening semantic coverage independently from area/category accuracy, record the observed mismatch and allow only narrowly pre-approved synthetic analyst correction via existing explicit destination selection, without silently accepting an incorrect classification. Report deviations and do not award an unconditional PASS for a corrected classification; stop for missing/duplicate/unsupported or unsafe content and unexpected errors. Add offline replay of this observed response and of the previous false-flag conflict, negative fixtures, and preserve strict technical/budget/evidence gates. Do not hard-code the production extractor to this specific complaint scenario. No paid calls during development. A focused follow-up PR and one separately approved bounded retest (DR-LIVE-14) are proposed; readiness remains ITERATE and participant sessions blocked.

#### 82.4.2 — Owner-approved variant C: taxonomy and test acceptance policy

Implement focused PR #104: clarify ANALYSIS business need versus PROCESS operating knowledge; independent conservative opening content and taxonomy checks; only known synthetic PROCESS/NEED area correction via explicit destination approval with full audit; record deviations and keep readiness ITERATE. Regression replay of DR-LIVE-13 classification mismatch and DR-LIVE-12 false coach flag, plus negative cases for missing/duplicate/unsupported/unsafe content and unexpected classification. Preserve technical/evidence/budget and quality gates. No paid calls; 7/30 aggregate used, 23 remaining for a separately authorized retest. Await owner merge approval and LIVE authorization.

#### 82.4.2 — Variant C remediation complete; DR-LIVE-14 authorized

Owner accepted [PR #104](https://github.com/b3slavko/ppaass/pull/104); squash merged at `8be7908`. [Final PR CI](https://github.com/b3slavko/ppaass/actions/runs/52014456833) passed all five jobs (166 backend, 64 PostgreSQL tests, 14/14 runner regression cases). Taxonomy clarified, opening content and classification evaluated separately; the single known synthetic PROCESS/NEED area correction preserves audit and is reported as a deviation. Conservative fixture-specific recognition may stop on unrecognized paraphrases. Real LIVE conflict handling and later stages remain unverified. No paid calls during remediation.

Owner explicitly authorized one DR-LIVE-14 retest of the same synthetic scenario using locally configured OpenAI models, following positive local preflight. DR-LIVE-12 used 5 attempts and DR-LIVE-13 used 2, leaving 23 additional attempts within the aggregate maximum of 30. Expected path remains ten requests. Use a distinct output file: `uv run --locked python scripts/run_automated_live.py --live --max-calls 23 --output dr-live-14-trace.json`. Preserve prior traces, no automatic retry or restart; reconcile the hard process-local limit with aggregate usage. No real/confidential data. Operator execution pending; 82.4.2 active, readiness ITERATE, #82 open. 82.4.3 follows trace review; no participant or Phase 1 authorization.

#### 82.4.2 — DR-LIVE-14: FAIL / ITERATE, Quality Review validation

Run `4f48f0b5-5065-4132-bd12-749111718c2d` after PR #104. Trace confirms positive preflight and reconciliation, opening content/classification 4/4 with no correction, independent extraction on four ordinary turns, correct two-day/five-day conflict targeting entry 8 and rejection preserving original rule, two local zero-request summaries, dense coverage 4/4, nine memory entries, exact PDF and artifact revision checks. No warnings in conversation. Coach advisory flag true on all four turns; the false-flag case is still covered offline, not reproduced in this LIVE run. First quality review failed; workflow state version 37, status AWAITING_ANALYST_INPUT. No assessment or gate/completion test reached. `quality_error.code=AI_INVALID_PROVIDER_OUTPUT`, `diagnostic=null`, `invocation=null`. Budget reconciled at 9/23 (eight successful conversation attempts plus one quality attempt), not stopped; aggregate DR-LIVE-12/13/14 usage 16/30, 14 remain arithmetically; no further LIVE run authorized.

Code review: `QualityAnalysisService.assess` dispatches plain JSON-object output, then parses and normalizes it; its ValueError/TypeError handler raises AI_INVALID_PROVIDER_OUTPUT without result metadata or a diagnostic. The observed null fields are consistent with this path. Prompt does not fully enumerate valid category/severity values; exact field or reference rejected cannot be recovered from this trace. Do not assume a specific invalid enum or evidence reference. Proposed PR #105 (owner decision pending): strict versioned quality response schema for supported configured models, explicit enum and reference instructions, fail-closed semantic evidence validation, safe typed failure diagnostics and preserved invocation metadata, capability preflight and mock transport regressions (including invalid JSON, enums, reference versions, malformed types, missing evidence and completion safety). Do not weaken mandatory rules or analyst approval. Consider a separate explicitly authorized quality-only retest using verified synthetic checkpoint/fixture and independent budget, preserving DR-LIVE-14 as FAIL; do not silently resume/retry or claim full end-to-end PASS from combined runs. Alternative full new run expects ten attempts. No paid calls made during diagnosis. Participant sessions remain blocked pending readiness decision.

#### 82.4.2 — Owner selected A: full end-to-end retest after Quality Review remediation

PR #105 scope: strict versioned quality response schema for supported configured models, safe typed diagnostics and invocation metadata on invalid output, exact evidence validation and capability preflight, failure-safe gate and offline regression of DR-LIVE-14 at the ninth attempt. No checkpoint/resume or quality-only runner. Full DR-LIVE-15 after acceptance and explicit authorization, expected 10 calls, aggregate 16/30 used and 14 remain. Preserve formal rule and analyst decision semantics, original traces, no automatic retry. Readiness ITERATE.

#### 82.4.2 — Quality Review remediation complete; full DR-LIVE-15 authorized (A)

Owner accepted [PR #105](https://github.com/b3slavko/ppaass/pull/105), squash merged at `90e6e2b`. [Final PR CI](https://github.com/b3slavko/ppaass/actions/runs/52018263105) passed all five jobs (187 backend, 66 PostgreSQL tests). LIVE Quality Review now uses strict versioned Structured Outputs, capability preflight, exact pinned-reference validation and safe diagnostic/usage metadata. Failed reviews preserve history and prevent completion until fresh valid assessment. Exact invalid field from DR-LIVE-14 remains unknown; real provider compliance and final LIVE quality/completion remain unverified. No paid calls during remediation.

Owner explicitly authorized one new full synthetic end-to-end DR-LIVE-15, not an isolated review or resume, using locally configured OpenAI models following positive local preflight. DR-LIVE-12/13/14 consumed 5+2+9=16 attempts; DR-LIVE-15 ceiling 14 additional attempts, expected path ten, aggregate maximum thirty. Run from repository root: `uv run --locked python scripts/run_automated_live.py --live --max-calls 14 --output dr-live-15-trace.json`. Preserve earlier traces, no automatic retry/restart or budget reset; no real/confidential data. Reconcile process-local limit with aggregate allowance before any future authorization. Local operator execution pending; 82.4.2 remains active and #82 open. Readiness ITERATE until trace analysis and explicit 82.4.3 decision; no participant or Phase 1 authorization.

#### 82.4.2 — DR-LIVE-15: FAIL / ITERATE, partial opening extraction

Run `44156f3a-0478-4a2b-ba83-8c887f40a90a` after PR #105. Preflight, PDF and reconciliation passed. First COACH succeeded; independent EXTRACTOR returned partial, three accepted candidate cards (ANALYSIS/NEED, PROCESS/PROBLEM, ANALYSIS/CONSTRAINT), `INVALID_PROPOSAL_SCHEMA`; PROCESS/FACT e-mail channel missing. All three statuses DECLARED; no register approvals, no further turns, no Quality Review dispatch. State version 2, AWAITING_ANALYST_INPUT. Runner stopped correctly; no assessment or completion. Reported 13,921 tokens (11,754 coach + 2,167 extractor), 12,047 ms first turn. Reconciled 2/14 attempts, not stopped; aggregate DR-LIVE-12/13/14/15 = 18/30, 12 remain; no further LIVE run authorized.

Code review: provider wire schema enforces primitive types/enums/closed keys but local Proposal applies additional length, whitespace, pattern and numeric constraints plus reserved-topic/NUL checks. `validate_cards` collapses several rejection paths into INVALID_PROPOSAL_SCHEMA and discards the rejected payload; exact rejected field/card and number of raw cards are not recoverable. Do not assert the missing channel was necessarily the rejected card. Two accepted text variants in DR-LIVE-15 (KPI wording with 'ewidencji sieci', deadline wording with 'dotyczącej obsługi reklamacji') would also fail the current conservative exact-statement oracle if all four cards were available; opening semantic evaluation was never reached. Proposed focused PR #106, pending owner acceptance: align provider and local schema for supported capabilities (bounded strings/numeric values where supported; keep independent local validation), safe fixed field-level error codes and counts with no raw rejected text, explicit prompt/example consistency, add reviewed observed equivalent statements and negative regression cases, retain all mandatory evidence, state and completion gates. Consider approved bounded repair only for deterministic harmless representation differences, never silently fabricate missing facts or skip invalid cards. Improve offline generative/boundary tests and assess retest strategy before spending the last 12 requests. One complete new run expects 10; isolated synthetic quality test remains an alternative if explicitly selected. No automatic retry or authorization reset. No paid calls during diagnosis. Readiness remains ITERATE; participant sessions blocked.

#### 82.4.2 — Owner-approved AI contract audit (PR #107; planned #106 allocated to UI issue)

Audit Coach, Extractor and Quality Review wire/local boundaries; add base-model supported scalar/array constraints, preserve independent business/evidence validation and safe rejection diagnostics. No silent semantic repair or retries. Add offline generated boundary/invalid variants and DR-LIVE-15-like partial extraction plus observed paraphrase replay. Preserve earlier regressions. Legacy scope coach remains JSON-object mode with independent validation; not part of the TRIAL route. Remaining LIVE budget 12/30, separate authorization required; expected full retest ten. Readiness ITERATE.

#### 82.4.2 — AI contract audit merged; owner-authorized Codex dry-run campaign

Owner accepted [PR #107](https://github.com/b3slavko/ppaass/pull/107); squash merged at `9e5bb3b`. [Final PR CI](https://github.com/b3slavko/ppaass/actions/runs/52020558943) passed all five jobs (231 backend, 68 PostgreSQL tests, 275 generated valid combinations). Actual provider acceptance of new schema bounds and LIVE Quality Review remain unverified. No paid calls during remediation.

Owner authorized autonomous iterative dry-runs in Codex: at most 10 new runs, each at most 20 attempted external API requests (new campaign maximum 200 attempts). Interpret this as a replacement for the old remaining single-run allowance of 12, not an additional simultaneous allowance; previous DR-LIVE-12 through DR-LIVE-15 consumed 18 attempts and remain historical. Use only synthetic data and configured OpenAI models, inherited API key mapped to PPAASS_OPENAI_API_KEY without printing/storing it, positive local preflight, dedicated PostgreSQL and single-worker backend, unique run ID and output file DR-LIVE-16 onward, hard per-process limit 20. Maintain a campaign ledger of run number, commit, authorization, attempted requests including failures, cumulative total, trace path, checks, result, findings and remediation. No hidden retries, duplicate launches or reset of an individual run's budget. A failed launch/unknown outcome must be reconciled before further dispatch; conservatively count any started run against the ten-run limit. Analyze every result, run mock regressions and CI before retesting a fix; preserve original failures and do not weaken gates to obtain PASS. Stop on sufficient evidence for readiness review, allowance exhaustion, unreconciled usage, material decision or PR ready for acceptance. This authorization permits testing and remediation, not automatic merge of subsequent PRs or participant sessions. Readiness remains ITERATE until explicit 82.4.3 decision.

Execution blocker at handoff: current ChatGPT tool environment has neither PPAASS_OPENAI_API_KEY nor OPENAI_API_KEY, no Codex CLI/session control, repository checkout or local PostgreSQL service. GitHub connector can manage the repository but cannot execute a Codex session. No new LIVE run launched; campaign usage 0/10 runs and 0/200 attempts. Continue in the actual Codex workspace containing the secret and provisioned local runtime. First command after preflight: `uv run --locked python scripts/run_automated_live.py --live --max-calls 20 --output dr-live-16-trace.json`. Do not send the key in chat or commit it. #82 remains open.

#### 82.4.2 — DR-LIVE-16: PASS / REVIEW

DR-LIVE-16 completed the full synthetic scenario on `42a0783` after PR #107. Codex preflight, execution and read-only reconciliation all passed with dedicated PostgreSQL and a single backend worker. OpenAI accepted the configured `gpt-4.1-mini` response contracts for coach, extractor and both Quality Reviews.

| Run | Run ID | Checkout | Authorization | Attempts / run cap | Campaign usage | Trace | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DR-LIVE-16 | `716a6a9b-87f4-4d02-ba2a-b1cfe3cec4e8` | `42a0783` | [#82](https://github.com/b3slavko/ppaass/issues/82), owner-approved Codex campaign | 10/20 | 1/10 runs, 10/200 attempts | `/workspace/scratch/82.4.2/dr-live-16-trace.json` | PASS / REVIEW |

- Opening coverage and classification 4/4 with no correction, independent extraction on four ordinary turns, rejected five-day replacement with the two-day rule preserved, and two local summaries with zero provider requests. Dense-note coverage 4/4.
- Exact PDF page and checksum verified. Finding and recommendation revisions passed, with source review and explicit TO-BE deferral.
- The missing outcome blocked completion. The analyst confirmed the expected AI blocker, corrected and confirmed the outcome, obtained a fresh Quality Review, and explicitly resolved the carried-forward blocker. The workflow reached COMPLETED at version 43.
- Four coach, four extractor and two Quality Review requests succeeded. No deviations, failed requests, retries or unresolved usage. Trace SHA-256 `3ed066e0c8da386cb36987c59d9d2e8164a5b0fbac3531a320b04e8ad482395f`. Full synthetic trace retained in the Codex workspace outside version control.
- Campaign stopped at the first full PASS under the authorized stop rule. Historical DR-LIVE-12 through DR-LIVE-15 usage remains separate at 18 attempts. No remediation required for this run.

82.4.2 execution is complete. Recommend advancing to the owner readiness review under 82.4.3. The run is functional evidence for one synthetic scenario. Participant sessions and Phase 1 still require their respective approvals; Issue #82 remains open.

#### Pre-session UI polish — Agile Growth (Issue #106)

The project owner requested the approved [Agile Growth design system](https://github.com/b3slavko/ppaass/issues/106) before the analyst sessions. Apply the shared palette to the conversation-first workspace and the legacy view, including primary and secondary actions, navigation, cards, inputs and status feedback. Verify the synthetic analyst journey, mobile layout and keyboard focus with the existing mock browser suite. The workflow, API and readiness gate retain their approved scope. The owner accepted [PR #108](https://github.com/b3slavko/ppaass/pull/108), squash merged at `2fabbc6` after all five CI jobs passed, including 18 browser tests. Issue #106 is closed. [Issue #109](https://github.com/b3slavko/ppaass/issues/109) tracks the follow-up to remove Bootstrap Sass deprecation warnings using the packaged CSS with the existing Agile Growth theme.

#### Pre-session scope consolidation — Issue #111

The owner approved an explicit scope destination on proposal cards. The editor starts with the full current scope value plus the new contribution. The analyst reviews the combined text, resolves flagged contradictions and saves a new draft revision. A separate confirmation preserves formal quality eligibility. Keep original message and proposal provenance, preserve earlier revisions and expose scope once in the knowledge summary and coaching context. Existing register entries remain available for analyst review.

Validate with a synthetic mock dry-run before 82.4.3. Add two source contributions to one scope field, verify that the second proposal retains the first value, and check conflict handling, stale revisions, export, and the formal gate. External dispatch is outside this dry-run.

Local mock browser dry-run passed on PostgreSQL. Two conversations citing different synthetic sources produced two linked revisions of the same role field, with no register entries. The formal role rule required explicit confirmation of the new revision. Contradiction rejection, stale-draft recalculation, reload, local summary and JSON export passed. See the [browser scenario](../../frontend/e2e/workspace.spec.mjs). No external provider requests were made. Readiness remains subject to 82.4.3.

#### Approved Phase 0.5 scope amendment — analyst source uploads (Issue #114)

The project owner approved analyst uploads of PDF, TXT and WebVTT (.vtt) transcript files during Phase 0.5. This supersedes the original PDF-only, no-upload baseline for this feature. Implementation remains tracked by [Issue #114](https://github.com/b3slavko/ppaass/issues/114).

The approved format list does not change the pre-approved session corpus requirement, data handling or retention rules, provider authorization, or the owner readiness decision under 82.4.3. Sending uploaded content to an external model requires the applicable approval. Any use of the upload workflow in participant sessions must be reflected in the version-pinned scenario and protocol for the readiness review. Source analysis and analyst review are implementation requirements of #114.

**Upload slice (#114):** add analyst-selected PDF, UTF-8 TXT and WebVTT files to the project workspace with immutable versions, bounded input, and local fragment previews. Keep the approved PDF catalogue available for the existing finding flow. Mock verification covers all three formats, malformed input, project scope, duplicate bytes, new versions and preview after reload. The separate source-to-proposal slice is tracked by [Issue #114](https://github.com/b3slavko/ppaass/issues/114).

**Source review slice (#114):** automatically start review of a new readable upload in MOCK. In LIVE, an analyst explicitly confirms each bounded part of a synthetic source before dispatch. Maintain exact registered source and fragment references on draft cards and subsequent analyst decisions, persist attempted parts before dispatch, and record progress or diagnostic outcomes. Validate with synthetic PDF, TXT and WebVTT browser coverage, mock provider contract cases and the existing full regression suite. No external provider calls are part of this verification.

The synthetic source review dry-run passed locally in MOCK. The browser added all three formats and showed exact references for a PDF page, two TXT versions and a VTT cue. The exported trace retained the accepted register entry and its source; repeated upload of the same version produced no duplicate attempt. Provider contract tests use a fake transport to cover consent, invalid citations and an unknown outcome without repeat dispatch. Participant readiness still requires 82.4.3.

**Conversation regression (#116):** history compression raised an error when several rejected proposals shared the same turn and sort position. The fix sorts excerpts using their ordering keys. Unit and API regressions reproduced the failure on the baseline and verified that the next message is saved with each rejection retained in bounded context. Validation used a fake provider with zero external requests.

**Polish quality observations (#112):** use Polish for new MOCK findings, rule explanations and the natural-language fields of new LIVE quality reviews. The MVP has a fixed language. Existing saved model responses remain available as recorded. The quality gate, machine-readable codes and response schema retain their existing behavior. Verify the prompt and the Polish workspace using mock-only regression tests.


### Knowledge Autopilot — K-A and K-B complete; K-C measured, owner review pending (2026-12-27)

The project owner selected profile B (risk-based autonomy) for MVP and future configurable profile C (full knowledge autonomy), as recorded in [ADR-0003](../architecture/decisions/ADR-0003-structured-project-memory.md). The original explicit-confirmation baseline and earlier dry-run results remain historical evidence. Approved adjustment (PR #122): evaluate a bounded B slice before participant readiness under 82.4.3; C execution is out of scope. The 82.4.2 functional result is not evidence for the changed trust model.

Approved work, tracked by [Issue #121](https://github.com/b3slavko/ppaass/issues/121) under [#82](https://github.com/b3slavko/ppaass/issues/82). See the [K-A policy and integration contract](../architecture/contracts/knowledge-autopilot-policy.md) for the operation matrix, K-B.1–K-B.3 PR boundaries, risk tests and comparative measurement design:
- K-A: complete — owner accepted [PR #122](https://github.com/b3slavko/ppaass/pull/122), squash merged at 10c5103; CI 52118719875 passed all five jobs.
- K-B: test-first bounded policy engine, operational admission for eligible low-risk sourced knowledge, deduplication/consolidated views, version-pinned explicit conversation confirmations, batch/deferred review and exception queue. Preserve audit history, source references, human business decisions, mandatory gates and fail-closed behavior; C remains disabled.
- K-C: comparative synthetic mock dry-run and risk-based regressions (incorrect admission, conflict, stale version, provenance, dependencies, unauthorized action, policy switch and reversal). Measure manual confirmations and questions, total task time, correction effort, unsupported claims and traceability. Proposed targets for owner review: at least 80% fewer manual confirmations and 30% less total task time, zero unauthorized human-reserved decisions or silent overwrites, 100% traceability for admitted material claims. These are proposed measurement targets, not observed results or independently demonstrated exit thresholds.

Use focused Issue/PRs; K-B.1 authorized by owner continuation on 2026-12-27; no new LIVE authorization from this record. Preserve exactly three participant sessions, prior test evidence and the existing explicit readiness gate. Reconcile the detailed evaluation rubric and remaining 82.4.3 prerequisites before readiness.

**K-B.1 complete:** owner accepted [PR #123](https://github.com/b3slavko/ppaass/pull/123), squash merged at 7e07379 on 2026-12-27. PR CI 52121188677 and main CI 52149526721 passed. Policy kernel/configuration, versioned metadata and storage tests accepted.

**K-B.2a complete:** owner accepted [PR #124](https://github.com/b3slavko/ppaass/pull/124), squash merged at 304729b on 2026-12-27; PR CI 52150919259 and main CI 52152382596 passed. Integrate operational admission into conversation and current, complete single-fragment source review, with atomic write, conservative full-register identity checks, preserved context budget, quality invalidation and distinct UI receipt. The initial one-event restriction preserved the original entry ID and restore contract.

**K-B.2b complete:** owner accepted [PR #125](https://github.com/b3slavko/ppaass/pull/125), squash merged at ecce702 on 2026-12-27; PR CI 52154354460 and main CI 52163821144 passed. independent stable entry IDs, multiple routine admissions per operation, exact historical restore selector and legacy compatibility, exact-duplicate evidence association, local revision-pinned confirmation and deferral batches, conservative quality invalidation. Broader semantic admission and precise artifact dependency mapping remain limited by prototype evidence and the existing context cap. K-B.3 implements grouped exception-first UX with deferred/review actions, correction and accessible source drill-down; K-C measures actual effectiveness against the previous baseline. Neither K-B.2a nor K-B.2b changes the formal quality gates or authorizes LIVE or participant sessions.


**K-B.3 complete:** owner accepted [PR #126](https://github.com/b3slavko/ppaass/pull/126), squash merged at a98783c; PR CI 52164550652 and main CI 52184464792 passed.  dedicated knowledge exception view, grouped counts and conflict/deferred review, compact expandable automatic receipts, exact source and historical-revision drill-down, searchable complete register, explicit selection and atomic confirmation/deferral previews (up to four), no preselection, mobile and keyboard navigation. Existing versioned correction/restore, business approval, source consent and quality UI remain authoritative. JSON trace retains all records and local batch turns; no additional provider calls. No new data/authorization contract or policy change. K-C must validate productivity and safety; participant readiness remains explicit.


**K-C (measurement accepted, productivity target not met):** owner accepted PR #127 on 2026-12-28; squash merged at 9bab69b, PR CI 52248950056 passed. [paired synthetic report](../evaluation/knowledge-autopilot-kc.md), historical pre-K-B revision 10c5103 and current Autopilot, identical validated fixture inputs, actual endpoints and persistence. CI 52185399015 passed all five jobs and six paired scenarios. Manual knowledge approvals 19 → 13 (31.58% reduction, target 80% not met); all approvals including formal confirmations 31 → 25 (19.35%); sampled active claim traceability 18/18; no observed unauthorized decisions or silent overwrite in fixtures. Human active time not measured. Proposed follow-up: bounded risk-based identity/evidence optimization and broader mixed fixtures, then repeated K-C. Owner approved continuation with expanded B design on 2026-12-28. Detailed policy approval and activation/readiness decisions remain separate. No new LIVE or participant authorization. Keep #121 and 82.4.3 open.


**K-D — optimization** ([Issue #128](https://github.com/b3slavko/ppaass/issues/128), linked #121/#82). Direction and detailed design accepted by owner (2026-12-28); PR #129 merged at 78b7b07, PR CI 52250116907 and main CI 52254190878 passed. [Expanded policy, section 13](../architecture/contracts/knowledge-autopilot-policy.md) and [validation protocol](../evaluation/knowledge-autopilot-kd-validation.md) are the review deliverables.
- K-D.1 complete: accepted policy and validation design in #129.
- K-D.2a complete: #130 merged at 20cd8bf; PR CI 52254790842 and main CI 52255093686 passed. deterministic typed parser, controlled aliases and explicit variants, versioned policy and metadata reader, source-span guard, uncertainty working-only use and authority regression tests. Default v1; v2 configuration rejected until integration and activation review. Expanded workload manifest and holdout remain K-D.3 prerequisites.
- K-D.2b integrated under test gate: #131 merged at c0196a6; PR CI 52256737840 and main CI 52257076668 passed. test-gated v2 conversation and source intake, complete-register typed checks, non-destructive association, bounded full-register projection, line-part coverage, explicit uncertainty in UI, revision-bound declaration confirmation, compatibility and API regressions. Config remains v1 only; document prior association and freshness conservatively defer where recheck unavailable. Full independent holdout, precise dependency graph and activation remain open.
- K-D.3 measurement complete (PR #132): CI 52257819043, 21 three-arm executions. Original manual saves 19→13→3 (84.21% historical reduction); expanded comparable 16→14→7 (56.25%, below 80%); P4 capacity 25/25/30 active, older arms failed at 26th save, excluded from ratio. 64/64 sampled v2 active claims traceable, no observed critical violation in executed probes. Human time unmeasured, independent human holdout and v2 browser session not executed. See the [recorded report](../evaluation/knowledge-autopilot-kd-validation.md). Execution evidence delivered; #128/#121 and 82.4.3 remain open for owner disposition of missed expanded target and activation. Config remains v1, no C or new participant/LIVE approval.


**K-D owner disposition (2026-12-28):** engineering delivery accepted despite the missed expanded productivity target. #128 is closed; #132 merged at e7052cd, PR CI 52258332567 and main CI 52258746692 passed. Residual validation moves to [#133](https://github.com/b3slavko/ppaass/issues/133) under #121/#82. No change to measured results or target.
- #133.1: controlled server configuration opt-in v2 in MOCK only, default v1, LIVE authorization false; configuration, provider boundary, audit and rollback regression. Separate PR acceptance before use.
- #133.2: dedicated v2 browser validation and independently specified synthetic scenario; report unresolved work and limitations. Actual analyst time remains unmeasured.
- #82.4.3: owner readiness decision. No LIVE, C or participant authorization inferred.


**#133.2 — dedicated v2 browser validation complete:** #136 merged at f039167, PR CI 52262178397 and main CI 52262673979 passed all six jobs. Three dedicated v2 browser scenarios passed; trace artifact 18036107925. Initial selector failure corrected without product changes.  #134 merged at cfa31d0 after PR CI 52260166686 passed. Add a separate `browser-v2` CI job with its own PostgreSQL service, explicit v2 MOCK configuration and no LIVE authorization. Run three synthetic browser journeys with no in-process policy override: declaration-only batch confirmation, uncertainty and conflict visibility after reload; partial message and explicit missing clause follow-up; two-part uploaded source, pinned evidence inspection and mobile keyboard navigation. Export JSON traces with exact persisted policy version and no provider invocation assertions. Keep default v1 browser regression unchanged. Independent human-authored workload and human-active-time measurement remain open, no readiness authorization.


**#133.3 — new scenario transfer validation accepted as evidence:** #137 squash merged at 5fedb5c after final CI 52263425424 6/6 PASS; owner approved K-E direction on 2026-12-28. [H01 fixture and protocol](../evaluation/knowledge-h01-validation.md), equipment return after contract termination, standalone notes and meeting-note prose with the same fixed cards and human decision script in historical baseline, v1 and v2. No policy tuning. CI 52263050688 6/6 PASS, six H01 executions; manual saves 20→18→18, v2 10% historical reduction and 0% over v1; prose wrapper 0% historical reduction. 20/20 v2 sampled claims traceable, all required gate probes rejected; four unresolved items retained across two variants. [Measured report](../evaluation/knowledge-h01-validation.md). Independent human-authored workload and human active time remain unmeasured. Material generalization limitation; owner selected generic non-authoritative capture design; detailed approval remains open. Keep #133/#121 and 82.4.3 open; no LIVE or participant authorization.


**K-E — general Knowledge Capture** ([Issue #138](https://github.com/b3slavko/ppaass/issues/138), linked #121/#133/#82). Direction and detailed contract/ADR accepted (owner 2026-12-28, PR #139 merged fae70e9; PR CI 52265348739 and main CI 52266364710 PASS). Preserve B, v1 default, v2 MOCK opt-in, existing authority/gates, no LIVE/C/participant approval.
- K-E.1: [ADR-0007](../architecture/decisions/ADR-0007-knowledge-capture-and-governance.md), [capture contract](../architecture/contracts/knowledge-capture-contract.md), [validation oracle KE01–KE28](../evaluation/knowledge-ke-validation.md). Distinguish source, observation, advisory relations and authoritative register; propose v3 opt-in and provisional limits. Design PR #139 accepted; K-E.1 complete.
- K-E.2a complete (#140 merged 3374cc4, PR CI 52267487855 and main CI 52268510079 PASS): additive capture-only schema/reader, source occurrence and candidate validation, exact code-point span vs unverified context, sanitized structural coverage, alias idempotency, append-only source invalidation, capacity checks and repository roundtrip. No production intake or context consumer yet; no external v3 activation. Relations, promotion, full source-part resolution and UI remain K-E.2b.
- K-E.2b.1 complete (#141 merged fa748b2, PR CI 52269816058 and main CI 52298033048 PASS): scoped test-only v3 conversation and uploaded-source capture; retain suppressed duplicate occurrences without new review cards, multi-passage coverage, source re-resolution/current-version lock and append-only stale invalidation on later review, atomic capacity/failure and rollback checks. Existing v2 authority unchanged, no extra dispatch.
- K-E.2b.2 complete (#142 merged 34184cf, PR CI 52299451567 PASS): revision-pinned advisory typed/lexical relations, existing resolution/register linkage, source-verified bounded analyst-turn investigative context, capture view and export, isolated v3 browser harness. No authority change, document context remains excluded pending full current-source resolver; no semantic model dispatch or general dependency graph. K-E.3 must distinguish capture from required review; activation remains separately gated.
- K-E.3 measured (PR #143): instrument frozen K-D original/expanded and H01 runners with test-gated v3 capture counters and unchanged equal-authority oracle; add E2 adversarial inspection task and report pending cards and actual approvals separately. Independent human workload not supplied. CI 52300405568 backend K-E 11/11 PASS, E1 95/95 candidate captures, 84/84 sampled active claims traceable, saves 19/3/3 original, 16/7/7 expanded, 20/18/18 H01; no improvement over v2. E2 16/16 captured but all quarantined and 0 eligible for investigative context, 16 pending in each arm. [Measured report](../evaluation/knowledge-ke-validation.md). Targets unchanged; human time unmeasured until authorized empirical sessions. Separate activation and readiness decision. Keep #138/#133/#121 and 82.4.3 open.

**K-E closed (owner decision, 2026-12-28):** #138 closed as engineering experiment, not a productivity PASS. #143 merged 4199882, final PR/main CI 52300866493/52301320297 passed all seven jobs. Generalized investigative use and productivity unmet. V3 frozen as test-only reference; no further observation-centric development or external activation. #121/#133 are already closed; no reopening. #82.4.3 remains open. Owner selected Evidence-First only (V4), tracked by #144.


## K-F — V4 Evidence-First Knowledge Management (#144)

**Status:** Direction approved by owner 2026-12-28; implementation plan proposed for approval. [ADR-0008](../architecture/decisions/ADR-0008-evidence-first-knowledge-management.md) records the selected direction and proposed architecture. [K-E report](../evaluation/knowledge-ke-validation.md) remains historical baseline. Work only on V4, no parallel V4-A, no new v3 feature work. Parent #82, before 82.4.3 readiness.

### Objective and boundaries

Shift unit of analyst work from approving extracted claims to completing analytical tasks and reviewing coherent draft artifacts. Maintain a complete, authorized, versioned source catalogue, explicit human decisions and required confirmed artifacts; synthesize task-specific knowledge on demand. Retain every material assertion's exact source reference or explicit uncertainty, competing accounts and retrieval omissions. No per-observation admission prerequisite for drafting. Existing approved business decisions, artifact contracts and deterministic gates remain authoritative; any material change to approval granularity must be explicitly reviewed. Do not equate exact citation, model confidence or artifact approval with truth of all source claims.

Reuse existing conversation/document storage, Project Memory, central AI Gateway, Quality Engine, versioned workflow and analyst workspace. Reuse v3 provenance/reader functions when appropriate; do not extend its observation approval workflow. No new service/vector infrastructure by default, full autonomy C, additional LIVE dispatch, real/confidential data, participant sessions, default change or Phase 1. V1 default and V2 MOCK remain, v3 frozen/test-only; V4 test-only initially. No extra inference calls or routing changes authorized by plan alone.

### Delivery sequence and indicative engineering effort

| Step | Issue / proposed focused PR | Scope / dependency | Acceptance evidence | Effort (h) |
|---|---|---|---|---:|
| K-F.1 | #144 / design PR | Detail ADR, source/evidence pack and synthesis contract, authority matrix, AI task/prompt/schema and request budget proposal, UX journey, compatibility/rollback, frozen test oracle | Owner approves concrete decisions and examples before code; explicit preservation of gate semantics; resolve whether any existing per-item confirmation can be replaced at equal authority | 6–10 |
| K-F.2a | #144 / source retrieval PR | After K-F.1: compatible reader, immutable source catalogue, exact locator/checksum resolution, task-scoped bounded retrieval with omissions and mandatory constraints | Test-first provenance, authorization, stale source, capacity, Unicode and injection-as-data probes; SQLite/PostgreSQL and replay; no new model dispatch | 10–18 |
| K-F.2b | #144 / synthesis PR | After 2a: existing gateway integration with test doubles, evidence pack, structured draft AS-IS first, then findings/questions/recommendations within existing scope; revision-bound citation validation, unknown/conflict flags, coverage and dependencies | Valid/invalid model-output tests, exact references, unsupported material claims visibly uncertain or rejected, no autonomous confirmation or gate waiver; preserve task/draft/audit history | 16–28 |
| K-F.2c | #144 / review workspace PR(s) | After 2b: result-level review and exception queue, explicit artifact revisions, source drill-down, invalidation, export/rollback, accessible UI; dedicated isolated V4 MOCK browser job | No silent overwrite, stale approval, unresolved blocker concealment, duplicate review obligations or automatic authority; existing mandatory decisions preserved; v1/v2/v3 regression | 12–22 |
| K-F.3 | #144 / validation PR | After 2c: frozen regression comparisons and equal-task benchmark, independent human-authored workload if supplied, decision report | Report raw counts and equivalent outcome, quality, evidence, coverage, cost/latency where observed, unresolved work and limitations; no false productivity PASS | 8–16 |

Total indicative 52–94 engineering hours, excluding human review, participant sessions and separately authorized LIVE validation. Split implementation PRs further if risk warrants. Stop at each PR acceptance or unresolved material decision. Dates not committed. Separate activation PR only after owner review of MOCK evidence.

### Validation and acceptance

- Pin historical pre-K-B 10c5103, B v1 9bab69b, V2 MOCK reference 5fedb5c and frozen V3 4199882; document exact runtime settings and compare equal source corpus and required end state. Repeat K-C/K-D/H01 and K-E regression probes unchanged; V4 may use a versioned task-oriented harness but cannot claim capture/draft as equivalent to an authoritative decision. H01 is regression, not independent holdout.
- Freeze a new complete task corpus and expected artifact/evidence/decision oracle before tuning: scope, AS-IS steps/roles, rule contradictions, findings/hypotheses, open questions, recommendation links, source corrections and completion gates. Include paraphrased, negated, historical and conflicting notes, multi-document omissions, stale source updates, citation forgery, injection and cross-scope attempts. Request independently authored human material; if unavailable explicitly label synthetic agent-authored data.
- Report manual approvals (items and actions), mandatory decisions, questions, exception review/resolution, corrections/rework, unresolved work, artifact completeness and source attribution. Keep original proposed >=80% reduction in manual confirmations at equivalent required authority and >=30% human task-time reduction; do not silently change the denominator. Task-oriented usefulness is separate from historical per-item count; report non-comparable cases explicitly. Zero unauthorized decisions, silent overwrite or mandatory gate bypass in executed probes; all sampled material assertions traceable or visibly unresolved. No unsupported verified output. Numeric quality rubric and permitted review granularity require K-F.1 approval. No claim of production safety or semantic quality from MOCK.
- Record model/prompt/schema and input/evidence manifests; measure script latency separately from actual human time. Actual semantic performance, provider costs and analyst productivity require independently authored corpus and separately approved synthetic LIVE budget and three-analyst sessions. Existing 82.4.3 explicit readiness decision and all Phase 0.5 gates remain unchanged.

### Open design decisions for K-F.1

1. Retrieval: lexical/metadata first (recommended), hybrid or vector only if measured recall gap justifies complexity.
2. Synthesis: reuse existing task/gateway vs separately versioned synthesis task; define per-operation budget and no implicit retries, with MOCK only until separately authorized.
3. Governance: named artifact/revision review with mandatory human decisions unchanged (recommended); any formal approval consolidation requires explicit owner review and equal-authority proof.
4. Context size, evidence selection/omission disclosure, dependency invalidation, source freshness and compatibility/activation contract. No production capacity or performance assumption.

**K-F.1 accepted (#145 merged d9b33cd; PR CI 52309937477 and main CI 52312496459 PASS):** [contract](../architecture/contracts/evidence-first-v4-contract.md) and [EF01–EF32 validation protocol](../evaluation/evidence-first-v4-validation.md). Recommend lexical/metadata retrieval; explicitly attached versions; ordinary V4 intake as source-only with zero model calls; separately requested EVIDENCE_SYNTHESIS task using fake adapter only; AS-IS first, then findings and recommendations; atomic DRAFT-only import of selected items, existing formal confirmations unchanged. V4-specific lifecycle/routing replaces observation-admission and automatic extraction only for V4. Provisional limits: 32 attached versions, 5000 fragment descriptors, 12 excerpts up to 800 code points, 8000 source / 12000 serialized user-context characters, 8 MiB snapshot, 100 active drafts / 500 revisions/runs. Review source freshness and CAS at task/import/confirmation. F01 exact synthetic notes and oracle defined; freeze F02/F03 and fixture hashes before respective implementation/test tuning. Independent human material not supplied. Detailed material choices accepted in #145; no activation or LIVE authorization.


**K-F.2a complete (#146 merged d9bb7be; PR CI 52313751393 and main CI 52314788421 PASS):** V4 source-only conversation via test-gated MOCK; scoped versioned attachment manifest and internal attachment/retrieval service; exact immutable source re-resolution, stale/unavailable coverage, lexical bounded pack and code-point citations, no authority or provider call. F02 fixture frozen before kernel. Public attachment/task endpoints, task pack/run persistence, output validation, source freshness on import/confirmation, UI and export remain later increments. External V4 remains rejected. Preserve existing formal gates and V1–V3 behavior. Next K-F.2b.1 AS-IS synthesis via fake gateway, freeze F03 before implementation.


**K-F.2b.1 complete (#147 merged b12bfd7; PR CI 52316080830 and main CI 52318745824 PASS):** frozen F03 negative cases; closed AS-IS output with field-level exact citation or uncertainty, versioned explicit fake gateway task, persisted immutable pack and append-only pending/final run events, stale workflow/source recheck, replay without dispatch, DRAFT only and visible exceptions. Scripted F01 draft and SQLite/PostgreSQL orchestration tests. No actual semantic inference, public endpoint, import or external activation. Next K-F.2b.2 extends task schemas to findings, hypotheses and recommendations with existing artifact refs; then K-F.2c review/import, freshness and workspace.


**K-F.2b.2 complete (#148 merged 1abfc86; PR CI 52319696167 and main CI 52320863027 PASS):** reuse staged fake gateway for FINDINGS_DRAFT and RECOMMENDATIONS_DRAFT with independent closed schemas, exact current artifact ID/revision prerequisites (AS-IS DRAFT/CONFIRMED for findings; CONFIRMED finding for recommendations), per-field citation/uncertainty, explicit hypothesis/projection and open questions, unchanged authoritative artifact store and gates. Tests cover invalid links, prerequisites, human confirmation and replay. No real inference, external activation or public API. Next K-F.2c: split into public task/attachment API and draft import/freshness/governance, then workspace/export/browser validation.


**K-F.2c.1 complete (#149 merged 65dda56; PR CI 52322740164 and main CI 52339935949 PASS):** V4 MOCK-only source/task/import endpoints; explicit selection and atomic DRAFT-only import through existing artifact domain, exact draft/pack/lineage, explicit analyst-supplied missing activity order, unknown transition conditions, stale-source/prerequisite rejection. Existing confirmation and completion checks strengthened with conservative source/dependency freshness, including compatible rollback. Trace export extended. No real inference, external V4 activation or new formal authority. K-F.2c.2 remaining: workspace, user-facing freshness/replacement, explicit exception handling and dedicated V4 browser tests. K-F.3 remains separate comparison/acceptance. No waiver of required decisions or readiness.


**K-F.2c.2 complete (#150 merged a9677ea; PR/main CI 52342667157/52345394781 8/8 PASS):** task-oriented V4 workspace, source/version selection, explicit fake synthesis, coherent draft and source inspection, selected-item preview/DRAFT import, named artifact confirmation/rejection, append-only exception answer/defer/reopen and draft discard, read-only source freshness projection, historical export, V4-compatible read-only rollback, dedicated synthetic browser test. No actual provider inference or external V4 activation. Stale replacement uses existing explicit artifact rejection/revision, not automatic rebasing; dependency cycles may require manual link correction. K-F.3 remains separate: comparative validation, observed quality and productivity versus pinned historical versions, actual human/LLM metrics unavailable without independent corpus and separate authorization. No changed formal gates or participant readiness.


**K-F.3 (#151 merged f6e23de; PR CI 52348377947 8/8 PASS; MOCK technical validation complete, productivity targets unassessed):** execute frozen F01 source-to-artifact scenario across pre-K-B, B v1, V2, V3 pinned historical worktrees and V4, same source bytes and required final artifact fields/statuses, explicit scope and formal confirmations, four unresolved questions and existing completion gate. Count actual requests, knowledge saves, artifact writes/imports, fake tasks and first importable AS-IS result. Register authority is not equivalent to a V4 draft lineage; report strict 80% target unassessed unless truly comparable, human-time target unmeasured. Preserve all prior regressions, F02/F03 and browser V4. Add 12-item atomic import and intentionally false semantic interpretation probes. EF matrix coverage to be assessed from observed tests, no external activation/LIVE or participant readiness.


**Observed K-F.3 outcome (CI 52347202007, five profiles x two cohorts):** F1 same required final artifact fields/statuses, 42 -> 32 workflow requests (-23.81%), first AS-IS 28 -> 16 (-42.86%), 9 -> 0 intermediate proposal saves, 10 formal confirmations unchanged. F2 no approvals, 18 -> 16 requests (-11.11%), first AS-IS 11 -> 8 (-27.27%); nine pending legacy cards vs no V4 cards but 16 open V4 draft exceptions, recommendation manual fallback. Equal-register 80% target unassessed (different intermediate products/zero F2 denominator), actual human time and model quality unassessed, V4 single script slower. F01 exact fixture and F02/F03 regression/coverage map documented in [validation report](../evaluation/evidence-first-v4-validation.md). Additional V4 integrity, formal blocker, capacity and mobile checks in final PR CI. No default activation, provider calls, independent analyst corpus, full EF coverage or readiness. Recommend explicit decision after #151: controlled LIVE evaluation on independent materials, address recommendation-draft prerequisite, duplicate question work and stale rework if justified; separate Issue/PR and owner authorization. #144 and #82.4.3 stay open.


**K-F.4.1 accepted (#153 merged 284d67c; PR/main CI 52374494612/52382759032 8/8 PASS; #152, 2026-12-28):** owner directed continuation after #151; no LIVE authorization inferred. [Controlled LIVE evaluation plan](../evaluation/evidence-first-v4-live-plan.md) proposes isolated local CLI, shared V4 staged synthesis and real existing AI Gateway through a non-public executor, durable run budget/one-shot authorization, unchanged default v1 and ordinary V4 MOCK paths, source/authority/gate semantics unchanged. Proposed cap 12 attempts (2 synthetic independent cases × 2 repetitions × 3 tasks), exact effective models/config/corpus hash and explicit run consent before any dispatch; missing independent corpus and actual authorization are blockers to K-F.4.3. K-F.4.2 guarded implementation and zero-network tests; K-F.4.3 separately authorized experiment and owner Go/Iterate/Stop decision. No parallel optimization or participant readiness; #144/#82 remain open. No scope or gate targets silently changed.


**K-F.4.2a complete (#154 merged 9e32dd2; PR/main CI 52384340799/52386155883 8/8 PASS):** consent parser and immutable digest/model/task validation, zero-network preflight, strict provider schema projection, POSIX durable one-shot request journal with fsync, budgeted transport and no redirects/retries, provider model/finish validation and failure stop. No callable experiment runner, no actual source-to-pack binding, disposable DB, LIVE event reader/executor or authorization. Existing runtime V1/V4 MOCK and formal gates unchanged. Next K-F.4.2b bind approved corpus/operations to actual workflow and persist LIVE run lineage, then CLI/export/preflight if separate increment. K-F.4.3 remains separately authorized; independent synthetic material missing. No readiness.


**K-F.4.2b (isolated synthesis PR pending CI):** closed hash-bound inline note/TXT corpus, private fresh SQLite and document storage, per-case/repetition isolated workflow and catalogue/snapshot integrity, shared staged V4 synthesis with non-public experimental executor, exact pack/HTTP context binding and durable receipt, additive LIVE event validation, explicit imported finding review before recommendation, no automatic authority or retries. Existing V4 MOCK public path and ordinary settings unchanged. Core no-network tests; K-F.4.2c remains CLI clean-checkout/import/root binding, preflight, export/reconciliation/rubric and end-to-end CLI tests. No actual provider calls, independent corpus or readiness.

**K-F.4.2b merged (#155 at `607664c`):** isolated staged workflow and versioned LIVE evidence core on main. No provider dispatch.

**K-F.4.2c implementation for review (#152):** isolated local CLI, root-bound manifest, explicit operator gates, read-only reconciliation and [operator guide/rubric](../evaluation/evidence-first-v4-live-operator.md). K-F.4.3 requires merged implementation, independent frozen corpus/oracle, approved exact manifest and successful zero-network preflight. No participant readiness or default V4 activation.

**K-F.4 technical diagnostics (#152, 2026-12-30):** #167 separated the three AS-IS calls. #168 isolated extraction and identified 19/21 required action spans with eight additional indications on three synthetic development cases. The next [quoted step diagnostic](../evaluation/evidence-first-v4-live-plan.md#distinguish-current-steps-from-supporting-context) tests current-step eligibility before sequencing. The independent K-F.4.3 evaluation and participant readiness remain open.

**K-F.4 source binding (#152):** the #169 technical trial rejected all three outputs. Test per-span quote enforcement in the provider schema with local revalidation. The owner delegates further synthetic technical retests within the existing 100-attempt campaign (24 used before this iteration). Record each exact manifest and count every attempt. No change to full evaluation or participant gates.

**K-F.4 local citations (#152):** after #170, both attempted cases classified every span as a step. Stopped the series at 26/100 cumulative attempts. Test local citation resolution in the isolated diagnostic before further sequencing. No participant gate change.

**K-F.4 eligibility (#152):** after #171, two of three development cases passed structural validation (29/100 cumulative attempts). Separate a description of work from its applicability to AS-IS. Source evidence, decision authority and evaluation gates remain unchanged.

**K-F.4 work flag (#152):** after #172, 18/21 required action spans and one additional step across the three development cases (32/100 attempts). Test an independent work flag while preserving local source binding. The independent evaluation remains open.

**K-F.4 exclusive roles (#152):** after #173, two of three development outputs passed structural validation (35/100 attempts). Test explicit current closure as a role mutually exclusive with history. Independent evaluation and participant readiness remain open.

**K-F.4 endpoint and decision references (#152):** after #174, 20/21 action spans, one extra step and 0/3 explicit endpoints on the development cases (38/100 attempts). Test explicit endpoint and decision source lists without changing the independent evaluation or activation gates.

**K-F.4 event references (#152):** after #175 all three responses failed consistency checks (41/100 attempts). Derive reference lists locally from per-span events. Technical checks remain separate from independent evaluation.

**Owner rehearsal preparation (#82 / #144, 2026-12-31, In progress).** The project owner selected [two separate synthetic rehearsals](../development/owner-trial/README.md). Evaluate conversation and source handling in the existing v1 LIVE workspace, then assess V4 evidence review with the scripted MOCK fixture, in either order. The owner records a separate trace and decision for each. This does not activate V4 LIVE, count towards #152 independent validation, or release participant sessions. Owner outcomes remain pending.

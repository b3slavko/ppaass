# Phase 0 Exit Review and Phase 0.5 Validation Plan

- **Status:** Submitted for explicit project-owner approval; not yet approved.
- **Tracking:** [Issue #14 — Phase 0 alignment](https://github.com/b3slavko/ppaass/issues/14)
- **Phase 0 baseline:** [Active Phase plan](../ACTIVE_PHASE.md)
- **Evaluation method:** [MVP and Pilot Evaluation Specification](../evaluation/mvp-pilot-evaluation-specification.md)
- **Session record:** [Phase 0.5 Session Assessment Template](../evaluation/phase-0.5-session-assessment-template.md)
- **Decision date:** 2026-12-20

## 1. Executive recommendation

**Recommendation: accept Phase 0 as complete for product/architecture design-baseline purposes and authorize Phase 0.5 planning execution only after this plan is explicitly approved. Do not authorize Phase 1 implementation yet.**

The project has completed the planned Phase 0 documentation workstreams W0.1–W0.4. The remaining uncertainty is not a missing architecture document: it is empirical validation of the analyst task, interaction model and thin-prototype feasibility, plus owner/specialist approvals required before sensitive data or external services are used.

This is a **conditional handoff**, not a claim that the product is validated, implemented, secure for production, legally approved or ready for a live pilot.

## 2. Phase 0 exit evidence

| Exit area | Evidence on main | Assessment | Remaining limitation / gate |
|---|---|---|---|
| Primary analyst, scenario, MVP boundary and outputs | [PR #24](https://github.com/b3slavko/ppaass/pull/24); [UX baseline](../ux/README.md); Issue #15 closed | **Met as owner-approved desk-based baseline** | No representative analyst interviews or observed task sessions. Persona and ergonomics remain hypotheses. |
| UX journey and HTML wireframe | PR #24; standalone HTML wireframe linked from UX baseline | **Met as conceptual baseline** | Static wireframe only; no browser, accessibility or usability test evidence. |
| ADR-0001–ADR-0005 | Accepted ADR records and index; Issue #16 complete | **Met** | Future material decisions still require successor ADR/owner approval. |
| C4 L3, L4 and traceability | [PR #27](https://github.com/b3slavko/ppaass/pull/27), [PR #28](https://github.com/b3slavko/ppaass/pull/28); 8 containers, 56 components | **Met at documentation/structural-review level** | No diagram rendering or implementation verification is claimed. |
| Component contracts | Contract standard and B0–B9, [integrated review](../architecture/contracts/b9-integrated-review.md); PRs #30, #33, #34, #38, #42, #44, #46, #48, #50; Issue #29 closed after owner acceptance | **Met as accepted design-artifact set** | Contracts are not implemented behavior. The B9 report's historical “Draft pending acceptance” wording should not be read as overriding the later owner acceptance/Issue #29 closure. |
| Data, evidence, security, privacy and human controls | [PR #51](https://github.com/b3slavko/ppaass/pull/51) through [PR #54](https://github.com/b3slavko/ppaass/pull/54); Issue #17 closed | **Met as Phase 0 design baseline** | Named accountable owners, retention periods, legal basis, provider data-class approvals and specialist sign-offs remain outstanding. |
| Hybrid and operational constraints | W0.3 documents, ADR-0004 and ADR-0005 | **Met as bounded design baseline** | No production topology, provider, operational owner or recovery objective is approved. |
| MVP/pilot evaluation measures | [PR #56](https://github.com/b3slavko/ppaass/pull/56); 12 measures M01–M12; Issue #18 closed | **Met as evaluation design** | No sessions, baseline or quantitative target has been collected/approved. The roadmap's 80% traceability proposal remains unapproved. |
| Phase 0.5 gate preparation | Evaluation specification and session template from PR #56; this plan | **Prepared; owner approval pending** | Recruitment, prototype implementation, external AI use and data processing are not authorized by documentation alone. |
| Phase 1 handoff | This review and the Phase 0.5 plan below | **Submitted for approval** | Phase 1 Issues #5–#10 must remain blocked until Phase 0.5 Go and a separately approved Phase 1 plan. |

### Exit conclusion

The Phase 0 design-baseline deliverables are complete. The evidence supports closing Phase 0 **only with the explicit boundary that Phase 0.5 is a mandatory pre-implementation validation gate**. No acceptance criterion is being used to imply empirical validation or specialist sign-off that has not occurred.

## 3. Unresolved decisions and gates

The W0.3 register assigns owner roles and revisit triggers but does not appoint named people. The following must be resolved before the relevant activity:

1. **Named owners and reviewers:** project owner assigns accountable individuals for business/data ownership, security, privacy/legal, records, identity, platform operations and AI provider governance.
2. **Research participants and consent:** approve recruitment profile, consent/information materials, privacy handling and session evidence retention.
3. **Scenario/corpus:** approve an anonymized or synthetic customer-service scenario and PDF corpus; confirm that all content is permitted for the proposed processing.
4. **Prototype data flow:** approve hosting, access, logging, storage and deletion for the thin prototype.
5. **AI processing:** no external AI dispatch until the provider, contract, processing location and permitted data classes are explicitly approved. Prefer a local/mock provider or fully synthetic content where approval is absent.
6. **Security controls:** agree supported PDF size/complexity limits, malware scanning/quarantine approach and safe extraction path before accepting participant-supplied files. The planned corpus should be pre-prepared and immutable during sessions.
7. **Evaluation thresholds:** decide whether to retain, revise or remove the roadmap's proposed 80% traceability criterion before sessions. It is not currently an approved target.
8. **Operational boundary:** identify who owns prototype deployment, incident response and data deletion for the validation environment.

Until the relevant gates are approved, use synthetic/anonymized data and disable any unapproved external data flow. No real/confidential organizational data is in scope by default.

## 4. Phase 0.5 — approved scope proposal

### Objective

Test whether a beginner analyst can create a reviewable, source-grounded first process draft and a useful list of open questions with a thin analyst–agent prototype, while understanding evidence status, uncertainty and approval boundaries.

### Fixed scope

- **Participants:** exactly 3 beginner or early-career process analysts, each in an individual moderated session. Results are formative and directional only.
- **Scenario:** one anonymized customer-service request-handling process.
- **Corpus:** a small, pre-approved PDF-only corpus with known omissions, outdated content and/or contradictions. No participant uploads.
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
- DOC ingests the pre-approved, immutable PDF corpus, identifies document versions, extracts usable text and preserves page/source references. DOC-03 is a provider-neutral port with DOC-04 as its only prototype implementation.
- WRK is not implemented. Required work is synchronous/in-process for the prototype; long-running/background job semantics are not part of this validation.

#### Explicit implementation boundaries

- No production authentication, enterprise identity integration, production authorization administration or production audit infrastructure.
- No AGT-04 recovery subsystem, AGT-12 project memory lifecycle or AGT-13 event/outbox publication.
- No SharePoint synchronization, S3 provider, participant file uploads, arbitrary file ingestion or multi-source retrieval.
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

## 5. Approval decisions requested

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
| Phase 0.5 plan and protocol | Pending | | |
| 80% traceability proposal | Pending | | |
| Data/security/provider prerequisites | Pending | | |
| Phase 1 implementation hold | Pending | | |

## 6. Follow-up work after approval

Only after this plan is approved:

1. Create a dedicated Phase 0.5 execution Issue with the approved scope and prerequisite checklist.
2. Assign named owners and obtain required specialist approvals; prepare the sanitized corpus and thin prototype under the approved data boundary.
3. Execute exactly three sessions, publish the evidence report and obtain the explicit Go / Iterate / Stop decision.
4. If Go, prepare a separate Phase 1 plan and obtain approval before opening implementation work on Issues #5–#10.

## 7. Evidence references

- [Issue #15 — Product and UX baseline](https://github.com/b3slavko/ppaass/issues/15)
- [Issue #16 — ADR dispositions](https://github.com/b3slavko/ppaass/issues/16)
- [Issue #17 — Data/evidence/security design baseline](https://github.com/b3slavko/ppaass/issues/17)
- [Issue #18 — MVP and pilot evaluation measures](https://github.com/b3slavko/ppaass/issues/18)
- [Issue #26 — C4 Level 4 and traceability](https://github.com/b3slavko/ppaass/issues/26)
- [Issue #29 — Component contract programme](https://github.com/b3slavko/ppaass/issues/29)
- [PR #51–#54 — W0.3 security/evidence baselines](https://github.com/b3slavko/ppaass)
- [PR #56 — Evaluation specification and session template](https://github.com/b3slavko/ppaass/pull/56)

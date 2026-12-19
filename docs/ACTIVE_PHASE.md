# Active Phase Plan — Phase 0: Product and Architecture Alignment

- **Status:** Prepared — awaiting project-owner approval
- **Phase:** 0
- **Roadmap:** [Project Roadmap](ROADMAP.md#phase-0--product-and-architecture-alignment)
- **Tracking Issue:** [#14 — Phase 0 alignment](https://github.com/b3slavko/ppaass/issues/14)
- **Prepared through:** [PR #13 — roadmap and agent planning rules](https://github.com/b3slavko/ppaass/pull/13)
- **Plan owner:** Project owner to confirm
- **Execution status:** Not started; no Phase 0 decision or implementation work is authorized by this plan alone.

## 1. Purpose and expected outcome

Phase 0 establishes an approved product and architecture baseline before implementation begins. It must remove or explicitly bound the decisions that could cause costly rework in persistence, workflow, project memory, quality evaluation and AI integration.

At phase exit, the project should have:
1. One approved primary analyst persona and representative end-to-end MVP scenario.
2. Explicit MVP scope, non-goals and expected analyst-facing outputs.
3. Explicit dispositions for ADR-0001 through ADR-0005 (accepted, revised, rejected or deferred), with approval and rationale recorded.
4. Documented data, evidence, security, privacy, access-control and human-approval constraints.
5. Confirmed initial deployment and operational constraints.
6. Approved MVP and pilot evaluation measures, including a method for baselines and target setting.
7. A reviewed handoff to Phase 1, with unresolved decisions assigned to an owner and a later decision point.

This is a planning document, not evidence that these outcomes have been achieved.

## 2. Current-state assessment

Repository inspection after merging PR #13 found:

- `main` contains project guidance and documentation, including the roadmap, C4 architecture views, five proposed ADRs and the technology-neutral domain baseline.
- The repository root currently has no application source tree or implementation artifacts. Treat the existing deliverables as design/documentation baselines, not implemented capabilities.
- ADR-0001 through ADR-0005 are all **Proposed**. None is approved by virtue of appearing in the architecture overview.
- Issues #5–#10 remain open and represent planned implementation work. Their acceptance criteria must be retained and refined only through the normal Issue/PR process.
- The overall roadmap is now merged. This active-phase plan is the detailed plan for Phase 0.

### Existing inputs

| Input | Current status | Use in Phase 0 |
|---|---|---|
| `docs/domain/README.md` | Initial domain baseline | Validate vocabulary, invariants and open modeling questions |
| `docs/architecture/README.md` and C4 views | Proposed target architecture | Validate boundaries and deployment assumptions |
| ADR-0001…ADR-0005 | Proposed | Review and explicitly disposition |
| Issues #5…#10 | Open implementation backlog | Check readiness and dependencies; do not start implementation |
| `docs/ROADMAP.md` | Planning baseline | Phase outcomes and exit gate |

## 3. Scope

### In scope

- Primary analyst persona, stakeholder roles and representative analyst journey.
- MVP outcome, scope boundaries, non-goals and minimum usable outputs.
- Review and disposition of the five existing ADRs.
- Domain policy questions that affect Phase 1 or the MVP: process representation, process versioning, knowledge confirmation, evidence provenance/retention and quality-rule ownership.
- Data classification assumptions, project isolation, access-control expectations, human approval and treatment of untrusted documents.
- Hybrid deployment boundaries and initial operational constraints.
- AI-provider constraints relevant to data handling, portability, cost visibility and later integration; vendor selection only if demonstrably needed now.
- MVP and pilot success measures, baseline approach and go/no-go evidence.
- Phase exit review and handoff to Phase 1.

### Explicitly out of scope

- Application code, API endpoints, UI implementation or infrastructure provisioning.
- PostgreSQL schema, migrations or pgvector implementation (Issue #5).
- Workflow state machine implementation (Issue #6).
- Project Memory implementation or retrieval implementation (Issue #7).
- Quality Engine rules/implementation (Issue #8).
- AI Gateway/provider integration (Issue #9).
- End-to-end vertical slice implementation (Issue #10).
- Production security certification, legal opinion, regulatory compliance sign-off or a live pilot. Appropriate specialists and accountable stakeholders must be involved where needed.
- Detailed design of future phases beyond decisions needed to unblock the next phase.

## 4. Assumptions and constraints

1. Initial context remains **hybrid**, **small scale**, with **quality as the primary priority**, as established during solution framing. Phase 0 must translate this direction into concrete data-location, access and operating constraints rather than silently treating it as a complete deployment design.
2. The modular-monolith direction is a proposal, not an accepted decision, until ADR-0001 is explicitly dispositioned.
3. Human analysts/process owners retain authority over business facts, process decisions and high-impact actions. The precise approval matrix must be agreed; the model must not infer authority.
4. LLM output is untrusted candidate material. It cannot itself confirm facts, authorize access, execute privileged actions or override deterministic Quality Gates.
5. PostgreSQL is the proposed transactional source of truth; pgvector is optional and should be justified by an approved retrieval use case.
6. No provider, hosting service, legal regime, data-retention duration, numerical target or budget is assumed without evidence and approval.
7. Work proceeds through Issues and focused PRs. No implementation phase begins before this plan is approved.

## 5. Work breakdown and execution sequence

All work items below are **Not started** pending approval of this plan.

| ID | Workstream | Issue | Planned output | Depends on |
|---|---|---|---|---|
| W0.1 | Persona, scenario and MVP boundaries | [#15](https://github.com/b3slavko/ppaass/issues/15) | Approved persona, journey, outputs, scope and non-goals | Stakeholder availability |
| W0.2 | Architecture decision review | [#16](https://github.com/b3slavko/ppaass/issues/16) | ADR dispositions, rationale, approval records and any successor ADRs | W0.1 and policy inputs |
| W0.3 | Data, evidence and operational constraints | [#17](https://github.com/b3slavko/ppaass/issues/17) | Data/trust boundaries, evidence policy, human controls, hybrid constraints and specialist review needs | W0.1; relevant stakeholders |
| W0.4 | MVP and pilot success measures | [#18](https://github.com/b3slavko/ppaass/issues/18) | Metric definitions, collection/baseline method, pilot evaluation and go/no-go evidence | W0.1; W0.3 |
| W0.5 | Exit review and Phase 1 handoff | [#14](https://github.com/b3slavko/ppaass/issues/14) | Evidence-based exit assessment, updated roadmap if approved, Phase 1 planning inputs | W0.1–W0.4 |

### Proposed PR sequence

1. **PR A — Product definition:** add a concise product/MVP scope document covering persona, scenario, expected outputs, boundaries and non-goals. Link to Issue #15.
2. **PR B — Architecture decisions:** update ADRs and the ADR index only to reflect decisions explicitly approved by the project owner/stakeholders; add successor ADRs where changing accepted history would otherwise be inappropriate. Link to Issue #16.
3. **PR C — Constraints and governance:** document data classification, evidence handling, retention, access/human-approval expectations, untrusted-input controls and hybrid operating constraints. Link to Issue #17.
4. **PR D — Evaluation baseline:** add MVP/pilot measurement definitions and the evaluation protocol. Link to Issue #18.
5. **PR E — Phase closure:** consolidate evidence, mark the Phase 0 exit gate, archive this plan under `docs/phase-plans/`, prepare a Phase 1 plan and update the roadmap only where approved decisions require it. Link to Issue #14.

PRs may be combined only if doing so improves review without mixing unrelated decisions. No PR may mark a decision accepted without its explicit approval record.

## 6. Decision register — options requiring human input

The following are decision prompts, not pre-approved decisions. The recommendations are starting points for discussion.

| Decision | Options and consequences | Initial recommendation | Required approver |
|---|---|---|---|
| Primary user | Process analyst as primary user; process owner/SME as co-user; or multiple equal personas. Multiple primary personas expand MVP scope and UX complexity. | Start with one primary analyst persona; treat SME/process owner as reviewer/approver unless research shows otherwise. | Project owner / product stakeholders |
| MVP scenario | Narrow interview/document-to-process-analysis journey; process-map review/improvement journey; or broad process-management lifecycle. Broader scope increases integration and governance work. | One narrow, representative journey: capture source material → structure process activities/roles → identify gaps/findings → deterministic quality feedback → analyst next action. | Project owner / representative analysts |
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

- Product/MVP definition with persona, scenario, expected outputs, boundaries and non-goals.
- Updated ADRs and ADR index with explicit status and approval evidence; or a decision log explaining why an ADR remains Proposed/Deferred.
- Data, evidence, privacy/security and human-approval constraints document.
- Hybrid deployment and operational constraints summary.
- MVP/pilot measurement specification and evaluation protocol.
- Phase 0 decision/risk/assumption log with unresolved items and owners.
- Phase 0 closure evidence and a Phase 1 handoff.

## 8. Acceptance criteria and exit gate

Phase 0 is complete only when all criteria below are evidenced:

- [ ] **Scenario approved:** a representative analyst scenario specifies user goals, system behavior, human decision points, inputs, outputs and at least one exception/uncertainty path.
- [ ] **MVP boundary approved:** inclusions, non-goals and expected MVP outputs are explicit and approved.
- [ ] **ADR disposition complete:** ADR-0001 through ADR-0005 each have an explicit status and rationale; approvals are recorded and the index is consistent.
- [ ] **Domain policies bounded:** process notation/versioning, knowledge confirmation, evidence policy and quality-rule ownership are decided or explicitly deferred with owner, impact and revisit trigger.
- [ ] **Data/security constraints documented:** data categories, project access boundaries, untrusted-document treatment, model data minimization and human-approval requirements are documented; specialist review needs are assigned.
- [ ] **Hybrid/operational constraints documented:** data placement, environment boundaries, secret handling, backup/recovery expectations and operational ownership assumptions are sufficiently clear for Phase 1 planning.
- [ ] **Measures approved:** MVP/pilot measures have definitions, collection methods, owners and an approved threshold or baseline-setting method.
- [ ] **Traceability complete:** each material decision links to its Issue/PR/ADR and records approver/date or explicit deferred status.
- [ ] **Handoff approved:** Phase 1 prerequisites and remaining risks are reviewed; a detailed Phase 1 plan is prepared separately and approved before Phase 1 implementation.
- [ ] **No premature implementation:** no Phase 1 implementation has begun before Phase 0 exit approval.

Evidence must come from merged PRs, approved decision records and documented stakeholder review—not from open PRs, draft text or an agent's assertion.

## 9. Validation and evidence strategy

- Review every deliverable for consistency with `AGENTS.md`, `docs/ROADMAP.md`, the domain baseline, C4 views and ADRs.
- Check all relative Markdown links and Issue/PR references.
- Verify ADR status consistency between each ADR and the index.
- For product/policy decisions, retain a decision record with options considered, chosen outcome, rationale, approver and date.
- For pilot measures, verify that each metric can actually be collected from the planned workflow without unnecessary sensitive-data capture.
- No application tests are expected in Phase 0 because this phase is documentation and decision alignment only. Do not report application tests as passed.
- Run Markdown/link checks if an available repository workflow or local tool exists; otherwise record the limitation in the relevant PR.

## 10. Risks, dependencies and mitigations

| Risk / dependency | Impact | Mitigation / response |
|---|---|---|
| No representative analyst/stakeholder input | MVP may solve the wrong problem | Identify interview/review participants before approving the scenario; record unavailable perspectives |
| ADRs accepted without understanding consequences | Expensive architectural rework | Review alternatives and guardrails; require explicit decision owner approval |
| Unclear data sensitivity or retention | Privacy/security exposure and rework in ingestion/storage | Involve data/security/legal owners; defer ingestion decisions if unresolved |
| Hybrid deployment interpreted too broadly | Unclear data boundaries and operational ownership | Define data/component placement and trust boundaries explicitly |
| Overly broad MVP | Delayed validation and implementation complexity | Select one representative journey and document non-goals |
| Arbitrary success thresholds | Misleading pilot outcome | Define measures first; establish baseline before committing numerical thresholds |
| Unclear human authority | Model suggestions may be treated as approved facts/actions | Specify approval roles and keep model output non-authoritative |
| Missing specialist reviewers | False confidence in security/legal decisions | Record specialist review as a prerequisite; do not claim certification |

## 11. Required human decisions and approval gates

The project owner/stakeholders must approve:
1. The primary analyst persona and representative MVP scenario.
2. MVP boundaries and explicit non-goals.
3. The disposition of ADRs and any material architecture decision.
4. Data/evidence retention, privacy, access and human-approval policies.
5. The hybrid deployment/data-boundary assumptions.
6. The MVP/pilot evaluation measures and go/no-go approach.
7. Phase 0 exit and authorization to prepare/start Phase 1.

Where legal, privacy, security, procurement or enterprise IT expertise is required, the project owner must identify the accountable reviewer. The agent must not substitute its own judgment for that approval.

## 12. Progress log

| Date | Update | Evidence |
|---|---|---|
| 2026-12-19 | Plan prepared; awaiting project-owner approval. Issues #14–#18 created. | PR containing this file; linked Issues |

Update this log and the workstream status table during each substantial Phase 0 session. Do not mark work complete until its evidence is linked.

## 13. Change control

- Keep `docs/ROADMAP.md` at phase/outcome level and this file at Phase 0 execution detail.
- Material changes to Phase 0 scope, exit criteria, dependencies or decision recommendations require project-owner approval and a focused PR.
- Keep Issues actionable and avoid duplicating this plan's full narrative in each Issue.
- Do not begin Phase 1 work until Phase 0 exit criteria are met, Phase 0 is formally closed and the Phase 1 plan is approved.

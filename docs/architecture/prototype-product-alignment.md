# Phase 0.5 — Analyst-centered prototype design (82.2)

Status: proposed for owner approval; not implemented. Evidence: [manual dry-run](../testing/w0.7-manual-dry-run.md), Issue #82. Preserve modular monolith, 42 Core / 4 Light / 10 Out; no BPMN or external AI dispatch without approval.

## Product hypothesis
An analyst can turn incomplete source material into a reviewable AS-IS, identify business problems and recommend improvements, optionally draft TO-BE. Conversation is the active coaching channel, not a wizard. Quality review is contextual, not a separate mandatory work stage.

## Journey and interaction
1. Establish purpose, trigger, outcome, scope and roles. Agent asks one prioritized question, proposes draft content, analyst confirms/corrects/defers.
2. Build ordered AS-IS activities with actor, action, decision/branch and explicit unknowns. Show a simple flow and editable activity list. No invented branches.
3. Identify business findings (problem, cause hypothesis, impact, linked steps and sources). Distinguish observed facts from hypotheses; unsupported claims visibly marked.
4. Recommend changes linked to findings; describe expected benefit, tradeoff and unknowns. No invented quantitative benefits.
5. Optionally propose TO-BE activities referencing recommendations and affected AS-IS steps. Analyst can defer TO-BE with rationale.
6. Review/export a draft summary and open questions. Formal completion remains subject to deterministic gate and human approval; saving a draft is always possible within existing authorization.

Navigation is non-linear; agent recommends next action based on gaps. On desktop, artifact navigation left, selected artifact center, persistent conversation right. Narrow viewport uses artifact/conversation tabs. Sources are selected by filename, version number and page; UUID hidden. Show source excerpt only if retrieved, exact version/checksum retained internally. Quality alerts appear next to affected artifact, with explanation and next action; no generic 422.

## Proposed logical artifact model

| Entity | Minimal fields | Relations |
|---|---|---|
| Analysis | purpose, trigger, outcome, scope, revision | owns all artifacts |
| Activity | id, label, role, order, next_ids, unknowns, status | AS-IS or TO-BE; same analysis |
| BusinessFinding | id, problem, cause hypothesis, impact, status, support status | activity_ids, source_refs |
| Recommendation | id, change, expected benefit, tradeoff, status | finding_ids |
| ToBeActivity | activity fields, change rationale | recommendation_ids, as_is_ids |
| SourceRef | document_id, version_id, page, checksum | immutable existing document reference |
| QualityFinding | existing quality finding plus artifact reference | separate from business finding; candidate/disposition |
| OpenQuestion | question, reason, status | optional artifact reference |

All editable artifacts have stable IDs, revision and analyst confirmation metadata; candidate, confirmed, rejected/deferred are distinct from source support. Analyst confirmation is not organizational approval. Cross-project links forbidden; stale writes rejected. Source support is not implied by mere attachment. Changed inputs invalidate affected quality assessments; do not silently delete prior decisions. Minimal storage proposal: versioned workflow snapshot, reuse existing optimistic version and operation IDs, no new persistence subsystem. Review snapshot migration and contract changes before coding.

```mermaid
flowchart TD
  A[AS-IS activity] --> F[Business finding]
  S[Source version and page] --> F
  F --> R[Recommendation]
  R --> T[Optional TO-BE activity]
  Q[Quality finding] -. checks .-> A
  Q -. checks .-> F
  Q -. checks .-> R
```

## UI wireframe

```text
+---------------------------------------------------------------+
| Analysis title | Draft saved | Open questions | Review draft   |
+------------+------------------------------+-------------------+
| Scope      | AS-IS                        | Agent conversation|
| AS-IS      | [Receive] -> [Verify]        | What happens when |
| Problems   |       -> [Approve]           | approval fails?   |
| Recommend. | Activity details / edit      | [Answer / Unknown]|
| TO-BE      | Related findings (2)         | Suggested action  |
| Sources    | Quality: missing role        | [Confirm / Refine]|
+------------+------------------------------+-------------------+
```

Finding view: problem, affected steps, cause/impact, named source links, support status, linked recommendations. Source selector lists approved ingested documents and versions only; no arbitrary upload. Recommendation view links back to findings. Quality notice distinguishes formal blocking rule from expert candidate and gives a next action. Keyboard focus, semantic labels, responsive tabs and explicit saved/error status required.

## Contract impact (proposal, not approved)
WEB-01/02/03/04/05/06/07: artifact-centered layout, editing, named source selection, contextual quality. API-01/04/05/06: typed artifact commands, list approved project sources/versions, version checks. AGT-01/02/03/05/06/07/11: non-linear coaching within allowed transitions, versioned artifacts, confirmation, contextual next action. QLT-01/03/04/05/07: artifact-scoped checks and evidence links, retain deterministic precedence. DOC-01/02/07: scoped source catalogue; reuse existing storage. AUTH and AI boundaries unchanged; no Out components. Exact DTOs, migration and rule changes require contract review; no silent expansion of component register.

## Acceptance proposal
- One synthetic scenario yields ordered AS-IS, at least one analyst-confirmed business finding linked to a step and source (or visibly unsupported), and one linked recommendation; optional TO-BE or explicit deferral.
- Candidate suggestions never silently become confirmed artifacts. Reject/correct/defer works; reload preserves confirmed revisions.
- Named source selection, exact provenance, cross-project denial, stale version rejection, malformed AI output, gate precedence and actionable errors verified.
- Quality findings do not masquerade as business problems; contextual next action is understandable.
- Risk-based unit/API/browser checks and repeat manual dry-run. No formal accessibility claim.
- Revised scenario and rubric approved separately; exactly three participants, existing measures retained unless explicitly revised. No W0.8 until readiness decision.

## Implementation sequence after approval
PR A: typed artifact model and versioned commands, tests. PR B: scoped source catalogue and links. PR C: workspace and coaching integration, contextual quality. PR D: synthetic end-to-end verification and revised evaluation protocol. No implementation authorized by this design alone.

## Decisions requested
Approve the artifact-centered layout, non-linear coaching, snapshot-based minimal persistence and optional TO-BE; or request revisions. Detailed contracts and rule catalogue remain follow-up design work. No new architecture decision assumed accepted.

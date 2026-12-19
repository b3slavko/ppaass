# C4 Level 3 — Quality Engine

**Status:** Proposed target design aligned with accepted ADR-0002  
**Container:** Quality Engine (QLT)  
**Related:** ADR-0001, ADR-0002, ADR-0005; [domain model](../../../domain/README.md)

## Purpose and boundary

Quality Engine is an active process-quality expert. It combines LLM-assisted discovery with deterministic mandatory-rule evaluation. It returns traceable findings and assessment outcomes; Agent Runtime owns workflow orchestration and blocking transitions. Quality Engine does not approve facts or replace analyst judgment.

## Component diagram

```plantuml
@startuml PAC_QualityEngine_L3
title Process Analysis Coach — Level 3: Quality Engine
left to right direction
skinparam componentStyle rectangle
skinparam packageStyle rectangle
skinparam shadowing false
rectangle "Agent Runtime" as agent
package "Quality Engine" {
 component "Quality Analysis Coordinator" as coordinator
 component "LLM Quality Analyst" as llm
 component "Finding Normalizer" as normalize
 component "Evidence Linker" as evidence
 component "Deterministic Rule Evaluator" as rules
 component "Rule Set Registry" as registry
 component "Assessment and Gate Resolver" as resolver
}
rectangle "AI Gateway" as ai
rectangle "Project Memory / Evidence APIs" as memory
database "PostgreSQL" as db
agent --> coordinator : assessment request
coordinator --> llm
coordinator --> rules
llm --> ai : typed quality-analysis task
llm --> memory : authorized context references
llm --> normalize : candidate findings
rules --> registry : versioned mandatory rules
rules --> evidence
normalize --> evidence
evidence --> memory : resolve evidence metadata
normalize --> resolver
rules --> resolver
resolver --> db : persist assessment / findings
resolver --> agent : findings + formal outcomes
@enduml
```

## Components

| ID | Component | Responsibility and owned concerns |
|---|---|---|
| QLT-01 | Quality Analysis Coordinator | Coordinates expert analysis and formal evaluation against a fixed process/evidence snapshot. |
| QLT-02 | LLM Quality Analyst | Identifies omissions, ambiguity, inconsistency, contradiction, risk, weak controls, unclear responsibility and improvement opportunities; asks focused questions and explains findings. |
| QLT-03 | Finding Normalizer | Validates and normalizes candidate findings into the shared finding contract, including category, severity, rationale, confidence and next action where applicable. |
| QLT-04 | Evidence Linker | Resolves and validates evidence references, source versions and locations; preserves provenance and authorization context. |
| QLT-05 | Deterministic Rule Evaluator | Evaluates versioned mandatory rules over normalized structured data and validated evidence; returns PASS/FAIL/NOT_APPLICABLE/INSUFFICIENT_EVIDENCE. |
| QLT-06 | Rule Set Registry | Provides immutable rule-set identities/versions and rule metadata used by assessments. |
| QLT-07 | Assessment and Gate Resolver | Combines findings and rule outcomes into a traceable assessment result without silently granting workflow authority. |

## Interfaces and dependencies

- Agent Runtime requests assessment and consumes immutable result references plus structured findings.
- QLT-02 calls AI Gateway using a typed task; it does not integrate with provider APIs directly.
- QLT-02 may consume authorized project/process context, but model-generated claims remain candidate findings.
- QLT-05 obtains a versioned rule set from QLT-06 and evaluates deterministic inputs.
- QLT-04 resolves evidence through authorized Project Memory/Document Service contracts.
- QLT-07 persists assessment and result records through the Quality persistence port and returns the result to Agent Runtime.
- QLT-07 reports whether a potential blocker was model-suggested, analyst-confirmed or caused by a formal mandatory-rule failure. The actual workflow transition remains owned by Agent Runtime.

## Data and trust boundaries

- Every assessment is bound to an immutable process version, normalized input/evidence snapshot and rule-set version.
- LLM findings must include traceable rationale and evidence references where available; confidence is not proof.
- A model-only potential blocker never blocks. It becomes blocking only after analyst confirmation or an independent mandatory-rule failure.
- Insufficient evidence is never treated as PASS.
- Analyst rejection of an LLM finding is auditable and cannot override a mandatory-rule failure.
- Record model, prompt and schema identity for expert analysis; record rule-set version for deterministic results.

## Key interaction flows

1. Receive an authorized assessment request for a fixed process version.
2. Resolve permitted context and evidence references.
3. Run expert LLM analysis and deterministic rule evaluation as distinct paths.
4. Normalize findings and validate evidence links.
5. Resolve assessment status, preserve both paths' provenance and persist the result.
6. Return findings and rule outcomes; Agent Runtime manages analyst checkpoints and workflow transitions.

## Open design points

- Rule expression format and rule-authoring governance remain open; rules must be versioned and reproducible.
- The exact combined assessment status vocabulary should be finalized with domain contracts.
- Evaluation datasets and quality metrics for LLM findings are to be designed before implementation.

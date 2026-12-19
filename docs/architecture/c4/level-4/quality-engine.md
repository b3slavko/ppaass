# C4 Level 4 — Quality Engine

**Status:** Proposed implementation-neutral design  
**L2 container:** Quality Engine (QLT)  
**L3 source:** [quality-engine.md](../level-3/quality-engine.md)  
**Catalogue:** [component catalogue](../component-catalogue.md)  
**Related decisions:** ADR-0001, ADR-0002, ADR-0005

## Design boundary

Quality Engine is an active process-quality expert combining LLM-assisted discovery and deterministic mandatory-rule evaluation. It returns traceable findings and assessment outcomes. Agent Runtime owns workflow sequencing and blocking transitions; analyst authority remains explicit. LLM findings are candidates, not facts.

## Logical module view

```mermaid
flowchart TB
  Coordinator[QLT-01 Quality Analysis Coordinator]
  Coordinator --> Analyst[QLT-02 LLM Quality Analyst]
  Analyst --> Normalize[QLT-03 Finding Normalizer]
  Coordinator --> Rules[QLT-05 Deterministic Rule Evaluator]
  Rules --> Registry[QLT-06 Rule Set Registry]
  Normalize --> Evidence[QLT-04 Evidence Linker]
  Rules --> Evidence
  Evidence --> Sources[Authorized Memory / Document APIs]
  Normalize --> Resolver[QLT-07 Assessment and Gate Resolver]
  Rules --> Resolver
  Resolver --> Store[(Quality persistence port)]
  Resolver --> Runtime[Agent Runtime]
  Analyst --> Gateway[AI Gateway]
```

## Component-level L4 designs

| L3 ID / component | Logical structure and contracts | Data, control flow and invariants |
|---|---|---|
| **QLT-01 Quality Analysis Coordinator** | Assessment request validator, snapshot binder, parallel-path coordinator and result assembler. Contract: authorized process/evidence snapshot + rule-set ref → assessment execution result. | Pins process version, normalized input/evidence snapshot and rule-set version before execution. Runs expert and deterministic paths independently, correlates both, and never grants workflow authority. |
| **QLT-02 LLM Quality Analyst** | Task-specific prompt/template selector, context request builder, AI Gateway client and candidate-finding decoder. Contract: bounded process context → candidate findings/questions/explanations. | Calls AI Gateway only. Searches for omissions, ambiguity, inconsistency, contradiction, risk, weak controls, unclear responsibility and improvement. Model/prompt/schema identity is retained; confidence is not proof and no finding becomes confirmed here. |
| **QLT-03 Finding Normalizer** | Candidate schema validator, category/severity mapper, duplicate/related-finding correlator and canonical finding mapper. Contract: raw candidate → normalized finding or validation rejection. | Requires description/category/rationale/evidence refs where available/confidence/next action as applicable. Preserves origin as LLM candidate; malformed or unsupported assertions are rejected or marked incomplete, never silently promoted. |
| **QLT-04 Evidence Linker** | Evidence-reference resolver, project/version scope validator and provenance annotator. Contract: reference + assessment context → validated reference status and source metadata. | Uses authorized Project Memory/Document Service contracts; pins exact source version/location. Missing, stale, unavailable or unauthorized evidence remains explicit; it is not fabricated or replaced by a newer version. |
| **QLT-05 Deterministic Rule Evaluator** | Rule interpreter, normalized-input adapter and rule-result builder. Contract: immutable rule set + normalized process/evidence facts → per-rule PASS/FAIL/NOT_APPLICABLE/INSUFFICIENT_EVIDENCE. | Pure/reproducible evaluation for identical normalized inputs and rule-set version. Insufficient evidence is never PASS. LLM output cannot alter rule inputs unless first validated through domain contracts. |
| **QLT-06 Rule Set Registry** | Rule-set identity/version resolver, immutable rule metadata reader and applicability selector. Contract: rule-set ref/context → immutable mandatory-rule definitions. | Returns versioned definitions and metadata. No in-place mutation of a published rule-set version; governance and expression format remain open. |
| **QLT-07 Assessment and Gate Resolver** | Assessment status composer, finding/rule provenance linker and persistence port adapter. Contract: normalized findings + formal outcomes → immutable assessment record/result reference. | Preserves independent LLM and deterministic paths. Model-only potential blocker never blocks; analyst-confirmed potential blocker or mandatory-rule FAIL may block through Runtime policy. Analyst rejection cannot override formal FAIL. Persists model/prompt/schema and rule-set identities. |

## Key interaction — two independent quality paths

```mermaid
sequenceDiagram
  participant C as QLT-01 Coordinator
  participant L as QLT-02 LLM Analyst
  participant R as QLT-05 Rule Evaluator
  participant N as QLT-03 Normalizer
  participant E as QLT-04 Evidence Linker
  participant G as QLT-07 Resolver
  C->>L: bounded context + model task
  C->>R: normalized snapshot + rule-set version
  L-->>N: candidate findings
  N->>E: validate evidence refs
  R->>E: resolve evidence inputs
  E-->>G: provenance-checked references
  N-->>G: normalized candidate findings
  R-->>G: deterministic rule outcomes
  G-->>C: immutable assessment result
```

## Data and trust boundaries

- Assessment records are bound to exact process/evidence and rule-set versions.
- A model-suggested blocker is distinct from an analyst-confirmed blocker and a formal mandatory-rule failure.
- Rejected LLM findings remain auditable; they do not erase formal rule failures.
- Assessment persistence is append-only/versioned; re-evaluation creates a new assessment.

## Deferred choices

Rule expression language, authoring/governance workflow, combined assessment vocabulary, LLM evaluation dataset/metrics, thresholds and concurrency strategy require explicit design before implementation.

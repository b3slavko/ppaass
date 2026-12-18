# ADR-0002: Deterministic Quality Engine separate from LLM reasoning

- **Status:** Proposed
- **Date:** 2026-12-18
- **Decision owners:** Project architecture stakeholders
- **Related:** Agent workflow, Quality Gates

## Context

Process Analysis Coach must assess whether process-analysis outputs meet explicit quality criteria. LLM responses are probabilistic and can vary across runs, prompts and model versions. Mandatory gates, required evidence and workflow blocking conditions need predictable behavior and an auditable explanation.

## Decision

Implement a deterministic **Quality Engine**. The LLM may identify candidate gaps, interpret unstructured input and explain results, but it must not be the authoritative evaluator of mandatory rules.

The Quality Engine should:

- evaluate versioned, explicit rules against structured project data;
- return machine-readable results, including pass/fail/not-applicable/insufficient-evidence states as appropriate;
- identify the rule, evidence and rationale behind each result;
- distinguish blocking criteria from warnings and recommendations;
- be independently unit-testable and reproducible;
- record the rule-set version used for each assessment.

The Agent Runtime consumes the assessment and controls the workflow transition.

## Alternatives considered

1. **LLM-only quality assessment** — rejected for mandatory gates because results are not sufficiently deterministic or reproducible.
2. **Rules-only analysis assistant** — rejected because rules alone cannot efficiently interpret natural-language evidence or coach an analyst.
3. **Hybrid evaluation** — selected: LLM for interpretation and candidate extraction; deterministic rules for authoritative gate evaluation.

## Consequences

### Positive

- Repeatable quality decisions.
- Clear audit trail and explainable gate outcomes.
- Rules can be tested without model calls.
- Model changes do not silently change mandatory gate semantics.

### Negative / risks

- Criteria must be translated into explicit, maintainable rules.
- Ambiguous evidence may require analyst clarification.
- Rule and data schemas need versioning.

## Guardrails

- Never treat an LLM-generated assertion as confirmed evidence without provenance and the required validation.
- Store assessment results with the evaluated process/project version and rule-set version.
- Make blocking reasons visible to the analyst.
- Allow a human-authorized override only through an explicit, audited process, if the product policy permits it.

## Revisit when

Quality criteria become too dynamic for the current rule representation. Even then, mandatory decisions must retain deterministic policy enforcement and auditability.

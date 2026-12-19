# ADR-0002: LLM-assisted Process Quality Expert with deterministic gates

- **Status:** Accepted
- **Date:** 2026-12-18
- **Approval:** Accepted by the project owner on 2026-12-19
- **Decision owners:** Project architecture stakeholders
- **Related:** Agent workflow, Quality Gates, ADR-0001

## Context

Process Analysis Coach must do more than verify whether process-analysis outputs meet a fixed checklist. It must actively help the analyst improve process quality by finding errors, inconsistencies, contradictions, omissions, risks and opportunities for improvement.

LLMs are well suited to interpreting natural-language evidence, reasoning across process elements, identifying less obvious issues and coaching the analyst. However, their outputs are probabilistic and may vary across runs, prompts and model versions. Mandatory quality criteria and workflow-blocking conditions therefore still need predictable, auditable enforcement.

The architecture must combine active expert analysis with formal, reproducible validation without treating an unverified model assertion as established fact.

## Decision

Implement a hybrid **Quality Engine** that acts as an active process-quality expert. It combines LLM-based expert analysis with a deterministic rules and policy evaluator.

### LLM-based expert analysis

The LLM capability within the Quality Engine actively:

- searches for process errors, omissions, ambiguities, inconsistencies and contradictions;
- identifies risks, weak controls, unclear responsibilities and potential improvement opportunities;
- reasons across related process elements and available evidence;
- asks the analyst targeted questions to clarify or validate findings;
- explains findings, their supporting evidence and rationale;
- proposes corrective actions and improvement recommendations.

Each finding must be structured and traceable. It should include, as applicable, a description, category, severity, rationale, supporting evidence references, confidence, and a proposed next action. Model-generated assertions remain candidate findings until validated; they are not automatically confirmed process facts.

### Deterministic rules and formal gates

The deterministic evaluator:

- evaluates versioned, explicit mandatory rules against structured project data and validated evidence;
- returns machine-readable outcomes, including pass/fail/not-applicable/insufficient-evidence as appropriate;
- identifies the rule, evidence and rationale behind each result;
- distinguishes blocking criteria from warnings and recommendations;
- is independently testable and reproducible;
- records the rule-set version used for each assessment.

An unmet mandatory rule may block a workflow transition without a separate analyst confirmation. Insufficient evidence must never be treated as a pass.

### Blocking policy for expert findings

The LLM may label a finding as a **potential blocker**, but that label alone does not block the workflow.

A finding becomes a workflow blocker only when either:

1. the analyst explicitly confirms the finding as blocking; or
2. a deterministic mandatory rule is not satisfied.

The analyst may reject an LLM finding or its proposed blocking classification, with a rationale recorded where relevant. Rejecting an LLM finding does not override an independently failing mandatory rule. Confirmed findings should be tracked until resolved and then reassessed.

### Runtime orchestration

The Agent Runtime consumes both expert findings and deterministic assessment results, presents them to the analyst, manages clarification and confirmation, and controls workflow transitions according to the blocking policy.

## Alternatives considered

1. **Deterministic rules-only engine** — rejected as insufficient for expert process analysis, cross-element reasoning and coaching.
2. **LLM-only quality assessment** — rejected for mandatory gates because model outputs are not sufficiently deterministic or reproducible.
3. **Hybrid expert analysis and deterministic gates** — selected. LLM-based analysis actively discovers and explains quality issues; deterministic rules enforce mandatory criteria; analyst confirmation governs whether an LLM-identified potential blocker becomes blocking.

## Consequences

### Positive

- Quality assessment becomes proactive and improvement-oriented, not merely checklist-driven.
- LLM reasoning can identify nuanced issues that are difficult to encode as static rules.
- Mandatory criteria retain repeatable and auditable enforcement.
- The analyst remains in control of model-identified blocking findings.
- Findings can drive a focused dialogue and actionable improvement work.

### Negative / risks

- LLM findings can be false positives, false negatives or inconsistently classified.
- Analyst confirmation adds interaction and may slow progression.
- Evidence provenance, finding lifecycle and confirmation decisions need explicit data contracts and audit history.
- Prompt/model changes may affect expert findings and should be traceable.
- Deterministic rules and LLM analysis require clear responsibility boundaries and coordinated evaluation.

## Guardrails

- Never treat an LLM-generated assertion as confirmed evidence without provenance and the required analyst validation.
- A potential-blocker label from the LLM alone must not block a workflow transition.
- Record analyst confirmation or rejection of potential blockers, including rationale where relevant.
- A human rejection of an LLM finding must not bypass a failing mandatory rule.
- Store assessments with the evaluated process/project version; record the rule-set version and relevant model/prompt identity for traceability.
- Make blocking reasons, supporting evidence and required next actions visible to the analyst.
- Do not provide an informal manual override for failed mandatory rules in the MVP; the analyst must address the evidence or process gap and rerun the assessment.

## Revisit when

Revisit this decision if pilot evidence shows that the expert-analysis workflow creates unacceptable false-positive/false-negative rates, analyst confirmation becomes a bottleneck, or mandatory criteria cannot be represented and evaluated reliably with the current deterministic policy mechanism.

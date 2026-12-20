# Documentation

This directory is the documentation home for Process Analysis Coach.

## Current structure

```text
docs/
├── README.md
├── ROADMAP.md
├── phase-plans/
│   ├── README.md
│   ├── phase-0-plan.md
│   └── phase-0.5-plan.md
├── domain/
│   └── README.md
├── testing/
│   └── agent-collaboration-e2e.md
├── evaluation/
│   ├── mvp-pilot-evaluation-specification.md
│   └── phase-0.5-session-assessment-template.md
├── security/
│   ├── data-inventory-classification-trust-boundaries.md
│   ├── evidence-source-retention-deletion-policy.md
│   ├── authorization-audit-untrusted-content-controls.md
│   └── w03-owner-decision-and-specialist-review-register.md
├── ux/
│   ├── README.md
│   └── wireframes/
│       └── mvp-analyst-journey.html
└── architecture/
    ├── README.md
    ├── agent-collaboration-execution.md
    ├── c4/
    │   ├── README.md
    │   ├── component-catalogue.md
    │   └── level-3/
    │       ├── web-application.md
    │       ├── backend-api.md
    │       ├── authorization-project-policy.md
    │       ├── agent-runtime.md
    │       ├── quality-engine.md
    │       ├── ai-gateway.md
    │       ├── document-service.md
    │       └── background-worker.md
    └── decisions/
        ├── README.md
        ├── ADR-0001-modular-monolith.md
        ├── ADR-0002-deterministic-quality-engine.md
        ├── ADR-0003-structured-project-memory.md
        ├── ADR-0004-postgresql-and-vector-retrieval.md
        └── ADR-0005-central-ai-gateway.md
```

This tree reflects the documentation files currently tracked in the repository. Planned documentation areas are intentionally not listed as existing files. Git does not track empty directories; add a README or the first real document when a section is introduced rather than creating placeholders.

## Documentation rules

- All project documentation is maintained in Markdown files.
- Embed diagrams in the relevant Markdown document using fenced code blocks.
- Prefer Mermaid when it expresses the diagram clearly; use PlantUML when its notation or ecosystem is materially better suited.
- Treat embedded diagram source and ADRs as version-controlled source artifacts.
- Record material architecture changes as ADRs.
- Label assumptions and proposed capabilities; do not present them as implemented facts.
- Keep indexes and relative links synchronized with files actually present in the repository.

## Engineering process

The [PPAASS Prototype Engineering Standard](development/engineering-standard.md) defines pragmatic TDD, risk-based test coverage, mandatory CI checks for pull requests, and artifact-first Continuous Delivery. It was approved by the project owner on 2026-12-20 and is mandatory for Phase 0.5 prototype work.

## Current baseline

- The [Project Roadmap](ROADMAP.md) defines proposed delivery phases and exit criteria. It is a planning baseline, not a dated commitment or a statement of implemented functionality.
- The [Phase Plans register](phase-plans/README.md) indexes canonical phase plans. The [Phase 0 Plan](phase-plans/phase-0-plan.md) is retained as the completed design-baseline execution record; the [Phase 0.5 Plan](phase-plans/phase-0.5-plan.md) is a separate proposed prototype-and-validation plan pending explicit approval.
- The [Phase 0.5 Plan](phase-plans/phase-0.5-plan.md) specifies prototype development, the approved component register and the proposed three-session validation gate. The component register approval does not approve the whole plan or authorize implementation, recruitment or external data processing.
- The [MVP and Pilot Evaluation Specification](evaluation/mvp-pilot-evaluation-specification.md) defines proposed operational measures, baseline/target-setting, the Phase 0.5 session protocol and Go/Iterate/Stop decision inputs. The [Phase 0.5 Session Assessment Template](evaluation/phase-0.5-session-assessment-template.md) provides a per-session observation form and a three-session synthesis. Both are working evaluation artifacts for project-owner review; no pilot is authorized and no numerical target is approved by these documents.
- The [Domain Model and Application Contracts](domain/README.md) define the initial technology-neutral MVP domain baseline. The [data inventory, classification assumptions and trust-boundary matrix](security/data-inventory-classification-trust-boundaries.md), [evidence source, retention and deletion policy](security/evidence-source-retention-deletion-policy.md), [authorization, audit and untrusted-content controls](security/authorization-audit-untrusted-content-controls.md), and [W0.3 owner decision and specialist review register](security/w03-owner-decision-and-specialist-review-register.md) record the W0.3 security/data-handling baseline, proposed lifecycle controls, owner roles, revisit triggers and unresolved compliance questions. These are design artifacts, not implemented behavior.
- The [Architecture overview](architecture/README.md) describes the target architecture, including the [C4 diagrams](architecture/c4/README.md), [Level 3 component catalogue](architecture/c4/component-catalogue.md), eight Level 3 views, eight Level 4 views and five [accepted Architecture Decision Records](architecture/decisions/README.md). The [Agent Collaboration and Execution Architecture](architecture/agent-collaboration-execution.md) defines the agent-turn, prompt, tool, context, coaching and completion protocols. The [E2E acceptance suite](testing/agent-collaboration-e2e.md) specifies product-level verification; both are design/test specifications, not implemented behavior. The [component contract standard](architecture/contracts/component-contract-standard.md), [56-component contract plan](architecture/contracts/component-contract-plan.md) and B0–B9 contract records cover all 56 L4 components. The project owner accepted the delivered contract documentation set as design artifacts; this does not imply implementation.

These documents describe a proposed target architecture, domain baseline and delivery plan, not an implemented or deployed system. The status of each architectural decision is authoritative in its ADR.

- [Constrained PDF document and evidence pipeline](development/pdf-document-pipeline.md)
- [Bounded analyst-agent workflow](development/agent-workflow.md)\n- [Analyst workspace prototype](development/analyst-workspace.md)

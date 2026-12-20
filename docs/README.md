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
    │   ├── level-3/
    │   │   ├── web-application.md
    │   │   ├── backend-api.md
    │   │   ├── authorization-project-policy.md
    │   │   ├── agent-runtime.md
    │   │   ├── quality-engine.md
    │   │   ├── ai-gateway.md
    │   │   ├── document-service.md
    │   │   └── background-worker.md
    │   └── level-4/
    │       └── ...
    └── decisions/
        ├── README.md
        ├── ADR-0001-modular-monolith.md
        ├── ADR-0002-deterministic-quality-engine.md
        ├── ADR-0003-structured-project-memory.md
        ├── ADR-0004-postgresql-and-vector-retrieval.md
        └── ADR-0005-central-ai-gateway.md
```

This tree is a high-level index, not an exhaustive listing of every contract and implementation document. Git does not track empty directories; add a README or the first real document when a section is introduced rather than creating placeholders.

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
- The [Phase Plans register](phase-plans/README.md) indexes canonical phase plans. The [Phase 0 Plan](phase-plans/phase-0-plan.md) is retained as the completed design-baseline execution record; the [Phase 0.5 Plan](phase-plans/phase-0.5-plan.md) is the approved prototype-and-validation plan.
- The [Phase 0.5 Plan](phase-plans/phase-0.5-plan.md) specifies prototype development, the approved component register and the exactly-three-session validation gate. Its approval does not authorize real/confidential data handling or external AI dispatch, nor does it satisfy the remaining data/security/provider prerequisites.
- The [MVP and Pilot Evaluation Specification](evaluation/mvp-pilot-evaluation-specification.md) defines operational measures, the Phase 0.5 session protocol and Go/Iterate/Stop decision inputs. The [Phase 0.5 Session Assessment Template](evaluation/phase-0.5-session-assessment-template.md) provides per-session observations and a three-session synthesis. No pilot is authorized and no empirical evidence has been collected.
- The [Domain Model and Application Contracts](domain/README.md) define the initial technology-neutral MVP domain baseline. Security documents record data classification, evidence lifecycle, authorization and unresolved specialist approvals. These are design artifacts, not proof of implemented security/compliance behavior.
- The [Architecture overview](architecture/README.md) describes the target architecture, C4 views, component catalogue, component contracts and accepted ADRs. Architecture documents are not proof that every component is implemented.
- The [Constrained PDF document and evidence pipeline](development/pdf-document-pipeline.md), [Bounded analyst-agent workflow](development/agent-workflow.md), and [Analyst workspace prototype](development/analyst-workspace.md) describe the implemented W0.7 slices and their limits.
- The [W0.7.6 Technical Verification and Dry-Run Report](development/w0.7-technical-verification.md) records CI evidence and integration gaps. Its current recommendation is **not ready for W0.8**; Issue #64 remains open pending end-to-end integration, PostgreSQL/browser verification and a documented dry run.

These documents distinguish approved design, implemented prototype behavior and outstanding readiness gates. None implies production readiness, compliance, security certification or accessibility conformance.

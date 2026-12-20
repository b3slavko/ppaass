# Documentation

This directory is the documentation home for Process Analysis Coach.

## Current structure

```text
docs/
├── README.md
├── ROADMAP.md
├── phase-plans/
├── domain/
├── testing/
│   ├── agent-collaboration-e2e.md
│   └── w0.7-integration-verification.md
├── development/
├── evaluation/
├── security/
├── ux/
└── architecture/
```

This is a navigational summary, not an exhaustive generated file tree.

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
- The [Domain Model and Application Contracts](domain/README.md) define the initial technology-neutral MVP domain baseline. The security documents record the W0.3 design baseline, proposed lifecycle controls, owner roles, revisit triggers and unresolved compliance questions. These are design artifacts, not implemented behavior.
- The [Architecture overview](architecture/README.md) describes the target architecture, including the C4 catalogue, eight Level 3 views, eight Level 4 views and five accepted ADRs. The [Agent Collaboration and Execution Architecture](architecture/agent-collaboration-execution.md) defines the agent-turn, prompt, tool, context, coaching and completion protocols. The [component contract standard](architecture/contracts/component-contract-standard.md), 56-component contract plan and B0–B9 contract records cover all 56 L4 components. These are architecture/design artifacts, not implementation claims.
- The [W0.7 integration and technical verification report](testing/w0.7-integration-verification.md) records the current automated CI evidence, the 56-component prototype disposition, residual verification gaps and a reproducible PostgreSQL/browser dry-run procedure. Unchecked steps are explicitly not claimed as passed.

The status of each architectural decision is authoritative in its ADR.

- [Constrained PDF document and evidence pipeline](development/pdf-document-pipeline.md)
- [Bounded analyst-agent workflow](development/agent-workflow.md)
- [Analyst workspace prototype](development/analyst-workspace.md)

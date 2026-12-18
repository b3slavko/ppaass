# Documentation

This directory is the documentation home for Process Analysis Coach.

## Structure

```text
docs/
├── README.md
├── product/
│   ├── vision.md
│   ├── requirements.md
│   └── glossary.md
├── architecture/
│   ├── README.md
│   ├── principles.md
│   ├── c4/
│   │   └── README.md       # C4 Levels 1–3, embedded PlantUML
│   ├── decisions/
│   │   └── ADR-0001-modular-monolith.md
│   └── deployment/
│       └── README.md
├── analysis/
│   ├── process-model/
│   ├── quality-gates/
│   └── agent-workflow/
├── testing/
│   ├── strategy.md
│   └── test-catalog.md
├── operations/
│   ├── security.md
│   ├── observability.md
│   └── runbooks/
└── templates/
    ├── adr-template.md
    └── process-analysis-template.md
```

Git does not track empty directories. Add a README or the first real document when a section is introduced; do not create placeholder files solely to preserve folders.

## Documentation rules

- All project documentation is maintained in Markdown files.
- Embed diagrams in the relevant Markdown document using fenced code blocks.
- Prefer Mermaid when it expresses the diagram clearly; use PlantUML when its notation or ecosystem is materially better suited.
- Treat embedded diagram source and ADRs as version-controlled source artifacts.
- Record material architecture changes as ADRs.
- Label assumptions and proposed capabilities; do not present them as implemented facts.
- Prefer concise documents with an owner, status, and last-reviewed date where useful.

## Current baseline

The initial architecture baseline is in [Architecture](architecture/README.md):
- C4 Level 1 — system context.
- C4 Level 2 — containers.
- C4 Level 3 — agent runtime components.
- Architecture decisions and principles are maintained alongside the diagrams.

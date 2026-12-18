# Documentation

This directory is the documentation home for Process Analysis Coach.

## Current structure

```text
docs/
├── README.md
└── architecture/
    ├── README.md
    ├── c4/
    │   ├── README.md
    │   ├── level-1-context.puml
    │   ├── level-2-containers.puml
    │   └── level-3-agent-runtime.puml
    └── decisions/
        ├── README.md
        ├── ADR-0001-modular-monolith.md
        ├── ADR-0002-deterministic-quality-engine.md
        ├── ADR-0003-structured-project-memory.md
        ├── ADR-0004-postgresql-and-vector-retrieval.md
        └── ADR-0005-central-ai-gateway.md
```

This tree reflects files currently tracked in the repository. Planned documentation areas are intentionally not listed as existing files.

Git does not track empty directories. Add a README or the first real document when a section is introduced; do not create placeholder files solely to preserve folders.

## Documentation rules

- Keep documentation close to the concepts and implementation it describes.
- Treat architecture diagrams and ADRs as version-controlled source artifacts.
- Record material architecture changes as ADRs.
- Label assumptions and proposed capabilities; do not present them as implemented facts.
- Prefer concise documents with an owner, status, and last-reviewed date where useful.
- Keep indexes and links synchronized with files actually present in the repository.

## Current baseline

The current documented baseline is the [Architecture overview](architecture/README.md), containing:

- C4 Level 1 — system context.
- C4 Level 2 — containers.
- C4 Level 3 — Agent Runtime components.
- Five proposed Architecture Decision Records (ADRs).

These documents describe a proposed target architecture, not an implemented or deployed system. ADR status is authoritative in each ADR and in the [ADR index](architecture/decisions/README.md).

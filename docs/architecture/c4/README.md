# C4 diagrams

Diagrams are maintained as PlantUML source so they can be reviewed and versioned with code.

## Levels

- [Level 1 — System Context](level-1-context.puml): Process Analysis Coach, its users and external systems.
- [Level 2 — Containers](level-2-containers.puml): the major runtime applications, services and data stores.
- [Level 3 — Agent Runtime](level-3-agent-runtime.puml): internal components and control flow of the agent workflow runtime.

## Rendering

The diagrams use the C4-PlantUML standard library. A PlantUML renderer with access to the C4-PlantUML includes is required.

Example using the PlantUML command-line renderer:

```bash
plantuml docs/architecture/c4/*.puml
```

Keep Level 1 technology-agnostic. Put implementation technologies and runtime responsibilities in Level 2 or the deployment view.

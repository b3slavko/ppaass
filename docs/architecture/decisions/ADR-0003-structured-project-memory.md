# ADR-0003: Structured, traceable project memory

- **Status:** Proposed
- **Date:** 2026-12-18
- **Decision owners:** Project architecture stakeholders
- **Related:** Knowledge management, Agent Runtime

## Context

The agent needs to retain process knowledge across sessions. Conversation history is useful interaction context, but it is not a reliable system of record: facts may be repeated, corrected, contradicted or generated as hypotheses. Vector similarity can retrieve relevant passages but cannot establish whether a statement is true or approved.

## Decision

Maintain **structured Project Memory** as the authoritative record of process-analysis knowledge. Store knowledge items with provenance and lifecycle metadata.

A knowledge item should support, at minimum:

- content and type (fact, assumption, hypothesis, decision, question, etc.);
- status such as CONFIRMED, ASSUMED, HYPOTHESIS, DISPUTED, REJECTED or UNKNOWN;
- source reference and source type;
- author / origin (analyst, SME, document, system, model suggestion);
- created and updated timestamps;
- confidence where meaningful;
- validation / confirmation metadata;
- project and process version association.

Keep three distinct memory concerns:

1. **Operational Memory** — current workflow state, pending question, active step and execution context.
2. **Project Memory** — durable, versioned process knowledge and decisions.
3. **Semantic Retrieval** — optional embeddings and indexes to find potentially relevant content.

Conversation history remains an interaction log, not the source of truth. Semantic retrieval returns candidates that must be resolved against authoritative records and their statuses.

## Alternatives considered

1. **Conversation history as memory** — rejected because it is difficult to validate, version and query reliably.
2. **Vector database as the source of truth** — rejected because similarity is not a validity or approval mechanism.
3. **Structured records plus optional vector retrieval** — selected.

## Consequences

### Positive

- Facts can be traced to evidence and owners.
- Contradictions and uncertainty are explicit.
- Knowledge can be versioned and audited.
- Retrieval can improve without weakening data governance.

### Negative / risks

- Requires explicit knowledge schemas and lifecycle rules.
- Analysts may need to confirm or resolve extracted items.
- Provenance quality depends on disciplined ingestion and updates.

## Guardrails

- Preserve source references for extracted claims.
- Do not silently overwrite conflicting knowledge; represent the conflict and request resolution.
- Do not promote model-generated hypotheses to confirmed facts automatically.
- Scope all memory reads and writes by project authorization.
- Record changes to important knowledge items.

## Revisit when

The knowledge lifecycle, retention policy or collaboration model requires additional statuses, approval stages or temporal/versioning semantics.

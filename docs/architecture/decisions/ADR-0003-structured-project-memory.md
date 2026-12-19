# ADR-0003: Structured, traceable project memory

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision owner:** Project owner
- **Approval:** Explicitly approved by the project owner on 2026-12-19, following revision.
- **Related:** Knowledge management, Agent Runtime, ADR-0001, ADR-0002

## Context

The agent needs to retain process knowledge across sessions. Conversation history is useful interaction context, but it is not a reliable system of record: facts may be repeated, corrected, contradicted or generated as hypotheses. Vector similarity can retrieve relevant passages but cannot establish whether a statement is true or approved.

The MVP has one in-app analyst per analysis. The analyst is the primary user, supplies and consolidates the information (including information gathered offline from process owners or SMEs), and makes all decisions in the application. External process owners and SMEs are information sources in the MVP, not separate in-app approvers.

## Decision

Maintain **structured Project Memory** as the authoritative record of process-analysis knowledge. Store knowledge items with provenance, lifecycle metadata and version history.

A knowledge item should support, at minimum:

- content and type (fact, assumption, hypothesis, decision, question, etc.);
- status such as CONFIRMED, ASSUMED, HYPOTHESIS, DISPUTED, REJECTED or UNKNOWN;
- source reference and source type;
- author / origin (analyst, SME, document, system, model suggestion);
- created and updated timestamps;
- confidence where meaningful;
- validation / confirmation metadata;
- project and process version association;
- links to prior and superseding versions.

Keep three distinct memory concerns:

1. **Operational Memory** — current workflow state, pending question, active step and execution context.
2. **Project Memory** — durable, versioned process knowledge and decisions.
3. **Semantic Retrieval** — optional embeddings and indexes to find potentially relevant content.

Conversation history remains an interaction log, not the source of truth. Semantic retrieval returns candidates that must be resolved against authoritative records and their statuses.

## Knowledge lifecycle

Use a controlled lifecycle for newly extracted or changed knowledge:

1. **EXTRACT** — capture a candidate statement and its source location.
2. **CLASSIFY** — identify its type, proposed status, origin and confidence where meaningful.
3. **VALIDATE** — check schema, provenance, duplicates, freshness and conflicts with existing project knowledge.
4. **CONFIRM** — obtain the analyst's explicit confirmation or rejection in the MVP.
5. **PERSIST** — write the accepted version and its audit event to Project Memory.

The LLM may extract and classify candidates, but it cannot independently confirm them or change their authoritative status. In the MVP, the analyst is the sole in-app authority who confirms, rejects or resolves project knowledge. Information attributed to an SME or process owner remains sourced information until the analyst confirms it in the application.

The lifecycle must preserve uncertainty. Do not force every item through an identical approval path, and retain explicit states such as ASSUMED, HYPOTHESIS, DISPUTED and UNKNOWN when confirmation or resolution is not available.

## Memory quality management

The LLM actively assists with the quality of Project Memory. It should inspect existing and newly proposed knowledge to identify:

- contradictions and incompatible statements;
- potentially stale or superseded information;
- duplicates and near-duplicates;
- missing provenance or weak evidence links;
- gaps, ambiguity and incomplete knowledge;
- inconsistencies between related process elements or versions.

For each finding, the agent should explain the concern, link the affected knowledge items and sources, indicate confidence and propose a next action (for example, ask the analyst, request evidence, confirm current validity or mark an item as superseded).

These findings are recommendations, not authoritative changes. The LLM must not resolve disputes, silently overwrite records, delete history, promote a hypothesis to a confirmed fact or change an item's status without the analyst's explicit decision. Formal validation rules may flag structurally invalid or incomplete records, but they do not establish the truth of process claims.

## Versioning and audit history

Project Memory must preserve the history of knowledge, not merely its latest state.

- Changes to a knowledge item create a new version or an auditable state transition; they do not silently overwrite the prior content.
- Retain the original source references and the rationale/actor for corrections, confirmations, rejections and superseding decisions.
- Make the current version easy to retrieve while keeping prior versions available for audit and comparison.
- Represent conflicting claims explicitly until the analyst resolves them.
- Record analyst decisions and material LLM findings as audit events, distinguishing model suggestions from human decisions.

## Alternatives considered

1. **Conversation history as memory** — rejected because it is difficult to validate, version and query reliably.
2. **Vector database as the source of truth** — rejected because similarity is not a validity or approval mechanism.
3. **Structured records plus optional vector retrieval** — selected.

## Consequences

### Positive

- Facts can be traced to evidence and their origin.
- Contradictions, uncertainty and knowledge gaps are explicit.
- Knowledge changes are versioned and auditable.
- The LLM can proactively improve memory quality without becoming its authority.
- Retrieval can improve without weakening data governance.

### Negative / risks

- Requires explicit knowledge schemas, versioning and lifecycle rules.
- Analysts need to review and resolve relevant memory-quality findings.
- Provenance quality depends on disciplined ingestion and updates.
- Historical records increase storage and require retention policy decisions.

## Guardrails

- Preserve source references for extracted claims, including document version and page/section or message reference where available.
- Do not silently overwrite conflicting knowledge; represent the conflict and request analyst resolution.
- Do not promote model-generated hypotheses to confirmed facts automatically.
- Do not allow the LLM to resolve disputes or mutate authoritative status without an explicit analyst decision.
- Scope all memory reads and writes by project authorization.
- Record changes, confirmations, rejections and superseding versions as audit events.
- Keep the original evidence reference even when a knowledge item is corrected or superseded.
- Distinguish model-generated suggestions from analyst-confirmed knowledge in storage and presentation.

## Revisit when

Revisit this decision when the product introduces multiple in-app analysts or delegated approval roles, or when retention, regulatory requirements or temporal/versioning semantics require additional lifecycle controls.

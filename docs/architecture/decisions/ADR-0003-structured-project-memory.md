# ADR-0003: Structured, traceable project memory

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision owner:** Project owner
- **Approval:** Original decision approved on 2026-12-19. On 2026-12-27 the project owner approved risk-based knowledge autonomy (B) for MVP and a future configurable full knowledge autonomy profile (C). Detailed policy and implementation remain subject to review.
- **Related:** Knowledge management, Agent Runtime, ADR-0001, ADR-0002

## Context

The agent needs to retain process knowledge across sessions. Conversation history is useful interaction context, but it is not a reliable system of record: facts may be repeated, corrected, contradicted or generated as hypotheses. Vector similarity can retrieve relevant passages but cannot establish whether a statement is true or approved.

The MVP has one in-app analyst per analysis. The analyst is the primary user, supplies and consolidates the information (including information gathered offline from process owners or SMEs), and retains authority over business decisions and exceptions reserved for human judgment. External process owners and SMEs are information sources in the MVP, not separate in-app approvers.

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
4. **EVALUATE POLICY** — a deterministic, versioned policy evaluates permitted operations, evidence, uncertainty, impact and conflicts. Route to automatic operational admission, deferred/batch review or explicit human decision.
5. **PERSIST** — write the candidate or permitted version/disposition and its audit event to Project Memory; retain uncertainty and distinguish policy admission from human confirmation.

The LLM may extract, classify and propose changes, but cannot independently authorize them. A deterministic Knowledge Policy Engine may permit auditable operational admission and non-destructive maintenance; this does not assert truth or human/organizational approval. In the MVP the analyst remains the sole in-app human authority. Unambiguous analyst confirmation in conversation may be recorded without a duplicate click when bound to the exact claim and revision. Information attributed to an SME or process owner retains that provenance and does not imply organizational approval.

The lifecycle must preserve uncertainty. Do not force every item through an identical approval path, and retain explicit states such as ASSUMED, HYPOTHESIS, DISPUTED and UNKNOWN when confirmation or resolution is not available.

## Knowledge autonomy profiles (owner decision, 2026-12-27)

- **B — Risk-based autonomy (MVP default).** Automatically admit source-supported low-risk knowledge for permitted operational uses, consolidate duplicates while retaining provenance, and defer or group non-urgent reviews. Escalate material conflicts, insufficient evidence for mandatory gates, high-impact claims and decisions reserved for humans. Do not equate admission with human confirmation.
- **C — Full knowledge autonomy (future configurable profile).** Maximize automated knowledge maintenance and evidence-backed reconciliation, using the same domain model, commands and policy interface as B. The future configuration switch changes permitted operations and escalation thresholds, not the persistence model or audit guarantees. C is not enabled or implemented by this decision; its detailed rules and activation criteria require approval.
- Keep knowledge type, source support, verification, disposition/authorization, risk, freshness/conflict and permitted use separate. Model confidence alone cannot authorize a transition. Preserve stable IDs, revision history, provenance and policy version; allow authorized correction/reversal. Reassess dependent artifacts on material revisions.
- Use one versioned policy mechanism, default B, with explicitly configured profile and fail-closed behavior for invalid or unknown profiles. A profile change must be traceable; it must not retroactively label earlier knowledge as human-confirmed or silently broaden existing approvals.
- Mandatory quality gates (ADR-0002), project authorization, human-reserved business decisions and evidence requirements remain independent of profile. External AI dispatch and data approvals are unchanged.

Detailed operation/authority matrix, risk classification, configuration contract, UX, test criteria and rollout sequencing are follow-up design work; this ADR records the approved direction, not implementation completion.

## Memory quality management

The LLM actively assists with the quality of Project Memory. It should inspect existing and newly proposed knowledge to identify:

- contradictions and incompatible statements;
- potentially stale or superseded information;
- duplicates and near-duplicates;
- missing provenance or weak evidence links;
- gaps, ambiguity and incomplete knowledge;
- inconsistencies between related process elements or versions.

For each finding, the agent should explain the concern, link the affected knowledge items and sources, indicate confidence and propose a next action (for example, ask the analyst, request evidence, confirm current validity or mark an item as superseded).

These findings are recommendations, not authoritative changes. The LLM proposes; the policy engine authorizes permitted operations or routes exceptions to the analyst. No silent overwrite, deletion of history or promotion of unsupported hypotheses to facts. Formal validation rules may flag structurally invalid or incomplete records, but do not establish the truth of process claims.

## Versioning and audit history

Project Memory must preserve the history of knowledge, not merely its latest state.

- Changes to a knowledge item create a new version or an auditable state transition; they do not silently overwrite the prior content.
- Retain the original source references and the rationale/actor for corrections, confirmations, rejections and superseding decisions.
- Make the current version easy to retrieve while keeping prior versions available for audit and comparison.
- Represent conflicting claims explicitly until resolved by an authorized human decision or, in a future profile C, by a permitted evidence-backed and auditable resolution.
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
- Do not silently overwrite conflicting knowledge; represent conflicts and route them according to policy, escalating unresolved or material exceptions.
- Do not promote model-generated hypotheses to confirmed facts automatically.
- Do not allow the LLM to authorize its own proposals. Require a recorded policy decision or authorized human decision for every state transition.
- Scope all memory reads and writes by project authorization.
- Record changes, confirmations, rejections and superseding versions as audit events.
- Keep the original evidence reference even when a knowledge item is corrected or superseded.
- Distinguish model-generated suggestions from analyst-confirmed knowledge in storage and presentation.

## Revisit when

Revisit this decision before enabling profile C, introducing multiple in-app analysts or delegated approval roles, or when retention, regulatory requirements or temporal/versioning semantics require additional lifecycle controls.

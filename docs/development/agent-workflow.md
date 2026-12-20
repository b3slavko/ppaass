# Bounded Agent Workflow — Prototype

- **Tracking:** [Issue #61](https://github.com/b3slavko/ppaass/issues/61)
- **Status:** Prototype implementation; not production-ready.
- **Components:** AGT-01/02/03/05/06/07/08/09/10/11. AGT-04/12/13 remain Out.

## Runtime boundary

The prototype implements one synchronous, project-scoped analysis workflow for one analyst. Workflow state and operation outcomes are stored in PostgreSQL. The state version is checked on every response; stale writes fail with HTTP 409. Workflow state contains checkpoint references and analyst decisions, not authoritative process, evidence, quality or project-memory records.

The initial workflow asks the analyst to define process scope. A deterministic offline task adapter returns candidate follow-up questions. Those suggestions are explicitly marked untrusted and cannot become confirmed facts. A second analyst checkpoint is required before a response can be promoted to a confirmed workflow fact. Rejection returns the workflow to analyst input.

## Security and tool execution

A static tool registry exposes only explicitly registered handlers. The tool policy guard checks trusted analyst/project context and requires a bound analyst checkpoint for descriptors that need one. Model output cannot register a tool or supply executable code, URLs or handler names. The bounded scenario does not currently dispatch external side-effecting tools; the registry/guard contract is tested independently.

The current header-based context resolver is a local synthetic adapter, not production authentication or enterprise authorization. Every route verifies the resolved project against the path project. Workflow reads and writes are project-scoped and analyst responses are restricted to the analyst recorded on the workflow.

## Persistence and retry semantics

The workflow snapshot and optimistic state version are stored in agent_workflows. The agent_workflow_operations table stores operation IDs, canonical request fingerprints and accepted outcomes. Reuse of an operation ID with different input is a conflict. Workflow writes use a conditional update on the expected state version; a stale writer cannot overwrite a newer snapshot. A request whose commit outcome is unknown must be reconciled by workflow and operation identity; do not blindly repeat a non-idempotent action.

The current implementation is synchronous and in-process. It does not introduce background workers, scheduled recovery, event publication, project-wide memory, or durable external tool side effects. These correspond to excluded AGT components or later work.

## AI boundary

The task port is provider-neutral. This issue uses a deterministic fake adapter only; no external model provider is invoked. Returned suggestions carry provider/model/prompt/schema provenance and remain candidate content. Issue #62 will integrate the Quality Engine and AI Gateway boundary. Automated tests must remain offline and use deterministic fixtures.

## Validation and limitations

Automated tests cover the analyst checkpoint lifecycle, untrusted candidate handling, project/analyst isolation, stale-version concurrency, operation ID conflicts, allowlisted tool execution and checkpoint requirements. PostgreSQL migration execution and API end-to-end testing must be verified by CI/integration environment; the implementation is not a production identity, audit, retention or recovery solution.

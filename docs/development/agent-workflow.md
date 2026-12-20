# Bounded Agent Workflow — Prototype

- **Tracking:** [Issue #61](https://github.com/b3slavko/ppaass/issues/61)
- **Status:** Prototype implementation; not production-ready.
- **Components:** AGT-01/02/03/05/06/07/08/09/10/11. AGT-04/12/13 remain Out.

## Runtime boundary

The prototype implements one synchronous, project-scoped analysis workflow for one analyst. PostgreSQL stores the current workflow snapshot, state version and operation outcomes. Each write checks the expected version; stale writes return HTTP 409. Workflow state contains checkpoint references and analyst decisions, not authoritative process, evidence, quality or project-memory records.

The initial checkpoint asks the analyst to define process scope. A bounded context builder accepts only same-project source projections with exact source versions and enforces segment/character limits. The provider-neutral task port currently uses a deterministic offline adapter. Candidate follow-up questions carry provider/model/prompt/schema provenance and remain explicitly untrusted. A second analyst checkpoint is required before a response can be promoted to a confirmed workflow fact. Rejection returns the workflow to analyst input.

## Quality gate

Completion is a separate command after analyst-confirmed scope. The quality-gate coordinator distinguishes deterministic mandatory-rule outcomes from model candidate findings and analyst dispositions. Mandatory FAIL, INSUFFICIENT_EVIDENCE, and analyst-confirmed blockers prevent completion. An unconfirmed LLM candidate alone does not block. An empty mandatory-outcome set is insufficient evidence, not a pass.

Until Issue #62 connects the real Quality Engine, the default assessment adapter fails closed with INSUFFICIENT_EVIDENCE. Therefore the current prototype cannot complete a workflow using the default runtime configuration. Tests inject a deterministic passing assessment only to exercise the permitted transition; this is not evidence that the actual Quality Engine has passed.

## Security and tool execution

A static tool registry exposes only explicitly registered handlers. The tool policy guard checks trusted analyst/project context and requires an approved analyst checkpoint for descriptors that need one. Model output cannot register a tool or supply executable code, URLs or handler names. The bounded scenario does not currently dispatch external side-effecting tools; registry/guard contracts are tested independently.

The current header-based context resolver is a local synthetic adapter, not production authentication or enterprise authorization. Every route verifies the resolved project against the path project. Workflow reads and writes are project-scoped and analyst responses are restricted to the analyst recorded on the workflow.

## Persistence and retry semantics

The agent_workflows table stores the current snapshot and optimistic state version. The agent_workflow_operations table stores operation IDs, canonical request fingerprints and accepted outcomes. Reuse of an operation ID with different input is a conflict; replay of the same accepted operation returns the current workflow state without repeating the transition. A conditional update on the expected state version prevents a stale writer from overwriting a newer snapshot.

A request whose commit outcome is unknown must be reconciled by workflow and operation identity; do not blindly repeat a non-idempotent action. Errors are explicit: missing/out-of-scope workflows return not-found, stale versions or reused operation IDs with different payloads return conflict, and policy/gate denials return unprocessable-entity responses.

## AI and exclusions

The task port is provider-neutral. This issue uses a deterministic fake adapter only; no external model provider is invoked. Automated tests use deterministic fixtures. Issue #62 will connect the Quality Engine and OpenAI Gateway boundary.

The implementation is synchronous and in-process. It does not introduce background workers, scheduled recovery, event publication, project-wide memory, or durable external tool side effects. AGT-04/12/13 remain excluded. The implementation is not a production identity, authorization, audit, retention or recovery solution.

## Validation and limitations

Automated tests cover the analyst checkpoint lifecycle, untrusted candidate handling, project/analyst isolation, stale-version concurrency, operation ID replay/conflict, allowlisted tool execution, checkpoint requirements, fail-closed quality gates and context scoping. CI verifies lint, tests, OpenAPI drift, generated TypeScript API types and frontend build. PostgreSQL migration execution and live browser E2E are not claimed unless separately evidenced.

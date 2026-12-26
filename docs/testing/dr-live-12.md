# DR-LIVE-12 — automated synthetic LIVE regression

Scope: Issue #82, 82.4.1b / PR #101. The test implementation and its mocked CI validation are distinct from the actual authorized 82.4.2 LIVE execution. Do not dispatch during CI. Manual dry-runs remain unlimited numerically; authorization and data rules still apply.

## Operator instructions

From the repository root, install locked dependencies, start the local Compose PostgreSQL database and apply Alembic migrations using the normal local setup. Stop any previous automated test process. Set the root .env (do not commit it): local environment, LIVE mode, explicit LIVE authorization, synthetic data classification, OpenAI endpoint, local task model configuration, and a valid key. For manual sessions use the existing start-local.ps1 launcher (automated mode explicitly disabled).

For the currently authorized synthetic run only:

```powershell
uv run --locked python scripts/run_automated_live.py --live --max-calls 12 --output dr-live-12-trace.json
```

Choose the next run's positive limit at invocation time according to its authorization. A new run or a higher limit requires the applicable approval; do not restart a failed run to evade its limit. The launcher generates a unique run identifier, prepares a dedicated synthetic PDF corpus, checks all task models and starts one backend on localhost:8765, without reload or restart. The inner runner requires the matching run identifier, configured task models and an unused budget; it cannot run against a manual backend. The budget counts attempted provider dispatches across coach, extractor and quality, including failed calls. Redirects are disabled and transport uncertainty stops further dispatch. No automatic retry. A process restart invalidates this run; never reset or reuse its budget. The configured maximum is not a token or cost limit.

## Scenario and evidence

- Four opening proposals, approve a two-day rule, reject its five-day replacement, local register summary (no provider call).
- Four distinct dense-note facts within the extractor's four-card contract; coverage records matched card identifiers and requires one independent card per fact.
- Exact synthetic PDF page and checksum, confirmed AS-IS, revised and source-reviewed finding, revised recommendation, explicit TO-BE deferral.
- Deliberately missing outcome blocks completion, corrected and confirmed outcome invalidates the first assessment. Fresh quality review must permit completion.
- If the provider produces the narrowly identified synthetic missing-outcome blocker, explicitly confirm it, verify carry-forward and blocking, then resolve only after the actual correction and a fresh review. Other blockers stop the test for human inspection; no blanket dismissal. If no such candidate is generated, report PASS_WITH_DEVIATION and require separate evidence of live explicit resolution. CI covers both controlled variants.
- Each provider response must identify its request and configured/returned model; extraction must succeed, quality context must not omit artifacts, final export preserves provider metadata and usage, where available.

Expected path: eight coaching/extraction requests and two quality requests, ten total; the approved ceiling remains 12. A lower per-run limit may intentionally stop execution. The JSON trace records checks, initial configuration, final budget, conversation, workflow, deviations and readiness recommendation. On failure inspect saved state via read-only reconciliation; never retry an uncertain paid request. An incomplete or failed trace is not readiness evidence. PASS means functional synthetic success, not participant approval. PASS_WITH_DEVIATION is not full readiness evidence. Store the local trace outside version control and review before sharing. Real/confidential data and participant sessions remain out of scope.

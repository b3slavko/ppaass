# DR-LIVE-12 — automated synthetic LIVE regression

Scope: Issue #82, 82.4.1b / PR #101. The test implementation and its mocked CI validation are distinct from the actual authorized 82.4.2 LIVE execution. Do not dispatch during CI. Manual dry-runs remain unlimited numerically; authorization and data rules still apply.

## Operator instructions

From the repository root, install locked dependencies, start the local Compose PostgreSQL database and apply Alembic migrations using the normal local setup. Stop any previous automated test process. Set the root .env (do not commit it): local environment, LIVE mode, explicit LIVE authorization, synthetic data classification, OpenAI endpoint, local task model configuration, and a valid key. For manual sessions use the existing start-local.ps1 launcher (automated mode explicitly disabled).

Historical command for DR-LIVE-12 (already consumed; do not rerun without new authorization):

```powershell
uv run --locked python scripts/run_automated_live.py --live --max-calls 30 --output dr-live-12-trace.json
```

Choose the next run's positive limit at invocation time according to its authorization. A new run or a higher limit requires the applicable approval; do not restart a failed run to evade its limit. The launcher generates a unique run identifier, prepares a dedicated synthetic PDF corpus, checks all task models and starts one backend on localhost:8765, without reload or restart. The inner runner requires the matching run identifier, configured task models and an unused budget; it cannot run against a manual backend. The budget counts attempted provider dispatches across coach, extractor and quality, including failed calls. Redirects are disabled and transport uncertainty stops further dispatch. No automatic retry. A process restart invalidates this run; never reset or reuse its budget. The configured maximum is not a token or cost limit.

## Scenario and evidence

- Four opening proposals, approve a two-day rule, reject its five-day replacement, local register summary (no provider call).
- Four distinct dense-note facts within the extractor's four-card contract; coverage records matched card identifiers and requires one independent card per fact.
- Exact synthetic PDF page and checksum, confirmed AS-IS, revised and source-reviewed finding, revised recommendation, explicit TO-BE deferral.
- Deliberately missing outcome blocks completion, corrected and confirmed outcome invalidates the first assessment. Fresh quality review must permit completion.
- If the provider produces the narrowly identified synthetic missing-outcome blocker, explicitly confirm it, verify carry-forward and blocking, then resolve only after the actual correction and a fresh review. Other blockers stop the test for human inspection; no blanket dismissal. If no such candidate is generated, report PASS_WITH_DEVIATION and require separate evidence of live explicit resolution. CI covers both controlled variants.
- Each provider response must identify its request and configured/returned model; extraction must succeed, quality context must not omit artifacts, final export preserves provider metadata and usage, where available.

Expected path: eight coaching/extraction requests and two quality requests, ten total; the revised approved ceiling is 30 (owner authorization, 2026-12-26). A lower per-run limit may intentionally stop execution. The JSON trace records checks, initial configuration, final budget, conversation, workflow, deviations and readiness recommendation. On failure inspect saved state via read-only reconciliation; never retry an uncertain paid request. An incomplete or failed trace is not readiness evidence. PASS means functional synthetic success, not participant approval. PASS_WITH_DEVIATION is not full readiness evidence. Store the local trace outside version control and review before sharing. Real/confidential data and participant sessions remain out of scope.

## Windows/WSL setup troubleshooting

If native Windows Docker is unavailable, the interactive launcher uses the selected or default WSL distro. The Windows path is passed directly to `wsl.exe --cd` and Linux Docker is invoked with `--exec`, avoiding shell interpretation of backslashes. In Windows PowerShell at the repository root, verify `wsl.exe --cd (Get-Location).Path --exec pwd` (add `-d <distro>` before `--cd` if using `PPAASS_WSL_DISTRO`). Check `wsl.exe --exec docker info` in that distro if the Docker probe fails. A successful WSL launch still requires PostgreSQL to be reachable from Windows at localhost:5432. The Windows CI regression uses a native executable stub to verify the exact arguments and error handling; it does not start WSL or Docker. Confirm the real setup locally before DR-LIVE-12.

## DR-LIVE-12 result and independent routing remediation

First execution failed after five of 30 attempts: the coach recognized a two-day/five-day conflict but the extractor was not dispatched. Owner accepted variant B under #82: every ordinary successful LIVE coach response now triggers one independent extraction, including advice-only messages (a valid empty list is success). Local register summaries still use zero requests. The trace records each turn's routing, advisory coach flag, extraction outcome and proposal count; skipped extraction is distinct from partial or failed extraction. The full fixed scenario still expects ten attempts. The original run consumed five; do not rerun without explicit authorization, and do not reset the aggregate ceiling. Preserve the original trace; use a distinct filename for any authorized retest.

## DR-LIVE-13 result and controlled classification correction

DR-LIVE-13 consumed two of its 25 authorized attempts, four opening statements extracted, one wrong area (PROCESS/NEED). Aggregate used: 7/30. No further run authorized yet. Under owner-approved variant C the runner records technical execution/reconciliation separately from opening content coverage and classification; all four independently recognized statements and safe source/proposal state must pass before any approval. The oracle is deliberately conservative and fixture-specific: reviewed complete statement variants, not generic keyword matching or a semantic model. Unrecognized paraphrases stop for review. The only approved correction is the opening business need's PROCESS/NEED to ANALYSIS/NEED through explicit new-destination approval, preserving text/status, the original model card and the decision event. Report `OPENING_NEED_AREA_CORRECTED`, original classification score and correction linkage; any correction or missing AI blocker yields PASS_WITH_DEVIATION / ITERATE, not PASS. Unexpected category/area, missing, duplicate, unsupported, unsafe or conflicting opening content stops before approval. Technical/provider/provenance, budget, PDF, conflict and quality gate checks remain mandatory. No extra API calls. DR-LIVE-14 requires new owner authorization within the remaining 23 attempts and a distinct trace filename.

## DR-LIVE-14 and next full E2E retest (owner selected A)

DR-LIVE-14 passed opening classification, conflict/rejection, dense note, PDF and artifact checks but failed at the first quality response validation (9 attempts, aggregate 16/30). The rejected response was not retained, so the exact invalid field is unknown. PR #105 introduces strict quality schema and diagnostic metadata, capability preflight, safe failure behavior and mock-transport regression. The owner selected a new full end-to-end run rather than resuming or isolating quality. Expected path remains 10 attempts; remaining aggregate allowance 14, no new LIVE authorization yet. DR-LIVE-15 requires explicit authorization, positive local preflight and a new output file. Preserve DR-LIVE-14 as FAIL; no restart or automatic retry. A successful synthetic test is not permission for participant sessions.

## DR-LIVE-15 remediation

PR #106 aligns the three TRIAL response schemas with local length/range/card-count constraints for explicitly supported base model profiles. Local checks remain necessary for whitespace, valid Unicode, source membership and human decisions. Extractor traces include counts and fixed safe index/field/reason diagnostics, never the rejected payload. The DR-LIVE-15 rejected raw card was not captured; offline empty-impact simulation reproduces the observed partial behavior but is not proof of the original field. Two observed equivalent statements are accepted by the synthetic oracle; unknown content still stops. No extra API requests or automatic repair. A new complete LIVE run needs explicit owner authorization within remaining 12 attempts.

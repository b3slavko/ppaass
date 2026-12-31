# Analyst workspace prototype

The React workspace is a single-analyst prototype client for the bounded agent workflow.

See also the [separate owner rehearsals for v1 LIVE and V4 MOCK](owner-trial/README.md).

## Local development

1. Start the backend from the repository root using the existing FastAPI development command and local database configuration.
2. Start the frontend:

   ```bash
   cd frontend
   npm ci
   npm run dev
   ```

3. Open the Vite URL printed in the terminal. The Vite development server proxies `/api` and `/health` to `http://127.0.0.1:8000`.

Optional Vite variables:
- `VITE_ANALYST_ID`: local analyst context; defaults to `analyst-local`.
- `VITE_PROJECT_ID`: project context; defaults to `project-local`.

These values support the prototype's local context adapter only. They are not authentication credentials or a production identity mechanism.

## Workspace behaviour

- Conversation submits the currently pending workflow checkpoint using the workflow state version and an idempotency operation ID.
- Process shows analyst-confirmed facts. Editing a fact uses the version-aware process-fact endpoint; prior text is retained in revision history.
- Quality separates unverified agent suggestions from analyst-confirmed facts and the deterministic workflow gate.
- Evidence displays source/version/location metadata when references are present. The current API slice does not retrieve or render PDF page content.
- A network failure after a write is reported as an unknown outcome. Refresh the workflow before retrying.

Use synthetic/test information only. Live external AI processing and real/confidential data approvals remain governed by the project security and provider restrictions.

## Verification

`npm test` exercises workspace state selection, error classification, accessible native control wiring and critical action wiring. It is not a browser E2E suite or a formal accessibility audit; browser E2E is run separately in CI with Chromium, migrated disposable PostgreSQL, a synthetic PDF corpus and mock AI. `npm run test:e2e` runs the browser scenario against the local API and Vite server (see the browser job for fixture setup). Manual dry-run remains separate. No formal accessibility conformance is claimed.

## Windows VS Code dry-run

Start Docker Desktop or Docker Engine in WSL, install Git, uv and Node 22, then open the repository in VS Code. Run Terminal > Run Task > PPAASS: Start local dry-run. The task prepares a dedicated synthetic corpus, migrates the local database and starts both servers. Open http://127.0.0.1:5173. Import approved.pdf using the existing ingest API; the task does not change the original approved corpus. Stop the task with Ctrl+C; stop PostgreSQL separately with docker compose stop. Do not run against real data or an existing server on ports 8000/5173. Windows execution requires manual verification.

The launcher prefers a working Windows Docker CLI, otherwise uses Docker Compose inside the default WSL distribution. Set `$env:PPAASS_WSL_DISTRO = 'Ubuntu'` before launching VS Code from that shell to select another distribution. WSL Docker must already be running and accessible without sudo, with Compose v2 and localhost port forwarding. Stop PostgreSQL using the same Docker environment (for WSL, run `docker compose stop` from the repository directory inside that distribution). Both Windows and WSL launch paths require local verification.

## Live AI (authorized synthetic dry-run only)

The VS Code task reads the repository root `.env` through backend settings. For first use in PowerShell, run the following from the repository root.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
code .env
```

Keep mock for offline work. For authorized synthetic LIVE work set the following values and replace the placeholder locally. Never paste the key into chat, frontend settings, tasks or source control. Inherited environment variables take precedence. Restart VS Code from a clean environment if old overrides persist.

```dotenv
PPAASS_AI_MODE=live
PPAASS_AI_LIVE_AUTHORIZED=true
PPAASS_AI_DATA_CLASS=synthetic
PPAASS_AI_MODEL=gpt-4.1-mini
PPAASS_OPENAI_API_KEY=replace-locally
```

Optional PPAASS_AI_COACH_MODEL and PPAASS_AI_EXTRACTOR_MODEL independently override the default. Each LIVE turn may incur two charges. Run **PPAASS: Start local dry-run** and open http://127.0.0.1:5173/coach. The local preflight checks configuration without sending requests. It uses the Compose database on localhost port 5432 and the dedicated corpus and storage paths. The PowerShell task requests RemoteSigned for its own process. Organizational execution policies still apply. The task runs npm.cmd ci on first start, changed lockfile or missing Vite executable. Uvicorn reloads Python and Markdown changes under backend/app. Restart the task after changes to .env or dependencies. Avoid reloading during a paid request.

## 82.3.5 • Conversation trial and manual export (#82)

Open `/` (primary workspace) or `/coach` (alias) in a local test environment. `/legacy` is retained only for regression. Use a fresh browser profile per analyst, one thread per trial and synthetic data only. The local project and analyst headers are prototype context, not production authentication. Do not expose this service publicly. No real participant sessions or LIVE dispatch are authorized by this change.

1. Check the mode before starting. MOCK uses a deterministic Polish script and no provider. LIVE uses PAC 2.0 for the conversation trial. The local configuration check does not verify provider credentials or billing.
2. Start a trial. Describe a synthetic task, review a suggestion and enter a reason. Ask a follow-up, reload and verify that the response and decision remain available. Ratings assess advice and never confirm business facts.
3. Choose **Pobierz ślad JSON**, then **Przygotuj JSON** and **Pobierz plik**. Check workflow ID, version, timestamps, model, prompt and schema versions, outcomes, context, replies and review history. Order decisions by state_version. Compare the next turn's context to the earlier review. The context includes prior successful exchanges and their latest ratings at that point. The existing 12,000-character limit rejects oversized input without truncation. Export before starting a new trial.
4. Store the export with restricted test materials only. It contains full text. Never commit it, paste credentials or use personal data. Starting another trial replaces the browser pointer only. Project snapshots and operation records retain prior content. Use a disposable database and dispose of the trial dataset and exports under the approved retention policy.

The browser stores only the current workflow ID for this view. The authorized GET conversation endpoint exports the current saved state. Model failures record a code and attempted context without the raw provider body. Check state before retrying an uncertain outcome. Transport failures before persistence, stale requests, validation errors and unsent drafts are not committed turns. The export excludes the system prompt text, provider headers and secrets from configuration. Analyst-entered text is not anonymized automatically.

The legacy process view remains separate. The v2 workspace now includes bounded artifact proposals, contextual quality and explicit completion (82.3.5). The earlier conversation-only trials remain historical evidence, not verification of the full workflow.

### DR-MOCK-01 export retest

DR-MOCK-01 closed with owner acceptance. Steps 1–5 passed. Step 6 passed with a managed-browser limitation. A valid two-turn JSON export (state version 4) was found in the cloud download folder despite empty download history. Managed Chromium denied the native save picker (NotAllowedError). The prototype retains standard download, preview and manual copy. Recheck download location and file contents in the target browser during the synthetic live trial.

### DR-LIVE-02 • owner retest completed

DR-LIVE-01 recorded seven successful calls but only two distinct replies. The owner approved a separate conversation contract for #82. The backend combines the [PAC 2.0 methodology](../../backend/app/agent/pac-2.0.md) with display-only instructions in [trial_coach.py](../../backend/app/agent/trial_coach.py). Bump the prompt version when either changes. Each request includes the full methodology, increasing input token use. The 12,000-character limit applies to history, serialized feedback and the current message. See DR-LIVE-03 for overflow behavior. Export before starting a fresh trial.

Start a new synthetic trial with the same model. Repeat the seven inputs about a network cross-connect complaint, proposed steps, technician inspection, stakeholders, next action, summary and meeting agenda. After the third reply mark REVISE with a request for progress. Check for a brief plan, materials and stakeholder validation, proposed sponsor approval, concrete next step, accurate summary and timed agenda with decisions. Record any repeated questions or invented facts. Check the exported prompt and schema versions (pac-2.0-trial-v1 and trial-reply-v2), review history and unmodified Markdown. A successful transport result alone cannot pass this trial.

### DR-LIVE-03 • continuing the original trial

DR-LIVE-02 owner feedback was positive. The five successful exchanges serialized to 12,147 characters before the next request. The owner selected option B. Reopen the same workflow in the same browser and origin. Do not start a new trial. Ask for the KPI figures, their verification status, unresolved exceptions and the next step. Check that the response distinguishes unknown rules from approved exclusions. Add a correction and ask for an updated scope. Reload and export. Verify that every original turn and review is present and the new turns show the context actually assembled. No new provider or extra summarization call is needed.

Within 12,000 characters, successful history and current message pass through unchanged. On overflow the application reserves 2,400 characters for older exchanges and keeps the longest recent suffix of complete exchanges fitting the remainder. A very large last exchange may also require summarization. The current message is always complete (maximum 4,000 characters). The UI labels affected turns. The export keeps the full conversation alongside each turn's bounded context.

The local extractive summary uses original text on every rebuild. It prioritizes latest review decisions, the initial need, numeric and scope-related lines, then other excerpts. Long lines may have a marked gap. The ranking includes Polish keywords. Expect omissions, especially in long threads. Verify against original messages before accepting scope or facts. Older exports remain readable. This feature does not introduce structured project memory or raise the input limit.

### DR-LIVE-04 • draft-first behavior and analyst memory

Use the same synthetic workflow. In **Ustalenia analityka** choose **Dodaj ustalenie**, a topic and either **Decyzja** or **Do wyjaśnienia**. Save before sending a message. The entry is local to this workflow and will be included in subsequent LIVE requests. One entry per topic, up to 500 characters each. Use **Edytuj** to replace or withdraw it. Export retains all revisions. Existing workflows start with no pinned decisions. Reviewing a reply does not automatically change the register.

Repeat the disputed deadline example. Mark the conflict open, then explicitly record the chosen duration. Exclude risk management from the agenda. Ask for the invitation and a 60-minute agenda. Check that the first reply contains usable drafts, with placeholders for unknowns. Introduce a conflicting duration in an unverified note. Check that the coach flags it without silently changing dates. Reload, verify the register and export the trace. Check memory_events, trial-decisions-v1 and pac-2.0-trial-v2. The model still drafts text only. Exact reuse of prior documents remains a separate product-versioning requirement.

### DR-LIVE-05 • synthetic owner trial pending

Continue DR-LIVE-04. The first 34 turns will not gain retroactive suggestions. Verify the 12-week decision in the sidebar. Ask how an unconfirmed suggestion of six weeks affects the plan. Then explicitly confirm six weeks in chat. Check the original value, source quote, proposed replacement and possible impact. Reload before approval. The prior entry must remain active. Edit the wording and approve the replacement, then request a 60-minute agenda and check all dates, Tuesday status and risk exclusions. Introduce a new topic, for example a two-business-day response deadline, and reject a subsequent change. Confirm the current decision and inspect proposals and memory_events in the JSON trace. Editing, approving and rejecting require no provider calls. Use the same synthetic-only restrictions as before.

MOCK supports the deterministic fixture `Ustalam: Termin i harmonogram = 12 tygodni`. LIVE uses natural language. Recognition is model-dependent. A missing suggestion can be recorded through **Dodaj ustalenie** and **+ Własny temat**. Use **Edytuj** to change the proposed text. Reject and record manually to select another topic. Proposal approval is distinct from rating the answer or obtaining sponsor sign-off.

### DR-LIVE-05 retest after invalid provider output

The original attempts in turns 35 and 37 failed without a detailed reason. A simulated quote mismatch reproduced the old failure but cannot establish its historical cause. Reopen the same trial after upgrading. On the last failed turn choose **Wstaw do ponowienia**, verify the editable text and deliberately send once. After a new server error, use **Sprawdź stan** to reconcile the saved attempt before retrying. Never paste the error message as the analyst request. A manual resend in LIVE can incur a new charge.

Check for pac-2.0-trial-v4 and trial-reply-v4 in the new turn. A valid reply with omitted cards displays a warning. Verify that only accepted proposals update the sidebar. Inspect warnings (INVALID_SOURCE_QUOTE, DUPLICATE_TOPIC, INVALID_PROPOSAL_SCHEMA), diagnostic (INVALID_JSON, INVALID_REPLY, REPLY_TOO_LONG, INVALID_ENVELOPE, INVALID_USAGE, INCOMPLETE_RESPONSE) and invocation. Older records lack these fields. No raw rejected body or API key should appear. Verify the deadline change, new response-time rule, rejection and schedule consistency in the original scenario.

### DR-LIVE-06 • separate registers and business status

Use synthetic data and a new trial for a clean comparison. In an existing trial review “Do klasyfikacji” first. Re-enter ambiguous old records in the correct register and withdraw the old copies. A mistaken proposal can be rejected and entered manually under the right area and topic.

1. Record a six-week analysis deadline and Tuesday status meetings. Check “Organizacja analizy”.
2. Send five separate process statements covering response time (two working days), email channel, complaint recipient, KPI pause and KPI restart. Check the source, area and status of each card before saving. Keep one as “Wymaga potwierdzenia”.
3. Approve a change of recipient. Reject a change to five working days. Check the two-day entry survives.
4. Save the same topic name in both areas manually. Edit and withdraw one. Verify the other survives reload.
5. Ask PAC for a summary by area and status. Compare the sidebar with the latest trial-decisions-v2 segment and proposal resolutions in the manual JSON export. Check pac-2.0-trial-v5 and trial-reply-v5. Record omitted cards, synonyms creating duplicate topics, and any confusion of pending claims with decisions.

### DR-LIVE-07 • proposal correction and linking

Use a fresh synthetic trial. Check pac-2.0-trial-v6 and trial-reply-v6.

1. Record a six-week analysis deadline. Confirm the card is in “Organizacja analizy”.
2. Record a two-working-day complaint response limit. Verify “Analizowany proces”, the source message and a factual rule separate from suggested actions. Correct “Obszar zapisu” and “Nazwa ustalenia” if necessary. Save as a declaration.
3. Change the same limit to five days using a synonym. Record whether PAC found the existing entry unaided. If needed, use “Powiązanie z ustaleniem” to select it. Check the old value before approval.
4. Reject a third change. Reload and request a summary by area. Check one active response rule, unchanged analysis deadline and no new summary cards.
5. Export JSON. Verify the two accepted events share entry_id, the rejection has no memory event and trial-decisions-v3 contains only current values. Retain the trace for review.

### DR-LIVE-08 • separate coach and extractor

1. Before starting a new trial, export DR-LIVE-07. To repair the old synthetic trial, first add the two-day limit manually under PROCESS, then use **Historia ustaleń** and restore version 3 of Business Context. Verify both entries.
2. Start a fresh trial. Repeat the two DR-LIVE-07 messages. Expect separate cards for the need, channel, KPI issue and analysis deadline, followed by a process rule. Record corrections and compare with a different process to check generalization.
3. Save a new rule without selecting a target. To change one, explicitly select **Aktualizuj** in the destination list and inspect both values. Cancel once, verify the old value, then confirm **Zastąp istniejące**. Restore an earlier version and reload.
4. Ask for a summary. Expect no new facts. Export JSON and compare coach and extractor invocations, category, model_target_id, match, selected_target_id and restored_from. A partial response may contain a usable coach reply. Check the trace before manually retrying.

### DR-LIVE-09 • summaries from the register

“Stan zapisanej wiedzy” shows active entries by area and a status tally. Sending “Podsumuj stan” in chat saves a snapshot of that same view. These reads use the stored register. Composite requests containing other tasks go through PAC. PAC interpretations can still contain errors in prose. The server verifies any structured references against the current entry ID, status and text.

The fixed regression scenario can run unattended against a prepared localhost backend in LIVE mode using default local IDs. The runner sends three synthetic messages and a local summary, failing at the first incorrect result. It can incur up to six paid calls. It creates a separate workflow and writes a JSON trace after the workflow is created. Use a new output path and store it with restricted test material.

```powershell
uv run --locked python scripts/run_live_trial.py --live --output "$env:TEMP/ppaass-dr-live-09.json"
```

The runner checks field classifications, automatic matching and the resulting register. Review the saved coach replies for the quality of advice and generated materials.

### DR-LIVE-10 • advice after rejection

Seed the active two-day rule and related synthetic entries. Ask about a five-day change, reject its card, and ask for KPI guidance and a draft email. Verify both interpretive turns leave the active register unchanged and create no cards. A reply citing the unchanged active entry includes a notice from the register when the analyst rejected a proposal based on that entry version. The notice is separate from the draft and the draft remains subject to review.

The synthetic LIVE trial exercised a proposal, a local summary, KPI guidance and two email drafts in one workflow. It used five provider calls. Both drafts left the register unchanged. The final draft identified the five-day proposal as rejected and reported the active two-day limit as requiring confirmation.

### DR-LIVE-11 • dense notes and unavailable stakeholder meetings

Synthetic follow-up used three provider calls. PAC suggested reviewing correspondence and timestamps when a supplier meeting was unavailable. The extractor included the proposed KPI change. Four cards did not cover both timing constraints in the source note. Check card coverage against the note and add missing entries separately. The source message remains available in the trace.

Fresh traces distinguish the four-card limit from invalid card format. A timeout or transport failure adds a safe diagnostic and elapsed time. The provider may have processed the call. A retry is a separate analyst action.

### A05 • PAC business finding with a PDF source

In a synthetic trial, add the AS-IS step “Ewidencja sieci” in the sidebar. Import the approved synthetic KPI PDF through the existing corpus ingest endpoint. Enter the problem observed at this step and select **Poproś o propozycję ustalenia biznesowego**. This explicitly requests extraction even if the coach classified the message as a request for advice. The extractor gets a bounded list of active step labels and references. PDF contents remain in the page preview and are excluded from model input.

On the problem card, open **Przygotuj szkic ze źródłem**. Review or edit the draft text, select the step, then choose the PDF, version and page from the catalogue. Preview the page if needed. **Zapisz szkic ze źródłem** records the finding and source together. Confirming the finding requires a separate action. Use the resulting conversation link to reopen the finding, its exact PDF page and revision history after reload.

The first slice supports one step and one approved PDF page per new finding. The backend checks the selected revision, the proposal state, the approved manifest and project ownership. It rejects stale references before saving. Existing knowledge approvals continue to use the trial register.

### Recommendation from a confirmed finding

Confirm a business finding after reviewing its source. In **Rekomendacje**, choose **Dodaj rekomendację**, select the finding and describe the proposed change, expected benefit and implementation conditions. Saving creates a draft. Confirm the recommendation separately.

The saved recommendation links to the finding. Follow that link to the current AS-IS step and the exact source version and page. Editing the finding creates a new revision and sends a confirmed recommendation back to review. After reviewing the source and confirming the new finding revision, review and confirm the recommendation separately. Its earlier confirmed revision remains in history.

The workspace uses the existing artifact create, edit and decision commands. It stores implementation conditions in the existing trade-off field. Drafting and reviewing these recommendations uses no provider requests.

### A06 • contextual quality and completion

Open the quality section in an active v2 conversation. Enter the process trigger, outcome, responsible roles and boundaries, then confirm each field. Run a quality review. Rule results link to the corresponding scope fields. A contextual observation that cites an artifact shows its evaluated revision and links to the artifact when the workspace has a panel for it.

For the synthetic complaint test, leave the outcome blank on the first review and check the missing outcome indication. Confirm the synthetic blocker, then enter and confirm the outcome. The prior assessment is now historical. Run review again, inspect the carried blocker and resolve it with a reason. Verify that only a current passing assessment permits explicit completion. Reload the completed analysis and verify that the final result and history remain visible while editing is disabled.

A failed provider attempt records sanitized details and preserves the last valid assessment. Check the result before explicitly trying again. Manual trace export includes quality review and decision history when present.

## Consolidated workspace (82.3.6)

The primary workspace is conversation-first with four dedicated views: Kontekst analizy, Model procesu, Ustalenia i źródła, Jakość i dalsze kroki. Navigation preserves the mounted conversation and draft; on narrow screens use Rozmowa to return. The header shows authoritative analysis identity, state version and status. Kolejny krok uses the server v2 projection; it is not a progress percentage or a new quality rule. Evidence inspection resolves the exact source version and page, reports unavailable sources without substitution and returns focus to the artifact.

UI controls use the precompiled Bootstrap 5.3 CSS, React-Bootstrap and a centralized SCSS theme. The theme sets Bootstrap CSS custom properties, and Bootstrap Icons is installed locally. Custom CSS remains for conversation and artifact layout. Export uses a Bootstrap modal with explicit close controls and keyboard dismissal disabled while preparing the file. CI uses mock AI only. Browser coverage is functional, not a visual or WCAG certification. Empirical ergonomics and LIVE readiness remain separate gates.

### Scope contributions from conversation

On a proposal card, select **Uzupełnij zakres** and choose the field. The editor starts with the current field text followed by the new contribution. Review the full draft and the quoted analyst message. For a flagged or manually identified contradiction, edit the text to resolve it or reject the card. If the field changed while the editor was open, regenerate from the current revision and review again.

Saving resolves the card and creates a scope draft with a reference to the original conversation turn and proposal. Earlier revisions remain in history. If the field is required, confirm the new revision before relying on it in Quality Review. Scope contributions appear in the knowledge summary, and a bounded status-labelled projection is available to PAC and the extractor. The JSON export contains the current scope and scope history. Existing knowledge register entries remain available for analyst review.

### Adding source files

Open **Ustalenia i źródła → Pliki źródłowe** in the project workspace. Select a PDF, UTF-8 TXT or UTF-8 WebVTT file and choose **Dodaj plik**. Select the file and version to preview an exact PDF page, TXT line range or VTT time range. The existing document byte limit applies to uploads. PDF extraction also uses the configured page limit. PDF pages without readable text display an explicit status. Submitting the same filename and bytes reuses the saved version. Submitting changed bytes with that filename creates a new immutable version.

Uploaded files are project-scoped and separate from the pre-approved PDF catalogue used by the existing finding flow. The upload and preview endpoints extract text locally. Use the approved synthetic materials during prototype testing.

### Reviewing an uploaded source

In MOCK, adding a new readable version starts review of its first part. If no analysis exists, the workspace starts a trial for the review. In LIVE, select **Przeanalizuj źródło** and confirm the transfer of synthetic text. The server checks LIVE configuration and the confirmation before dispatch. One analysis part uses one extractor request. For longer sources, the UI shows progress and **Przeanalizuj następną część**. Each part can yield up to four review cards and warns when the limit is reached.

Review and accept, reject or route each card to the scope editor. The card shows the exact file revision, quote, page, line range or timestamp, and can open the same fragment for inspection. Saving an accepted card preserves the reference in the register or scope history. Failed or pending attempts remain visible in the conversation and export; the app never automatically sends the same part again. MOCK cards use deterministic excerpts for workflow testing.

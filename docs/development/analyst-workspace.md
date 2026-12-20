# Analyst workspace prototype

The React workspace is a single-analyst prototype client for the bounded agent workflow.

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

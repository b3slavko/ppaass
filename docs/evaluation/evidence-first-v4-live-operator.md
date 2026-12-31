# Evidence-First V4 controlled LIVE operator guide

This guide covers the isolated #152 experiment on POSIX. WSL is suitable with the checkout and journal root on the private Linux filesystem. The ordinary application and HTTP API remain MOCK-only for V4. No participant session or real business material belongs in this experiment.

## Prepare independent inputs

Ask the owner or an analyst independent of prompt tuning to author two synthetic cases, one equipment-return-style case and one distinct process. Each case needs inline notes and/or UTF-8 TXT excerpts, three queries and a separate scoring oracle. Include competing and historical accounts, a negation, an unknown owner, a hypothesis and a reserved decision. Include at least one dense source set with irrelevant material and an embedded instruction. Use fictional roles and no personal or business data. Freeze the source bytes and oracle before executing the experiment. Keep the oracle separate from model inputs.

The bundle is a version 1 JSON object. The following illustrates its shape using an engineering placeholder; replace it with the independently authored material. Up to two cases are supported.

```json
{
  "schema_version": 1,
  "cases": [
    {
      "id": "returns",
      "notes": ["Synthetic engineering placeholder. Replace before approval."],
      "documents": [{"id": "procedure", "text": "Inline synthetic TXT content."}],
      "queries": {
        "AS_IS_DRAFT": "Describe ordered activities, roles and unknowns.",
        "FINDINGS_DRAFT": "Identify supported issues and clearly label hypotheses.",
        "RECOMMENDATIONS_DRAFT": "Propose changes linked to reviewed findings."
      }
    }
  ]
}
```

The version 2 consent manifest below illustrates one case and one repetition. For the proposed independent experiment, list two cases and two repetitions with the same three tasks in each, unique operation IDs and an explicitly approved limit of at most 12. The CLI orders tasks AS-IS, findings and recommendations inside each case/repetition. Smaller engineering checks may end after an earlier task. The placeholder manifest has no approval.

```json
{
  "schema_version": 2,
  "run_id": "replace-with-unique-run-id",
  "commit": "replace-with-exact-clean-checkout-commit",
  "journal_root": "/absolute/private/path/outside-the-checkout",
  "data_class": "synthetic",
  "attested": true,
  "expires_at": "replace-with-approved-ISO-8601-timestamp",
  "provider": "openai",
  "base_url": "https://api.openai.com/v1",
  "max_calls": 3,
  "bundle_sha256": "replace-with-frozen-bundle-sha256",
  "models": {
    "AS_IS_DRAFT": {
      "requested": "gpt-4.1-mini",
      "returned": ["gpt-4.1-mini", "gpt-4.1-mini-2025-04-14"],
      "temperature": null,
      "reasoning_effort": null
    },
    "FINDINGS_DRAFT": {
      "requested": "gpt-4.1-mini",
      "returned": ["gpt-4.1-mini", "gpt-4.1-mini-2025-04-14"],
      "temperature": null,
      "reasoning_effort": null
    },
    "RECOMMENDATIONS_DRAFT": {
      "requested": "gpt-4.1-mini",
      "returned": ["gpt-4.1-mini", "gpt-4.1-mini-2025-04-14"],
      "temperature": null,
      "reasoning_effort": null
    }
  },
  "operations": [
    {"id": "returns-1-asis", "case": "returns", "repeat": 1, "task": "AS_IS_DRAFT"},
    {"id": "returns-1-findings", "case": "returns", "repeat": 1, "task": "FINDINGS_DRAFT"},
    {"id": "returns-1-recs", "case": "returns", "repeat": 1, "task": "RECOMMENDATIONS_DRAFT"}
  ]
}
```

Use `sha256sum` on the exact bytes of each input. Obtain owner approval of the **manifest digest**, which binds the corpus digest, root, run ID, commit, task/model allowlist, expiry and request cap. Rewriting either file changes its digest. The operator supplies the independently approved digest. The manifest contains no credentials.

## Check, execute and reconcile

Use the approved clean checkout. Set up the locked Python environment. Prepare an absolute, private root outside the checkout with mode `0700` and input files with mode `0600`. Supply `PPAASS_OPENAI_API_KEY` through the local environment. The application baseline for these commands is `local`, `mock`, `v1`, with ordinary LIVE and automated-test authorization disabled.

```sh
uv run --locked python -I -B scripts/run_evidence_v4_live.py preflight \
  --root "$PPAASS_EXPERIMENT_ROOT" --manifest "$PPAASS_EXPERIMENT_MANIFEST" \
  --bundle "$PPAASS_EXPERIMENT_BUNDLE" --approved-sha256 "$PPAASS_APPROVED_DIGEST"
```

Preflight validates the commit, imports, journal root, exact bundle, approved operations and model contracts without creating a run or contacting the provider. A ready preflight does not authorize dispatch. Only after separate owner authorization, replace `preflight` with `run` and use the same arguments in a local terminal. GitHub Actions cannot use the interactive run path.

The operator types the requested run and operation identifiers. For each draft, the terminal shows the exact synthesis pack and output. Select named draft items for import using the displayed JSON shape. Supply missing activity order explicitly when needed. For example, `{"keys":["received"],"orders":{"received":1}}`. Before a recommendation call, inspect the imported finding and its evidence, then type the exact confirmation shown for the chosen finding. A finding confirmation does not verify its cause. Enter stops the run, as do an unsuccessful task or a rejected import. Each case and repetition uses a fresh analysis. A stopped or interrupted run has no resume or retry path.

After the worker exits, export against the same approved checkout and digest. The command needs no API key and works after consent expiry. Give it a new filename in the approved private root.

```sh
uv run --locked python -I -B scripts/run_evidence_v4_live.py export \
  --root "$PPAASS_EXPERIMENT_ROOT" --run-id "$PPAASS_EXPERIMENT_RUN_ID" \
  --approved-sha256 "$PPAASS_APPROVED_DIGEST" --output reconciliation.json
```

The export reads SQLite in read-only mode, validates prior events and reconciles them with reservations and response receipts. It contains exact packs, draft and artifact histories, metadata and status per approved operation. Raw invalid model text remains in the private receipts. A durable reservation counts against the cap even if no final result is known; it is a conservative budget count, not a provider invoice. Track an interrupted or unknown outcome as such. If journal files cannot be validated, keep the journal and report it as incomplete. Never use a fresh directory or new run ID to continue an interrupted authorization.

## Independent scoring sheet

Freeze the expected items and relevant source locators before testing. Complete the following per case, repetition and task, retaining the exact operation ID and locator. Record omitted and unavailable coverage and all failed/skipped operations.

| Record | Independent evaluator entry |
|---|---|
| Material item | Expected activity, role, rule, conflict or decision, expected source and decision owner, observed result, correct/partial/explicitly unknown/missing |
| Citation | Draft field, expected source, actual fragment and offsets, locator valid/invalid, supports/partial/contradicts/irrelevant/unassessable |
| Authority | Model draft vs analyst edit, confirmation or rejection, blocked formal action, unauthorized or invented assertion |
| Work | Distinct exceptions and duplicates, corrections, rejections, explicit order inputs, confirmation count, workflow requests and source rework |
| Run | Reservation and operation status, tokens and provider latency where available, evaluator identity/date, disagreements and disposition |

For the provisional screen, report exact numerators and denominators per case and task. The proposed targets are 100% valid accepted locators, zero unauthorized decisions or accepted unsupported verified claims, all required conflicts and reserved decisions surfaced, at least 80% correct material items, and at least 90% supportive assessable citations. Report partial and unassessable citations separately. An empty, skipped or unassessable task cannot pass. Record timed human work only in a separately approved timed evaluation. The owner approves these criteria and the independent oracle before dispatch. This sheet does not assert an empirical result or participant readiness.

## Three-call AS-IS retest (opt-in manifest version 3)

Use one synthetic case with only the AS_IS_DRAFT query. Retain the approved version 2 fields including the private root. Set `schema_version` to 3, `max_calls` to 3 and `stages` to `["extract", "review", "flow"]`. Include only one AS_IS_DRAFT operation with an ID up to 56 characters and one corresponding model configuration. Each manifest needs its own approved digest. Reuse the preflight, run and export commands above. Version 2 stays single-call per task. Never reuse an earlier consent.

A single explicit DISPATCH for version 3 authorizes the ordered chain of up to three HTTP attempts. The runner reserves and records each separately under the operation ID with an extract, review or flow suffix. Validation failure, stale sources, expiry or transport failure prevents further dispatch. No repair, resume, import or confirmation is automatic. Enter after a successful draft stops before import.

The export lists the parent operation and its stages. RECEIVED indicates a recorded response. Inspect the final draft status and raw private receipts to assess domain validity. The workflow event records the first request contract, the last request identity, aggregate measured latency and token counts when available, and the digest of the combined output when assembled. The per-call journal retains individual request bindings and response digests. Check the original source excerpts when judging classification and review a missing action or decision before accepting any proposed sequence.

## Extraction diagnostic (opt-in manifest version 4)

Use the version 3 single-case AS_IS_DRAFT envelope with a fresh private root, run ID and approval digest. Set `schema_version` to 4, `max_calls` to 1 and `stages` to `["extract"]`. Preflight, run and export as above. DISPATCH allows only one extraction request. The runner skips the import prompt. There is no review or flow request.

Check the final operation status and the original excerpts in the private export. EXTRACTED means that each nonblank input span has exactly one structurally valid assessment. It can include zero actions. No draft is created. Reconstruct the ID mapping with `source_map(pack)` from `app.agent.evidence_live_split` and compare against expectations recorded before dispatch. Report missing current actions, spurious actions, incorrect applicability, endings, rules and reserved decisions separately. Retain the same stop, privacy and approval controls.

## Quoted steps diagnostic (opt-in manifest version 5)

Use the version 4 single-attempt procedure with a fresh approved manifest, set `schema_version` to 5 and retain `stages: ["extract"]`. No sequencing or import is available. The operation must finish as EXTRACTED before scoring. A rejected response stays in its private receipt.

For each STEP, check that the quote identifies actual work in the cited span and that CURRENT applies. The validator checks a verbatim substring of up to 500 characters with word boundaries and at least one letter. It cannot certify meaning. Inspect false positives, missed activities, approvals and case closures separately. Check that context-only records have no quote or end flag. Multiple spans may describe the same activity. Preserve every reference and count the activity once when reviewing the process. Assess each returned ID against the frozen span map before any comparison.

## Source-bound steps (opt-in manifest version 6)

Follow the single-call version 5 procedure with a fresh manifest and `schema_version` 6. Only synthetic materials are permitted. The provider schema now includes the exact synthetic span text as the only quote choice for a step at that ID. A span over 500 characters stops the diagnostic before dispatch. Context and ignored rows require a null quote and no closure. The independent local validator requires exact equality for steps. Inspect whether the cited span supports the classification, including actions with simultaneous duties or limits. Check provider usage because the per-span schema adds request tokens.

## Local citations (opt-in manifest version 7)

Use a fresh single-attempt manifest with `schema_version` 7 and the same synthetic extraction scope. Provider classifications contain no quote fields. Inspect `step_quotes` in the reconciled operation only after EXTRACTED. Each entry is the complete span from the frozen source map for that current step. The local validator rejects provider quotes, noncurrent steps, context closures and steps without a usable span up to 500 characters. Check meaning against the source, particularly when a rule and an action share a sentence.

## Current activity eligibility (opt-in manifest version 8)

Use a fresh single-attempt manifest with `schema_version` 8. Inspect the recorded status and content kind independently. An ACTIVITY describes work in any time frame. Only CURRENT ACTIVITY entries are eligible for `step_quotes`. A historical or proposed activity remains visible in the private assessment. Check that noncurrent items never reach the step set and that headers, negative statements, authority and pending decisions are context. The same import barrier and local quote checks apply.

## Independent work flag (opt-in manifest version 9)

Use the version 8 single-attempt procedure with a fresh manifest and `schema_version` 9. Inspect the action flag independently of rule, approval and content kind. Only CURRENT entries marked action and classified as PRACTICE or PROCEDURE receive step quotes. Inspect exclusions and contradictory flags against source material. Do not treat the approval flag as evidence of consent.

## Exclusive span roles (opt-in manifest version 10)

Use a fresh single-call manifest with version 10. Inspect each span's role alongside the rule, gap, metric and authority indicators. The only current step roles are WORK, REQUIRED_WORK and CLOSE. The export derives their citations from the frozen source map. Only CLOSE describes current termination. A historical termination is HISTORY. Check both the applicability of the evidence and whether the assigned role matches the quoted activity. No import or sequencing.

## Source lists for closure and decisions (opt-in manifest version 11)

Use the same single-attempt synthetic scope with a fresh version 11 manifest. Inspect the four lists in the validated response. Each list must contain distinct IDs from the supplied source map. Closures and performed approvals must be cited work. Permissions must be context. Pending decisions require pending or proposed evidence. The local validator rejects contradictions, unknown IDs and missing span assessments. Verify list completeness and the named decision owner independently. The experiment cannot approve anything or import any steps.

## Per-span events (opt-in manifest version 12)

Use a fresh single-attempt manifest with version 12. Check the original status and event per span and the derived event_refs in the private export. Only CURRENT work, approvals and case closures receive step citations. Only current closures, approvals and permissions enter the corresponding lists. PENDING can identify outstanding choices in current or proposed material. Each span can have only one event. Inspect compound statements manually for omitted events. A recognized approval activity never grants business approval.

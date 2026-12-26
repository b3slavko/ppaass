# AI contract audit — #82 / PR #107

Planned PR #106 number was allocated to the unrelated UI issue #106. GitHub assigned this audit PR #107.

## Scope and findings

| Route | Wire / local mismatch | Remediation |
| --- | --- | --- |
| TRIAL Coach | Unbounded reply and reference strings; extra root fields accepted | Length and enum bounds, reject unexpected root fields; retain exact register matching and local Unicode check |
| Extractor | Unbounded count, string lengths and target IDs; generic rejection warning; invalid activity target retained | Wire bounds, local field-level safe diagnostics, reject invalid activity target; retain strict Pydantic and explicit approval |
| Quality Review | Unbounded finding count, text and confidence; unsafe Unicode strings | Wire bounds and local Unicode validation; retain exact pinned evidence and fail-closed assessment |
| Legacy scope coach | JSON-object only, generic failure without invocation | Preserve legacy route, validate Unicode and attach safe diagnostics; not dispatched by TRIAL runner |
| Gateway | Strict capability profile only for enumerated GPT-4.1 base models | Retain explicit capability preflight; no automatic model switch or schema fallback |
| Synthetic oracle | Exact phrasing rejects valid new paraphrases | Add only reviewed equivalent statements from DR-LIVE-15; preserve rejection of unknown content |

Provider reference: https://developers.openai.com/api/docs/guides/structured-outputs (supported string, number and array properties; fine-tuned model restrictions). Current enumerated base profiles are not fine-tuned. Provider acceptance must still be verified in LIVE; offline tests are not proof of remote enforcement.

## Contract policy

The wire schema constrains output shape and representable bounds, not semantic truth. Local validation remains authoritative for whitespace, Unicode, pinned IDs/versions, reserved topics, duplicates and analyst decisions. The local compatibility path still treats omitted nullable activity_id as null; the provider wire contract requires it. No arbitrary coercion of model content or automatic retry. Empty arrays are valid when there is no new knowledge/finding. Partial extraction is visible; automated test fails closed. Production suggestions remain non-authoritative.

## Regression strategy

Deterministic generated combinations of allowed enums and boundary lengths, mutations of invalid values and unsafe Unicode; full HTTP-mocked runner cases for previous failures, DR-LIVE-15-like partial output and observed paraphrases. The original discarded card cannot be reconstructed; simulated empty impact is one plausible mechanism only. No raw rejected payload is exported. No new dependency or paid calls. Full LIVE retest remains separately authorized (12 attempts remaining, expected 10).

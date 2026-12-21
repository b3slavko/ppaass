# Constrained PDF document and evidence pipeline

## Scope

The Phase 0.5 prototype imports only named PDF files from the configured, pre-approved corpus directory. The corpus must contain a `manifest.json` file with a `files` array of approved PDF filenames. The pipeline does not expose participant uploads or arbitrary filesystem paths. It supports text extraction from unencrypted PDFs and preserves page-level provenance. OCR is not implemented.

## Components

- `DOC-01`: stable document identity scoped to a project and corpus source key.
- `DOC-02`: append-only logical versions, SHA-256 checksum, byte length, page count and extraction status.
- `DOC-03`: provider-neutral `StoragePort` contract using opaque binary references.
- `DOC-04`: local filesystem provider, atomic writes, checksum verification and path confinement.
- `DOC-07`: PDF header/size/page/encryption validation and page-level text extraction.

PostgreSQL metadata is created by Alembic migration `0001_document_evidence`. Binary content is stored below `PPAASS_DOCUMENT_STORAGE_DIR`; filesystem paths are not returned by the storage port. A repeated import with the same project/source/checksum is idempotent. Changed bytes create a new immutable version. Evidence references bind the document ID, exact version ID, checksum and 1-based page number.

## Application API

The project-scoped document router exposes only the pre-approved corpus; it does not accept file bytes or filesystem paths:

- `POST /api/v1/projects/{project_id}/documents/ingest` with `{"filename":"approved-name.pdf"}` imports a filename present in the configured manifest and returns immutable document/version/checksum/page references.
- `GET /api/v1/projects/{project_id}/documents/{document_id}/versions/{version_id}/pages/{page_number}` resolves a page only when the document belongs to the caller's project and the exact version/page exists. The response labels extracted text `UNTRUSTED_EVIDENCE`.

Both endpoints require the local analyst/project context used by the prototype. The route reuses the service's manifest allowlist, path-confinement, symlink, checksum and project-scope checks. This is a prototype-local context boundary, not production authentication. Workflow-context attachment and workspace rendering are tracked separately in Issue #71.

## Explicit outcomes and limits

- Malformed, truncated, non-PDF and empty input is rejected.
- Encrypted PDFs and files exceeding configured byte/page limits are unsupported.
- A document with no extractable text returns `LOW_CONFIDENCE`; it is not represented as a successful text extraction and produces no text evidence excerpts.
- A parser error on any page fails the extraction; partial extraction is not silently accepted.
- Scanned/image-only PDFs need a separately approved OCR capability and are not processed here.
- The corpus directory is an administrative trust boundary: only reviewed, pre-approved files should be placed there. This prototype does not implement malware scanning or arbitrary-upload quarantine.

## Configuration

- `PPAASS_PDF_CORPUS_DIR` — directory containing the approved PDF corpus and manifest.
- `PPAASS_DOCUMENT_STORAGE_DIR` — local binary storage root.
- `PPAASS_DOCUMENT_MAX_BYTES` — maximum PDF size (default 20,000,000 bytes).
- `PPAASS_DOCUMENT_MAX_PAGES` — maximum page count (default 250).

Apply schema changes with `uv run alembic -c alembic.ini upgrade head` after configuring `PPAASS_DATABASE_URL`. Tests use isolated SQLite databases and temporary directories; no external provider or real/confidential data is used.

## Deliberate exclusions

SharePoint (`DOC-05`), S3-compatible storage (`DOC-06`), OCR, participant uploads, arbitrary file ingestion, malware scanning, background jobs and production retention/deletion workflows are not implemented by this work package.

## Source selection and review (82.3.4, #82)

- **D01 B.** The project catalogue and each new finding link require the stored filename to be in the current approved manifest. Withdrawal hides the document and prevents new links, including requests using previously copied IDs. It preserves prior links, history, scoped page reads and exact operation replays. Withdrawal is distinct from deleting stored content.
- **D02 B.** A new revision of a linked activity or invalidation through the dependency graph requires renewed source review. Preserve the links and archive prior review metadata. Return confirmed dependent findings to draft and keep deferrals deferred. Reviewed sources become linked until the analyst explicitly reviews them again.
- A decision may include up to 20 distinct reviewed link IDs. Partial review remains LINKED. REVIEWED describes relevance only. Omitting the list preserves the previous decision fingerprint.
- For manual verification on synthetic data, link and review a page, revise the related activity, reload and verify that the source remains linked without current review metadata. Withdraw the filename in a disposable corpus, then verify the catalogue, a new link attempt (404), and the previous revision. Restore the disposable manifest after the check.

"""Create only a dedicated synthetic corpus; never modify the approved corpus."""
import json
import os
import runpy
from pathlib import Path

root = Path(__file__).resolve().parents[1]
corpus = root / "data" / "local-dry-run-corpus"
configured = Path(os.environ["PPAASS_PDF_CORPUS_DIR"]).resolve()
if corpus.resolve() != configured or corpus.is_symlink():
    raise RuntimeError("Unexpected synthetic corpus path")
corpus.mkdir(parents=True, exist_ok=True)
pdf = corpus / "approved.pdf"
manifest = corpus / "manifest.json"
expected = runpy.run_path(str(root / "backend/tests/test_document_api.py"))["make_pdf"]()
for path, content in (
    (pdf, expected),
    (manifest, json.dumps({"files": ["approved.pdf"]}).encode("ascii")),
):
    if path.is_symlink():
        raise RuntimeError(f"Unsafe fixture: {path}")
    if path.exists():
        if path.read_bytes() != content:
            raise RuntimeError(f"Existing fixture differs; refusing overwrite: {path}")
    else:
        with path.open("xb") as handle:
            handle.write(content)

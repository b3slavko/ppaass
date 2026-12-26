"""Create only dedicated synthetic corpora; never modify the approved corpus."""
import argparse
import json
import os
import runpy
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--automated-live", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
corpus = root / "data" / (
    "local-automated-live-corpus" if args.automated_live else "local-dry-run-corpus"
)
configured = Path(os.environ["PPAASS_PDF_CORPUS_DIR"]).resolve()
if corpus.resolve() != configured or corpus.is_symlink():
    raise RuntimeError("Unexpected synthetic corpus path")
corpus.mkdir(parents=True, exist_ok=True)
filename = "dr-live-12.pdf" if args.automated_live else "approved.pdf"
pdf = corpus / filename
manifest = corpus / "manifest.json"
make_pdf = runpy.run_path(str(root / "backend/tests/test_document_api.py"))["make_pdf"]
if args.automated_live:
    fixture = runpy.run_path(str(root / "scripts/run_live_trial.py"))["PDF_TEXT"]
    expected = make_pdf(fixture)
else:
    expected = make_pdf()
for path, content in (
    (pdf, expected),
    (manifest, json.dumps({"files": [filename]}).encode("ascii")),
):
    if path.is_symlink():
        raise RuntimeError(f"Unsafe fixture: {path}")
    if path.exists():
        if path.read_bytes() != content:
            raise RuntimeError(f"Existing fixture differs; refusing overwrite: {path}")
    else:
        with path.open("xb") as handle:
            handle.write(content)

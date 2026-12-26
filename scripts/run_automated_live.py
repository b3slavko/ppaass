"""Launch an isolated, bounded LIVE backend for the synthetic regression."""
import argparse
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-calls", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--live", action="store_true", required=True)
    args = parser.parse_args()
    if args.max_calls < 1:
        parser.error("--max-calls must be positive")
    if args.output.exists():
        parser.error("Output already exists")
    run_id = str(uuid4())
    env = dict(os.environ, PPAASS_AI_AUTOMATED_TEST="true",
               PPAASS_AI_TEST_RUN_ID=run_id,
               PPAASS_AI_TEST_REQUEST_LIMIT=str(args.max_calls),
               PYTHONPATH="backend")
    root = Path(__file__).resolve().parents[1]
    env["PPAASS_PDF_CORPUS_DIR"] = str(root / "data/local-automated-live-corpus")
    env["PPAASS_DOCUMENT_STORAGE_DIR"] = str(root / "data/local-automated-live-documents")
    preflight = json.loads(subprocess.check_output(
        [sys.executable, "scripts/check_local.py"], env=env, text=True,
    ))
    print(json.dumps(preflight), flush=True)
    subprocess.run([sys.executable, "scripts/prepare_dry_run.py", "--automated-live"],
                   env=env, check=True)
    # A dedicated port prevents accidentally using the interactive backend.
    port = 8765
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            parser.error("Dedicated test port is already occupied")
    with subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
         "--port", str(port), "--workers", "1"], env=env,
    ) as backend:
        try:
            for _ in range(60):
                if backend.poll() is not None:
                    raise RuntimeError("Dedicated backend exited")
                try:
                    with urlopen(f"http://127.0.0.1:{port}/health", timeout=1):
                        break
                except OSError:
                    time.sleep(0.5)
            else:
                raise RuntimeError("Dedicated backend not ready")
            subprocess.run(
                [sys.executable, "scripts/run_live_trial.py", "--live",
                 "--output", str(args.output), "--port", str(port),
                 "--max-calls", str(args.max_calls), "--run-id", run_id,
                 "--project", preflight["project"], "--analyst", preflight["analyst"]],
                env=env, check=True,
            )
        finally:
            backend.terminate()
            try:
                backend.wait(timeout=10)
            except subprocess.TimeoutExpired:
                backend.kill()
                backend.wait()


if __name__ == "__main__":
    main()

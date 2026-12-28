"""Run from a clean checkout with Python's isolated mode enabled."""
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    script = Path(__file__).absolute()
    if not sys.flags.isolated or script.resolve() != script:
        sys.exit("Use python -I -B and the script in the actual checkout.")
    repository = script.parent.parent
    backend = repository / "backend"
    if backend.resolve() != backend:
        sys.exit("The backend directory must belong to this checkout.")

    # Use the actual checkout before importing app code. Ignore inherited Git
    # overrides and existing application bytecode, even in an ignored directory.
    git_env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    git = ["git", "-C", str(repository)]
    try:
        status = subprocess.check_output(
            [*git, "status", "--porcelain", "--untracked-files=all"],
            env=git_env, stderr=subprocess.DEVNULL, timeout=15,
        )
        tracked = set(subprocess.check_output(
            [*git, "ls-files", "-z", "--", "backend/app", "scripts/run_evidence_v4_live.py"],
            env=git_env, stderr=subprocess.DEVNULL, timeout=15,
        ).split(b"\0"))
    except (OSError, subprocess.SubprocessError):
        sys.exit("The Git checkout could not be verified.")
    if status or os.fsencode(script.relative_to(repository)) not in tracked:
        sys.exit("Experimental code must be a clean checkout.")

    with TemporaryDirectory(prefix="ppaass-v4-bytecode-") as directory:
        sys.dont_write_bytecode = True
        sys.pycache_prefix = directory
        sys.path.insert(0, str(backend))
        from app.ai import v4_live_cli

        for name, module in tuple(sys.modules.items()):
            if name == "app" or name.startswith("app."):
                origin = getattr(module, "__file__", None)
                if origin is None or not Path(origin).resolve().is_relative_to(backend / "app"):
                    sys.exit("Application imports must belong to this checkout.")
                relative = Path(origin).resolve().relative_to(repository)
                if os.fsencode(relative) not in tracked:
                    sys.exit("Application imports must be tracked in this checkout.")
        return v4_live_cli.main(repository)


if __name__ == "__main__":
    sys.exit(main())

import ast
from pathlib import Path

APP_ROOT = Path(__file__).parents[1] / "app"

# Cross-module dependencies are forbidden in both directions. The composition
# root (app.main) is the only place allowed to wire transport and auth modules.
FORBIDDEN_IMPORTS = {
    "api": {"auth"},
    "auth": {"api"},
}


def _imported_app_modules(source: str) -> set[str]:
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(
                alias.name.split(".")[1]
                for alias in node.names
                if alias.name.startswith("app.")
            )
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.startswith("app."):
                imported.add(node.module.split(".")[1])
    return imported


def test_python_module_boundaries_are_respected() -> None:
    violations: list[str] = []
    for module, forbidden in FORBIDDEN_IMPORTS.items():
        module_root = APP_ROOT / module
        for source_file in module_root.rglob("*.py"):
            imports = _imported_app_modules(source_file.read_text(encoding="utf-8"))
            for dependency in sorted(imports & forbidden):
                violations.append(
                    f"{source_file.relative_to(APP_ROOT)} imports forbidden "
                    f"module app.{dependency}"
                )

    assert not violations, "Module boundary violations:\n" + "\n".join(violations)

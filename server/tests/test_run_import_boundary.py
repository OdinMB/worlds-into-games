"""The run engine and the API use only what the arbiter package exports, never its modules'
internals (ADR-0017), so the arbiter can be reshaped behind its exports."""

import ast
from pathlib import Path

import pytest

import narrative_rogue

PACKAGE = Path(narrative_rogue.__file__).parent
CALLERS = sorted((*PACKAGE.joinpath("run").glob("*.py"), *PACKAGE.joinpath("api").glob("*.py")))


def _imported(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
        elif isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
    return names


def test_there_are_callers_to_check():
    assert {path.parent.name for path in CALLERS} == {"run", "api"}


@pytest.mark.parametrize("path", CALLERS, ids=lambda path: f"{path.parent.name}/{path.name}")
def test_a_caller_imports_the_arbiter_only_through_its_exports(path: Path):
    inside = [name for name in _imported(path) if name.startswith("narrative_rogue.arbiter.")]
    assert inside == []

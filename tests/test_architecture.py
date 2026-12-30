# Architecture tests (TC-26): the allocator uses only `model` and the standard library, and opens no file.
import ast
import sys
from pathlib import Path

import pytest

import elevator_sim

PACKAGE = Path(elevator_sim.__file__).parent
FILES = sorted((PACKAGE / "allocation").rglob("*.py"))
FORBIDDEN = {"random", "os", "socket"}


def imported_modules(path):
    """Full names of the modules a file imports, for example `elevator_sim.model.request`."""
    package = ["elevator_sim", *path.relative_to(PACKAGE).parent.parts]
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            module = ".".join(base + ([node.module] if node.module else []))
            # `from .. import sim` names the module in the alias. Below the package the alias is only a name.
            names.update([f"{module}.{a.name}" for a in node.names] if module == "elevator_sim" else [module])
    return names


def is_allowed(name):
    if name.split(".")[0] == "elevator_sim":
        return name.split(".")[1:2] in (["model"], ["allocation"])
    return name.split(".")[0] in sys.stdlib_module_names - FORBIDDEN


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_allocation_imports(path):
    assert [name for name in imported_modules(path) if not is_allowed(name)] == []


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_no_open(path):
    calls = [node.func for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(node, ast.Call)]
    assert "open" not in [getattr(func, "id", getattr(func, "attr", None)) for func in calls]


def test_model_file_can_move_to_the_board():
    """No PC-only helpers in the elevator model (Q-5)."""
    names = imported_modules(PACKAGE / "allocation" / "elevator_model.py")
    assert not names & {"dataclasses", "typing", "copy", "collections.abc"}


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.name)
def test_no_star_inside_a_tuple(path):
    """`(x, *y)` is a syntax error in MicroPython."""
    tuples = [node for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(node, ast.Tuple)]
    assert not [node.lineno for node in tuples for item in node.elts if isinstance(item, ast.Starred)]

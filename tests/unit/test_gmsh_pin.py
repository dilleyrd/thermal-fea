"""M11.86: gmsh is pinned, so a script and the window mesh a model identically."""

from __future__ import annotations

import tomllib
from importlib.metadata import version
from pathlib import Path

PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"


def _gmsh_requirement() -> str:
    data = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    found = [d for d in data["project"]["dependencies"] if d.split("=")[0].strip() == "gmsh"]
    assert len(found) == 1, found
    return found[0]


def test_gmsh_is_pinned_to_one_version() -> None:
    requirement = _gmsh_requirement()
    assert requirement.startswith("gmsh=="), requirement


def test_the_installed_gmsh_is_the_pinned_one() -> None:
    pinned = _gmsh_requirement().split("==", 1)[1].strip()
    assert version("gmsh") == pinned

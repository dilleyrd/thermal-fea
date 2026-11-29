"""The to-do checklist of a model (convention C13, held items 26 and 32, task M11.84).

What a solve needs, as steps the user completes one after the other: build the geometry,
give every part a material, generate the mesh, set the temperature level, (transient only)
the initial condition, and finally solve. Each step is *to do* or *done*; the tree shows it
as a dot (yellow hollow = to do, green filled = done) and Validate and the Issues list list
the steps still to do. A mistake on one of the user's own items (a load with an empty
selection, a material with a property not set) is not a step: it is a red dot on that item.

One function, :func:`findings`, validates the document as far as it can and returns the
issues together with the steps, so the tree, the Issues list and Validate never disagree.

The steps
---------
========== ======================================== =====================================
Section    Done when                                Validation codes it takes over
========== ======================================== =====================================
geometry   the geometry is built and current
regions    every area has a part with a material    ``no-region``
mesh       the mesh is generated and current
loads      something sets the temperature level and ``no-temperature-reference``
           no load has an error (its red dot)
initial    (transient only) always; its default is  --
           valid
solution   results exist and match the model (as the Results items say "current")
========== ======================================== =====================================

The codes in the last column are shown as the step, not again as errors; the issues
themselves are kept (a solve still refuses them). A part whose material is missing
(``missing-material``) keeps the Parts step to do *and* gets its red dot, so the part
that needs the material can be found.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

from thermalfea.core.errors import ThermalFEAError
from thermalfea.model.validate import Issue, validate, validate_model

if TYPE_CHECKING:
    from thermalfea.gui.document import Document

_log = logging.getLogger(__name__)

State = Literal["todo", "done", "mistake"]

#: Validation codes a step shows instead of an error row (see the module docstring).
STEP_CODES: dict[str, str] = {
    "no-region": "regions",
    "no-temperature-reference": "loads",
}
#: Dot colors (C13): yellow ring = to do, green = done, red = a mistake on that item.
DOT_COLORS: dict[str, str] = {"todo": "#d9a400", "done": "#2e9e44", "mistake": "#d32f2f"}
_DOTS: dict[str, QIcon] = {}


@dataclass(frozen=True)
class Step:
    """One step of the checklist.

    Attributes
    ----------
    key : str
        Tree section key (``geometry``, ``regions``, ``mesh``, ``loads``, ``initial``,
        ``solution``).
    done : bool
    text : str
        What is still to do ("Generate the mesh"), or what is done ("Meshed").
    """

    key: str
    done: bool
    text: str


def dot_icon(state: State) -> QIcon:
    """The dot of a state: a yellow ring (to do), a green or a red disc."""
    cached = _DOTS.get(state)
    if cached is not None:
        return cached
    pixmap = QPixmap(16, 16)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    color = QColor(DOT_COLORS[state])
    if state == "todo":
        painter.setPen(QPen(color, 2.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QRectF(3.5, 3.5, 9.0, 9.0))
    else:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawEllipse(QRectF(3.0, 3.0, 10.0, 10.0))
    painter.end()
    icon = QIcon(pixmap)
    _DOTS[state] = icon
    return icon


def blank_icon() -> QIcon:
    """An empty icon of a dot's size: rows without a dot keep their summaries aligned."""
    cached = _DOTS.get("blank")
    if cached is None:
        pixmap = QPixmap(16, 16)
        pixmap.fill(Qt.GlobalColor.transparent)
        cached = _DOTS["blank"] = QIcon(pixmap)
    return cached


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def steps(document: Document, issues: list[Issue]) -> list[Step]:
    """The checklist of ``document`` given the issues of its validation."""
    model = document.model
    built_ok = document.built is not None and not document.geometry_stale
    codes = [i.code for i in issues]
    out: list[Step] = []

    if not model.geometry:
        out.append(Step("geometry", False, "Draw the geometry (Geometry menu)"))
    elif document.built is None:
        out.append(Step("geometry", False, "Build the geometry"))
    elif document.geometry_stale:
        out.append(Step("geometry", False, "Build the geometry again: it changed"))
    else:
        out.append(Step("geometry", True, "Built"))

    if not built_ok:
        out.append(Step("regions", False, "Give every part a material (after the build)"))
    else:
        bare = codes.count("no-region")
        missing = codes.count("missing-material")
        parts = []
        if bare:
            parts.append(_plural(bare, "area has no part", "areas have no part"))
        if missing:
            parts.append(_plural(missing, "part has no material", "parts have no material"))
        if parts:
            out.append(Step("regions", False, "; ".join(parts).capitalize()))
        else:
            out.append(Step("regions", True, "Every part has a material"))

    if document.mesh is None:
        out.append(Step("mesh", False, "Generate the mesh"))
    elif document.mesh_stale:
        out.append(Step("mesh", False, "Generate the mesh again: it is out of date"))
    else:
        out.append(Step("mesh", True, "Meshed"))

    broken = {i.name for i in issues
              if i.severity == "error" and i.kind in ("bc", "boundary condition")}
    if "no-temperature-reference" in codes:
        out.append(Step("loads", False, "Add a load that sets the temperature level (a "
                                        "fixed temperature, convection, radiation or a "
                                        "stream)"))
    elif broken:  # a load with a mistake does not count as done (red dot on the load)
        out.append(Step("loads", False, "Fix " + _plural(len(broken), "load", "loads")
                        + " marked in red"))
    else:
        out.append(Step("loads", True, "The temperature level is set"))

    if model.solution.kind == "transient":
        out.append(Step("initial", True, "Set (transient analysis)"))

    current = results_current(document)
    if current is None:
        out.append(Step("solution", False, "Solve"))
    elif not current:
        out.append(Step("solution", False, "Solve again: the results are out of date"))
    else:
        out.append(Step("solution", True, "The results match the model"))
    return out


def results_current(document: Document) -> bool | None:
    """``None`` without readable results; else whether they match the model.

    Uses the one definition of "current" of the Results items
    (:func:`~thermalfea.gui.results_tools.result_status`: the stored model equals the
    document's, so an undo back to the solved model makes them current again). A file
    without a stored model falls back to the document's ``results_stale`` flag.
    """
    from thermalfea.gui.results_tools import result_status  # imports the GUI stack

    if document.results_path is None:
        return None
    status = result_status(document)
    if not status.available:
        return None
    if status.current is None:
        return not document.results_stale
    return bool(status.current)


def todo_text(found: list[Step]) -> str:
    """``"To do: build the geometry; generate the mesh"`` (steps before a solve only)."""
    todo = [s.text[0].lower() + s.text[1:] for s in found if not s.done and s.key != "solution"]
    return "To do: " + "; ".join(todo) if todo else ""


def shown_issues(issues: list[Issue]) -> list[Issue]:
    """The issues that are not shown as a step (the rows and red dots)."""
    return [i for i in issues if i.code not in STEP_CODES]


def validate_document(document: Document) -> list[Issue]:
    """Validate as far as the document allows (raises :class:`ThermalFEAError`).

    With a current build the full validation runs (with the mesh when it is current);
    without one only the checks that need the model. The initial condition's results-file
    conflict is added as Validate always did.
    """
    from thermalfea.gui.solve_tools import initial_condition_conflict  # imports the GUI stack

    if document.built is not None and not document.geometry_stale:
        mesh = document.mesh if not document.mesh_stale else None
        found = validate(document.model, document.built, mesh)
    else:
        found = validate_model(document.model)
    conflict = initial_condition_conflict(document)
    if conflict is not None:
        found = [*found, Issue("error", "ic_results_overwrite", conflict, "model",
                               "initial condition")]
    return found


def findings(document: Document) -> tuple[list[Issue], list[Step]]:
    """The validation issues and the checklist; ``([], steps)`` if validating fails."""
    try:
        issues = validate_document(document)
    except ThermalFEAError as exc:
        _log.warning("Validation for the checklist failed: %s", exc)
        issues = []
    return issues, steps(document, issues)

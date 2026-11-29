"""M11.84: the to-do checklist in the model tree (C13, held items 26 and 32).

Replaces the M11.78 tests of the warning marks; each of their behaviors is kept in its new
form (a red dot on the item instead of the triangle, the section's step instead of a mark
on the section, the item's own icon never touched).
"""

from __future__ import annotations

import pytest
from PySide6.QtWidgets import QTreeWidgetItem

from thermalfea import api
from thermalfea.core.functions import Constant
from thermalfea.gui import icons
from thermalfea.gui.checklist import STEP_CODES, dot_icon, steps, todo_text
from thermalfea.gui.document import Document
from thermalfea.gui.panels import attach_tree
from thermalfea.gui.solve_tools import attach_solve
from thermalfea.gui.tree import ModelTree
from thermalfea.gui.tree_issues import (
    DEBOUNCE_MS,
    DOT_COLUMN,
    TreeIssueController,
    attach_tree_issues,
)
from thermalfea.model.bcs import Convection, FixedTemperature

WAIT = 5000  # ms; every wait is bounded


@pytest.fixture
def doc(qtbot) -> Document:
    model = api.new_model(name="plate")
    api.Geometry(model).rectangle(0.0, 0.0, 0.6, 0.2, id="plate")
    built = api.build(model)
    api.select_curves(model, built, "cooled", lambda fp: abs(fp.center[1]) < 1e-9)
    api.select_surfaces(model, built, "body", lambda fp: True)
    api.assign_region(model, "body", "Copper (pure)")
    model.bcs.append(Convection("cool", "cooled", h=Constant(750.0), T_inf=Constant(273.15)))
    document = Document(model)
    document.set_built(built)
    return document


@pytest.fixture
def tree(qtbot, doc) -> ModelTree:
    t = ModelTree(doc)
    qtbot.addWidget(t)
    return t


@pytest.fixture
def marks(doc, tree) -> TreeIssueController:
    controller = TreeIssueController(doc, tree)
    controller.refresh()  # the first run, without the wait
    return controller


def red(marks: TreeIssueController) -> list[QTreeWidgetItem]:
    """The items with a red dot, in tree order."""
    out: list[QTreeWidgetItem] = []

    def walk(item: QTreeWidgetItem) -> None:
        if marks.state_of(item) == "mistake":
            out.append(item)
        for i in range(item.childCount()):
            walk(item.child(i))

    for i in range(marks.tree.topLevelItemCount()):
        walk(marks.tree.topLevelItem(i))
    return out


def wait_red(qtbot, marks: TreeIssueController, count: int) -> None:
    qtbot.waitUntil(lambda: len(red(marks)) == count, timeout=WAIT)


def section_states(marks: TreeIssueController) -> dict[str, str | None]:
    tree = marks.tree
    keys = ("geometry", "regions", "selections", "materials", "mesh", "initial", "loads",
            "analysis", "solution")
    return {k: marks.state_of(tree.section_item(k)) for k in keys}


def test_the_dots_are_three_different_icons() -> None:
    images = [dot_icon(s).pixmap(16, 16).toImage() for s in ("todo", "done", "mistake")]
    assert not any(i.isNull() for i in images)
    assert images[0] != images[1] != images[2] != images[0]
    assert "warning" in icons.ICON_NAMES  # the icon set keeps it (no longer used here)


def test_a_complete_model_shows_the_steps_and_no_red(marks) -> None:
    assert red(marks) == []
    assert section_states(marks) == {
        "geometry": "done", "regions": "done", "selections": None, "materials": None,
        "mesh": "todo", "initial": None, "loads": "done", "analysis": None,
        "solution": "todo",
    }
    mesh = marks.tree.section_item("mesh")
    assert mesh.toolTip(DOT_COLUMN).splitlines()[0] == "To do: Generate the mesh"
    assert mesh.toolTip(DOT_COLUMN).endswith(mesh.text(DOT_COLUMN))  # the summary below


def fake_results(monkeypatch, doc: Document) -> None:
    """Results whose stored model is the model as it is now (as a solve leaves them)."""
    import copy

    from thermalfea.gui import results_tools
    from thermalfea.model.compare import model_changes

    solved = copy.deepcopy(doc.model)

    def status(document):
        changes = model_changes(solved, document.model, document.model.display_units)
        return results_tools.ResultStatus(True, not changes, changes, [])

    monkeypatch.setattr(results_tools, "result_status", status)
    doc.set_results("results.h5")


def test_the_dots_follow_the_user_actions(qtbot, doc, marks, monkeypatch) -> None:
    from thermalfea.meshing.mesher import generate

    doc.set_mesh(generate(doc.model, doc.built))
    qtbot.waitUntil(lambda: section_states(marks)["mesh"] == "done", timeout=WAIT)
    fake_results(monkeypatch, doc)
    qtbot.waitUntil(lambda: section_states(marks)["solution"] == "done", timeout=WAIT)
    size = doc.model.mesh_settings.global_size
    doc.edit("Finer", lambda m: setattr(m.mesh_settings, "global_size", size / 2))
    qtbot.waitUntil(lambda: section_states(marks)["mesh"] == "todo", timeout=WAIT)
    assert section_states(marks)["solution"] == "todo"


def test_undo_back_to_the_solved_model_makes_the_results_green(
    qtbot, doc, marks, monkeypatch
) -> None:
    """Found in M11.85: the Results dot follows the Results items' "current"."""
    fake_results(monkeypatch, doc)
    qtbot.waitUntil(lambda: section_states(marks)["solution"] == "done", timeout=WAIT)
    doc.edit("h", lambda m: setattr(m.bcs[0], "h", Constant(800.0)))
    qtbot.waitUntil(lambda: section_states(marks)["solution"] == "todo", timeout=WAIT)
    assert doc.results_stale
    doc.undo_stack.undo()
    qtbot.waitUntil(lambda: section_states(marks)["solution"] == "done", timeout=WAIT)


def test_a_broken_load_keeps_the_loads_step_to_do(qtbot, doc, tree, marks) -> None:
    """Found in M11.85: Loads was green while its only load had no selection."""
    doc.edit("Only", lambda m: setattr(m.bcs[0], "selection", ""))
    wait_red(qtbot, marks, 1)
    assert section_states(marks)["loads"] == "todo"
    assert tree.section_item("loads").toolTip(DOT_COLUMN).startswith(
        "To do: Fix 1 load marked in red"
    )


def test_load_without_selection_is_red_and_fixing_it_clears_it(qtbot, doc, tree, marks) -> None:
    doc.edit("Add", lambda m: m.bcs.append(FixedTemperature("hot", "", T=400.0)))
    wait_red(qtbot, marks, 1)
    item = tree.item_for(("bcs", 1))
    assert red(marks) == [item]
    tip = item.toolTip(DOT_COLUMN)
    assert tip.startswith("error: ") and "hot" in tip
    assert len(marks.issues) == 1
    assert tip.splitlines() == [f"error: {marks.issues[0].message}", item.text(DOT_COLUMN)]
    assert marks.state_of(tree.section_item("loads")) == "todo"  # never red on a section
    doc.edit("Fix", lambda m: setattr(m.bcs[1], "selection", "cooled"))
    wait_red(qtbot, marks, 0)
    assert "error:" not in tree.item_for(("bcs", 1)).toolTip(DOT_COLUMN)


def test_dots_wait_for_the_debounce(qtbot, doc, marks) -> None:
    doc.edit("Add", lambda m: m.bcs.append(FixedTemperature("hot", "", T=400.0)))
    assert marks.timer.isActive()
    assert marks.timer.interval() == DEBOUNCE_MS
    assert red(marks) == []
    wait_red(qtbot, marks, 1)


def test_part_with_a_missing_material_is_red_and_parts_is_to_do(qtbot, doc, tree, marks) -> None:
    address = ("regions", 0)
    before = tree.item_for(address).icon(0).cacheKey()
    tooltip = tree.item_for(address).toolTip(0)
    doc.edit("Break", lambda m: setattr(m.regions[0], "material", "Unobtainium"))
    wait_red(qtbot, marks, 1)
    item = tree.item_for(address)
    assert red(marks) == [item]
    assert "Unobtainium" in item.toolTip(DOT_COLUMN)
    assert marks.state_of(tree.section_item("regions")) == "todo"
    assert "1 part has no material" in tree.section_item("regions").toolTip(DOT_COLUMN)
    assert item.icon(0).cacheKey() == before  # the swatch is kept (the dot is column 1)
    assert "error" not in item.toolTip(0) and tooltip.startswith("body -> ")
    doc.edit("Fix", lambda m: setattr(m.regions[0], "material", "Copper (pure)"))
    wait_red(qtbot, marks, 0)
    assert marks.state_of(tree.section_item("regions")) == "done"


def test_material_with_a_bad_property_is_red_and_keeps_its_swatch(qtbot, doc, tree, marks) -> None:
    address = ("materials", "Copper (pure)")
    before = tree.item_for(address).icon(0).cacheKey()
    doc.edit("Break", lambda m: setattr(m.materials["Copper (pure)"], "k", Constant(0.0)))
    wait_red(qtbot, marks, 1)
    assert red(marks) == [tree.item_for(address)]
    assert tree.item_for(address).icon(0).cacheKey() == before
    doc.edit("Fix", lambda m: setattr(m.materials["Copper (pure)"], "k", Constant(390.0)))
    wait_red(qtbot, marks, 0)


def test_dots_survive_a_rebuild(qtbot, doc, tree, marks) -> None:
    doc.edit("Add", lambda m: m.bcs.append(FixedTemperature("hot", "", T=400.0)))
    wait_red(qtbot, marks, 1)
    tree.rebuild()  # new items at once, before any new validation
    assert [tree.address_of(i) for i in red(marks)] == [("bcs", 1)]
    assert section_states(marks)["mesh"] == "todo"


def test_no_temperature_level_is_a_step_not_a_red_section(qtbot, doc, tree, marks) -> None:
    doc.edit("Remove", lambda m: m.bcs.clear())
    qtbot.waitUntil(lambda: section_states(marks)["loads"] == "todo", timeout=WAIT)
    assert red(marks) == []
    tip = tree.section_item("loads").toolTip(DOT_COLUMN)
    assert tip.startswith("To do: Add a load that sets the temperature level")
    assert "no-temperature-reference" in STEP_CODES


def test_works_without_a_build(qtbot, doc, tree, marks) -> None:
    doc.built = None
    doc.edit("Add", lambda m: m.bcs.append(FixedTemperature("hot", "", T=400.0)))
    wait_red(qtbot, marks, 1)
    assert red(marks) == [tree.item_for(("bcs", 1))]
    assert section_states(marks)["geometry"] == "todo"
    assert section_states(marks)["regions"] == "todo"


def test_a_transient_analysis_adds_the_initial_condition_step(qtbot, doc, marks) -> None:
    doc.edit("Transient", lambda m: setattr(m.solution, "kind", "transient"))
    qtbot.waitUntil(lambda: section_states(marks)["initial"] == "done", timeout=WAIT)


def test_failing_validation_clears_the_red_dots(qtbot, doc, marks, monkeypatch) -> None:
    from thermalfea.core.errors import ModelError
    from thermalfea.gui import checklist

    doc.edit("Add", lambda m: m.bcs.append(FixedTemperature("hot", "", T=400.0)))
    wait_red(qtbot, marks, 1)

    def broken(*_args) -> None:
        raise ModelError("broken")

    monkeypatch.setattr(checklist, "validate", broken)
    monkeypatch.setattr(checklist, "validate_model", broken)
    doc.edit("Touch", lambda m: setattr(m, "name", "other"))
    wait_red(qtbot, marks, 0)
    assert marks.issues == []
    assert section_states(marks)["mesh"] == "todo"  # the steps still show


def test_hiding_the_summary_keeps_the_dots(doc, tree, marks) -> None:
    mesh = tree.section_item("mesh")
    tree.set_summary_visible(False)
    assert mesh.text(DOT_COLUMN) == "" and not tree.isColumnHidden(DOT_COLUMN)
    assert marks.state_of(mesh) == "todo"
    tree.set_summary_visible(True)
    assert mesh.text(DOT_COLUMN) != ""


def test_todo_text_lists_every_step_before_a_solve(doc) -> None:
    found = steps(Document(), [])
    assert todo_text(found) == (
        "To do: draw the geometry (Geometry menu); give every part a material (after the "
        "build); generate the mesh"
    )
    assert todo_text(steps(doc, [])).startswith("To do: generate the mesh")


def test_the_issues_list_refreshes_after_edits(qtbot, window, doc) -> None:
    """Held item 32: the Issues list follows the same validation as the tree."""
    tree, _props = attach_tree(window, doc, None)
    solve = attach_solve(window, doc)
    controller = attach_tree_issues(window, doc, tree)
    assert window.tree_issues is controller and controller.parent() is window
    assert controller.issue_panel is solve.issues
    panel = solve.issues
    controller.refresh()
    assert [s.key for s in panel.todo] == ["mesh"] and panel.issues == []
    doc.edit("Add", lambda m: m.bcs.append(FixedTemperature("hot", "", T=400.0)))
    qtbot.waitUntil(lambda: len(panel.issues) == 1, timeout=WAIT)
    assert [s.key for s in panel.todo] == ["mesh", "loads"]  # the broken load
    assert panel.rowCount() == 3 and panel.item(2, 0).text() == "Error"
    doc.edit("Fix", lambda m: setattr(m.bcs[1], "selection", "cooled"))
    qtbot.waitUntil(lambda: panel.issues == [], timeout=WAIT)
    assert panel.rowCount() == 1

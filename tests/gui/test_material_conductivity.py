"""M11.82 (held item 29): Isotropic / Orthotropic as its own choice in the Material panel.

Nothing new is stored: Orthotropic means ``Material.k2`` is not ``None``.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QLabel

from thermalfea import api
from thermalfea.core.forms import form_for
from thermalfea.core.functions import Constant
from thermalfea.gui.document import Document
from thermalfea.gui.property_panels.function_editor import FunctionEditor
from thermalfea.gui.property_panels.material import (
    AXIS_NOTE,
    USER_SUFFIX,
    MaterialPanel,
)
from thermalfea.gui.property_panels.region import RegionPanel
from thermalfea.materials import library
from thermalfea.materials.material import Material
from thermalfea.model.model import RegionAssignment

MINE = "Grain library"


@pytest.fixture
def user_path(tmp_path: Path, monkeypatch) -> Path:
    path = tmp_path / "user" / "materials.json"
    monkeypatch.setattr(library, "user_library_path", lambda: path)
    return path


@pytest.fixture
def doc(qtbot) -> Document:
    model = api.new_model(name="plate")
    model.materials["Plain"] = Material("Plain", Constant(5.0), Constant(7000.0), Constant(450.0))
    model.materials["Grain"] = Material(
        "Grain", Constant(5.0), Constant(7000.0), Constant(450.0), k2=Constant(1.0)
    )
    model.regions.append(RegionAssignment("all", "Plain", 0.01))
    return Document(model)


def panel_of(qtbot, doc: Document, name: str = "Plain") -> MaterialPanel:
    panel = MaterialPanel(form_for(Material), doc, ("materials", name))
    qtbot.addWidget(panel)
    return panel


def label_text(panel: MaterialPanel, field: str) -> str:
    form, cell = panel._rows[field]
    label = form.labelForField(cell)
    assert isinstance(label, QLabel)
    return label.text()


def test_the_two_boxes_and_their_texts(qtbot, doc) -> None:
    panel = panel_of(qtbot, doc)
    assert list(panel.sections) == ["Conductivity", "Heat storage"]
    cond, heat = panel.sections["Conductivity"], panel.sections["Heat storage"]
    assert cond.title_text() == "Conductivity"
    assert cond.description_label.text() == "How well the material conducts heat."
    assert heat.title_text() == "Heat storage"
    assert heat.description_label.text() == "Used by transient analyses only."
    assert cond.isAncestorOf(panel.kind_combo) and cond.isAncestorOf(panel.editors["k"])
    assert cond.isAncestorOf(panel.editors["k2"]) and cond.isAncestorOf(panel.axis_note)
    assert heat.isAncestorOf(panel.editors["rho"]) and heat.isAncestorOf(panel.editors["cp"])
    assert [panel.kind_combo.itemText(i) for i in range(panel.kind_combo.count())] == [
        "Isotropic",
        "Orthotropic",
    ]
    assert label_text(panel, "rho") == "Density ρ"
    assert label_text(panel, "cp") == "Specific heat c"


def test_isotropic_shows_one_row_and_orthotropic_two_with_the_note(qtbot, doc) -> None:
    iso = panel_of(qtbot, doc, "Plain")
    assert iso.kind_combo.currentText() == "Isotropic"
    assert label_text(iso, "k") == "Conductivity k"
    assert iso.is_field_shown("k") and not iso.is_field_shown("k2")
    assert iso.axis_note.isHidden()
    ortho = panel_of(qtbot, doc, "Grain")
    assert ortho.kind_combo.currentText() == "Orthotropic"
    assert label_text(ortho, "k") == "k₁ along the material axis"
    assert label_text(ortho, "k2") == "k₂ across the axis"
    assert ortho.is_field_shown("k") and ortho.is_field_shown("k2")
    assert not ortho.axis_note.isHidden()
    assert ortho.axis_note.text() == AXIS_NOTE
    assert AXIS_NOTE == (
        "The material axis is the Material angle of each part that uses this material "
        "(0 = along x)."
    )


def test_k2_is_a_required_formula_without_an_empty_mode(qtbot, doc) -> None:
    k2 = panel_of(qtbot, doc).editors["k2"]
    assert isinstance(k2, FunctionEditor) and not k2.optional
    modes = [k2.mode_combo.itemData(i) for i in range(k2.mode_combo.count())]
    assert "none" not in modes and k2.mode == "constant"


def test_the_choice_follows_the_model_both_ways(qtbot, doc) -> None:
    panel = panel_of(qtbot, doc, "Plain")
    doc.edit("set k2", lambda m: setattr(m.materials["Plain"], "k2", Constant(2.0)))
    assert panel.conductivity_kind() == "orthotropic" and panel.is_field_shown("k2")
    assert not panel.axis_note.isHidden()
    assert panel.editors["k2"].function() == Constant(2.0)
    doc.undo_stack.undo()
    assert doc.model.materials["Plain"].k2 is None
    assert panel.conductivity_kind() == "isotropic" and not panel.is_field_shown("k2")
    assert panel.axis_note.isHidden()
    doc.undo_stack.redo()
    assert panel.kind_combo.currentText() == "Orthotropic"
    doc.edit("drop k2", lambda m: setattr(m.materials["Plain"], "k2", None))
    assert panel.kind_combo.currentText() == "Isotropic"


def test_choosing_orthotropic_copies_k_in_one_undo_step(qtbot, doc) -> None:
    panel = panel_of(qtbot, doc, "Plain")
    before = doc.undo_stack.count()
    panel.kind_combo.activated.emit(panel.kind_combo.findData("orthotropic"))
    mat = doc.model.materials["Plain"]
    assert mat.k2 == Constant(5.0) and mat.k2 == mat.k and mat.k2 is not mat.k
    assert doc.undo_stack.count() == before + 1
    assert panel.kind_combo.currentText() == "Orthotropic" and panel.is_field_shown("k2")
    assert panel.editors["k2"].function() == Constant(5.0)
    doc.undo_stack.undo()
    assert doc.model.materials["Plain"].k2 is None
    assert doc.undo_stack.count() == before + 1 and not doc.undo_stack.canUndo()
    assert panel.kind_combo.currentText() == "Isotropic"


def test_choosing_isotropic_clears_k2_in_one_undo_step(qtbot, doc) -> None:
    panel = panel_of(qtbot, doc, "Grain")
    panel.kind_combo.activated.emit(panel.kind_combo.findData("isotropic"))
    assert doc.model.materials["Grain"].k2 is None
    assert doc.model.materials["Grain"].k == Constant(5.0)
    assert doc.undo_stack.count() == 1
    assert not panel.is_field_shown("k2") and panel.axis_note.isHidden()
    doc.undo_stack.undo()
    assert doc.model.materials["Grain"].k2 == Constant(1.0)
    assert panel.kind_combo.currentText() == "Orthotropic"


def test_editing_k2_changes_only_k2(qtbot, doc) -> None:
    panel = panel_of(qtbot, doc, "Grain")
    editor = panel.editors["k2"]
    editor.value_edit.setText("3")
    editor.value_edit.editingFinished.emit()
    mat = doc.model.materials["Grain"]
    assert mat.k2.value == pytest.approx(3.0) and mat.k == Constant(5.0)
    assert doc.undo_stack.count() == 1


def test_a_library_entry_sets_the_choice(qtbot, doc, user_path) -> None:
    entry = Material(MINE, Constant(12.5), Constant(7000.0), Constant(450.0), k2=Constant(3.0))
    library.save_user_library({MINE: entry}, {}, user_path)
    panel = panel_of(qtbot, doc, "Plain")
    panel.library_combo.setEditText(MINE + USER_SUFFIX)
    panel.use_button.click()
    assert doc.model.materials["Plain"].k2 == Constant(3.0)
    assert panel.kind_combo.currentText() == "Orthotropic" and panel.is_field_shown("k2")
    panel.library_combo.setEditText("Copper (pure)")  # an entry without k2
    panel.use_button.click()
    assert doc.model.materials["Plain"].k2 is None
    assert panel.kind_combo.currentText() == "Isotropic" and not panel.is_field_shown("k2")


def test_the_part_panel_shows_the_material_angle_only_for_orthotropic(qtbot, doc) -> None:
    part = RegionPanel(form_for(RegionAssignment), doc, ("regions", 0))
    qtbot.addWidget(part)
    material = panel_of(qtbot, doc, "Plain")
    assert not part.is_field_shown("material_angle")
    material.kind_combo.activated.emit(material.kind_combo.findData("orthotropic"))
    assert part.is_field_shown("material_angle")
    material.kind_combo.activated.emit(material.kind_combo.findData("isotropic"))
    assert not part.is_field_shown("material_angle")
    doc.undo_stack.undo()
    assert part.is_field_shown("material_angle")

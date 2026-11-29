"""M11.81: a click adds or removes during a pick of several entities (held items 27, 28; C2).

While a pick of several entities runs (the selection field's New and Edit, the Selections
panel's Add and Remove, the nodal history's nodes) the view's clicks toggle; picks of one
entity and browsing keep "a click chooses it". There is no Ctrl+click. The selection
field's strip says what a selection is and its button reads "Create selection".
"""

# ruff: noqa: F811  (the fixture `built_doc` is imported from test_selection_editor)
from __future__ import annotations

from tests.gui.test_selection_editor import FakeView, built_doc  # noqa: F401

from thermalfea import api
from thermalfea.core.forms import form_for
from thermalfea.core.functions import Constant
from thermalfea.gui.pick import manager_for
from thermalfea.gui.property_panels.form import FormPanel
from thermalfea.gui.property_panels.selection_editor import CREATE_TEXT
from thermalfea.model.bcs import FixedTemperature, Stream


class ToggleView(FakeView):
    """Records the click mode the pick manager sets."""

    def __init__(self) -> None:
        super().__init__()
        self.toggles: list[bool] = []

    def set_click_toggles(self, on: bool) -> None:
        self.toggles.append(bool(on))


def test_the_manager_turns_toggling_on_only_for_picks_of_several() -> None:
    view = ToggleView()
    manager = manager_for(view)
    owner = object()
    manager.start(owner, "curve", cancel=lambda: manager.finish(owner), several=True)
    assert view.toggles[-1] is True
    manager.finish(owner)
    assert view.toggles[-1] is False
    single = object()
    manager.start(single, "none", cancel=lambda: manager.finish(single))  # the probe's kind
    assert view.toggles[-1] is False
    manager.finish(single)


def add_fixed_temperature(doc, selection: str = "") -> int:
    doc.edit("bc", lambda m: m.bcs.append(FixedTemperature("FT", selection, T=Constant(300.0))))
    return len(doc.model.bcs) - 1


def test_new_selection_strip_explains_a_selection(qtbot, built_doc) -> None:
    view = ToggleView()
    index = add_fixed_temperature(built_doc)
    panel = FormPanel(form_for(FixedTemperature), built_doc, ("bcs", index), view)
    editor = panel.editors["selection"]
    qtbot.addWidget(panel, before_close_func=lambda _w: editor.cancel_pick())
    assert editor.start_new()
    assert view.toggles[-1] is True
    text = editor.strip.instruction_label.text()
    assert text.startswith("The boundaries you pick are saved as a selection: a named set")
    assert "this load uses and that other loads can reuse" in text
    assert "Click a boundary to add it; click it again to remove it." in text
    assert "Ctrl" not in text
    assert editor.strip.confirm_button.text() == CREATE_TEXT == "Create selection"
    editor.cancel_pick()
    assert view.toggles[-1] is False


def test_list_field_uses_the_same_button_and_its_owner_noun(qtbot, built_doc) -> None:
    built_doc.edit(
        "Add stream",
        lambda m: m.streams.append(
            Stream(
                name="S", fluid="Water", mode="in_plane", walls=[], flow_area=1e-4,
                wetted_perimeter=0.04, cross_section="circular", T_inlet=Constant(300.0),
            )
        ),
    )
    view = ToggleView()
    panel = FormPanel(form_for(Stream), built_doc, ("streams", 0), view)
    walls = panel.editors["walls"]
    qtbot.addWidget(panel, before_close_func=lambda _w: walls.cancel_pick())
    assert walls.start_new()
    assert walls.strip.confirm_button.text() == "Create selection"
    assert "this stream uses and that other streams can reuse" in (
        walls.strip.instruction_label.text()
    )
    walls.cancel_pick()


def test_edit_strip_has_no_ctrl_click(qtbot, built_doc) -> None:
    view = ToggleView()
    tag = sorted(built_doc.built.entities(1))[0]
    built_doc.edit("sel", lambda m: api.select_curves(m, built_doc.built, "base", tags=[tag]))
    index = add_fixed_temperature(built_doc, "base")
    panel = FormPanel(form_for(FixedTemperature), built_doc, ("bcs", index), view)
    editor = panel.editors["selection"]
    qtbot.addWidget(panel, before_close_func=lambda _w: editor.cancel_pick())
    assert editor.start_edit()
    text = editor.strip.instruction_label.text()
    assert text.startswith("Change the boundaries of base in the view.")
    assert "click it again to remove it" in text and "Ctrl" not in text
    assert editor.strip.confirm_button.text() == "Save"
    assert view.toggles[-1] is True
    editor.cancel_pick()

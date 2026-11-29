"""M11.83: Mesh > Clear mesh removes the generated mesh without an undo step."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from thermalfea import api
from thermalfea.gui.document import Document
from thermalfea.gui.mesh_tools import CLEAR_ACTION_ID, attach_mesh_tools
from thermalfea.gui.panels import attach_tree


class FakeView:
    def set_mesh(self, mesh, color_by=None) -> None:
        pass

    def highlight(self, dim, tags) -> None:
        pass


def make_document() -> Document:
    model = api.new_model(name="plate")
    api.Geometry(model).rectangle(0, 0, 1, 0.5)
    model.mesh_settings.global_size = 0.1
    document = Document(model)
    document.set_built(api.build(model))
    return document


@pytest.fixture
def shell(window) -> SimpleNamespace:
    document = make_document()
    view = FakeView()
    tree, _props = attach_tree(window, document, view)
    mesh = attach_mesh_tools(window, document, view)
    return SimpleNamespace(window=window, doc=document, tree=tree, mesh=mesh)


def test_clear_is_disabled_without_a_mesh_and_clear_returns_false(shell) -> None:
    action = shell.window.actions[CLEAR_ACTION_ID]
    assert not action.isEnabled()
    assert shell.mesh.clear() is False
    assert shell.doc.mesh is None


def test_clear_removes_the_mesh_and_marks_results_stale(shell) -> None:
    action = shell.window.actions[CLEAR_ACTION_ID]
    assert shell.mesh.generate()
    assert action.isEnabled()
    assert shell.mesh.clear() is True
    assert shell.doc.mesh is None
    assert shell.doc.mesh_stale is True
    assert shell.doc.results_stale is True
    assert not action.isEnabled()


def test_clear_is_not_an_undo_step_and_keeps_modified(shell) -> None:
    assert shell.mesh.generate()
    steps = shell.doc.undo_stack.count()
    modified = shell.doc.modified
    assert shell.mesh.clear() is True
    assert shell.doc.undo_stack.count() == steps
    assert shell.doc.modified == modified


def test_tree_mesh_line_says_not_meshed_after_clear(shell) -> None:
    assert shell.mesh.generate()
    assert shell.tree.section_item("mesh").text(1) != ""
    assert shell.mesh.clear() is True
    assert shell.tree.section_item("mesh").text(1).endswith("not meshed")


def test_generate_again_after_clear(shell) -> None:
    assert shell.mesh.generate()
    assert shell.mesh.clear() is True
    assert shell.mesh.generate() is True
    assert shell.doc.mesh is not None
    assert shell.window.actions[CLEAR_ACTION_ID].isEnabled()

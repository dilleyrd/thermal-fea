"""The mouse wheel scrolls the panel, not the field under the cursor (C14, M11.80)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QScrollArea,
    QSlider,
    QSpinBox,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from thermalfea.gui.wheel import WheelGuard, install_wheel_guard


@pytest.fixture(autouse=True)
def guard(qtbot) -> WheelGuard:
    return install_wheel_guard(QApplication.instance())


def wheel(target: QWidget, delta: int = -120) -> QWheelEvent:
    """Send a real wheel event to ``target`` and return it."""
    pos = QPointF(3, 3)
    event = QWheelEvent(
        pos,
        target.mapToGlobal(pos.toPoint()).toPointF(),
        QPoint(0, 0),
        QPoint(0, delta),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(target, event)
    return event


def panel(qtbot, *fields: QWidget) -> QScrollArea:
    """A scroll area whose content is taller than its viewport, holding ``fields``."""
    content = QWidget()
    layout = QVBoxLayout(content)
    for field in fields:
        layout.addWidget(field)
    filler = QWidget()
    filler.setMinimumHeight(1500)
    layout.addWidget(filler)
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(content)
    area.resize(300, 300)
    qtbot.addWidget(area)
    area.show()
    qtbot.waitExposed(area)
    assert area.verticalScrollBar().maximum() > 0
    return area


def focus(qtbot, area: QScrollArea, field: QWidget) -> None:
    area.activateWindow()
    field.setFocus()
    qtbot.waitUntil(field.hasFocus, timeout=2000)


def test_install_is_once(guard):
    assert install_wheel_guard(QApplication.instance()) is guard


def test_closed_combo_keeps_choice_and_panel_scrolls(qtbot):
    combo = QComboBox()
    combo.addItems(["Linear", "Quadratic"])
    area = panel(qtbot, combo)
    wheel(combo, -120)
    assert combo.currentIndex() == 0
    assert area.verticalScrollBar().value() > 0


def test_combo_without_scroll_area_is_ignored(qtbot):
    combo = QComboBox()
    combo.addItems(["Linear", "Quadratic"])
    qtbot.addWidget(combo)
    combo.show()
    wheel(combo, -120)
    assert combo.currentIndex() == 0


def test_open_combo_list_is_not_blocked(qtbot, guard):
    combo = QComboBox()
    combo.addItems([f"item {i}" for i in range(40)])
    area = panel(qtbot, combo)
    combo.showPopup()
    qtbot.waitUntil(combo.view().isVisible, timeout=2000)
    event = wheel(combo.view().viewport(), -120)
    assert guard.eventFilter(combo.view().viewport(), event) is False
    assert guard.eventFilter(combo, event) is False  # an open combo is left alone
    assert area.verticalScrollBar().value() == 0
    combo.hidePopup()


def test_unfocused_spin_box_keeps_value_and_panel_scrolls(qtbot):
    spin = QSpinBox()
    spin.setRange(0, 100)
    spin.setValue(5)
    area = panel(qtbot, spin)
    wheel(spin, -120)
    assert spin.value() == 5
    assert area.verticalScrollBar().value() > 0
    assert spin.focusPolicy() == Qt.FocusPolicy.StrongFocus


def test_wheel_over_spin_box_line_edit_does_not_change_it(qtbot):
    spin = QDoubleSpinBox()
    spin.setValue(1.0)
    area = panel(qtbot, spin)
    wheel(spin.lineEdit(), -120)
    assert spin.value() == 1.0
    assert area.verticalScrollBar().value() > 0


def test_focused_spin_box_steps(qtbot):
    spin = QSpinBox()
    spin.setRange(0, 100)
    spin.setValue(5)
    area = panel(qtbot, spin)
    focus(qtbot, area, spin)
    wheel(spin, 120)
    assert spin.value() == 6
    assert area.verticalScrollBar().value() == 0


def test_unfocused_slider_is_redirected_and_focused_slider_moves(qtbot):
    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setRange(0, 100)
    slider.setValue(50)
    area = panel(qtbot, slider)
    wheel(slider, -120)
    assert slider.value() == 50
    assert area.verticalScrollBar().value() > 0
    area.verticalScrollBar().setValue(0)
    focus(qtbot, area, slider)
    wheel(slider, -120)
    assert slider.value() != 50
    assert area.verticalScrollBar().value() == 0


def test_tree_keeps_its_wheel(qtbot):
    tree = QTreeWidget()
    for i in range(200):
        QTreeWidgetItem(tree, [f"row {i}"])
    tree.resize(200, 150)
    qtbot.addWidget(tree)
    tree.show()
    qtbot.waitExposed(tree)
    wheel(tree.viewport(), -120)
    assert tree.verticalScrollBar().value() > 0

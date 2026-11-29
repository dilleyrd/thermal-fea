"""The mouse wheel scrolls the panel, not the field under the cursor (convention C14, M11.80).

One application-wide event filter, :class:`WheelGuard`, installed by
:func:`install_wheel_guard` (``create_app`` does it), covers every panel and dialog without
editing them.

The rule
--------
* A ``QComboBox`` whose list is not open does not receive the wheel. The wheel goes to the
  vertical scroll bar of the nearest ``QAbstractScrollArea`` above it (the panel scrolls), or
  is dropped when there is none. An open list is a separate widget (the combo's popup view),
  which the filter does not touch, so it scrolls as usual.
* A ``QAbstractSpinBox`` or ``QAbstractSlider`` (a scroll bar excepted) takes the wheel only
  while it, or for a spin box its line edit, has the keyboard focus; otherwise the wheel is
  redirected as above.
* Everything else (the view's zoom, trees, tables, lists, plain scroll areas) is untouched.

Focus
-----
The wheel alone must never give a field the focus, or the second turn would change it. The
filter sets ``Qt.FocusPolicy.StrongFocus`` (click or Tab only) on every such widget the first
time it sees it: on its ``Polish`` event, which every widget gets before it is first shown,
and again on its first wheel event for a widget that was already polished.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QAbstractSlider,
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QLineEdit,
    QScrollBar,
    QWidget,
)

__all__ = ["WheelGuard", "install_wheel_guard"]

_guard: WheelGuard | None = None


def _guarded(obj: QObject) -> bool:
    """Whether ``obj`` is a field the wheel must not change unasked."""
    if isinstance(obj, QScrollBar):
        return False
    return isinstance(obj, QComboBox | QAbstractSpinBox | QAbstractSlider)


def _has_focus(widget: QWidget) -> bool:
    if widget.hasFocus():
        return True
    if isinstance(widget, QAbstractSpinBox):
        edit = widget.lineEdit()
        return edit is not None and edit.hasFocus()
    return False


def _scroll_bar_above(widget: QWidget):
    """Vertical scroll bar of the nearest scroll area above ``widget``, or ``None``."""
    parent = widget.parentWidget()
    while parent is not None:
        if isinstance(parent, QAbstractScrollArea):
            return parent.verticalScrollBar()
        parent = parent.parentWidget()
    return None


class WheelGuard(QObject):
    """Application-wide event filter implementing convention C14 (see the module docstring)."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        """Redirect or keep the wheel as the module docstring says.

        Parameters
        ----------
        watched : QObject
            The receiver of the event.
        event : QEvent
            The event.

        Returns
        -------
        bool
            ``True`` when the wheel event was consumed (dropped or redirected).
        """
        kind = event.type()
        if kind == QEvent.Type.Polish:
            if _guarded(watched):
                self._strong_focus(watched)
            return False
        if kind != QEvent.Type.Wheel:
            return False
        if isinstance(watched, QLineEdit) and _guarded(watched.parent()):
            watched = watched.parent()  # the field's own line edit counts as the field
        if not _guarded(watched):
            return False
        self._strong_focus(watched)
        if isinstance(watched, QComboBox):
            if watched.view().isVisible():  # list open: the wheel is the list's
                return False
        elif _has_focus(watched):
            return False
        bar = _scroll_bar_above(watched)
        if bar is not None and isinstance(event, QWheelEvent):
            copy = QWheelEvent(
                event.position(),
                event.globalPosition(),
                event.pixelDelta(),
                event.angleDelta(),
                event.buttons(),
                event.modifiers(),
                event.phase(),
                event.inverted(),
            )
            QApplication.sendEvent(bar, copy)
        return True

    @staticmethod
    def _strong_focus(widget: QObject) -> None:
        if isinstance(widget, QWidget) and widget.focusPolicy() != Qt.FocusPolicy.StrongFocus:
            widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)


def install_wheel_guard(app: QApplication) -> WheelGuard:
    """Install the application-wide wheel filter once.

    Parameters
    ----------
    app : QApplication
        The application.

    Returns
    -------
    WheelGuard
        The installed guard; a second call returns the same one.
    """
    global _guard
    if _guard is None or _guard.parent() is not app:
        _guard = WheelGuard(app)
        app.installEventFilter(_guard)
    return _guard

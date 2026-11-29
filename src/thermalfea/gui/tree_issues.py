"""The to-do checklist in the model tree (convention C13, held items 26 and 32, M11.84).

Replaces the warning marks of M11.78. A column of dots, drawn in front of the summary text
(column 1), works as a checklist of what a solve needs (:mod:`thermalfea.gui.checklist`):

* the steps Geometry, Parts, Mesh, Loads & Boundary Conditions, Initial Condition
  (transient only) and Results carry a **yellow ring** while still to do and a **green
  disc** once done;
* a **red disc** marks a mistake on one of the user's own items (a load with an empty
  selection, a material with a property not set): on that item only, never on a section
  that merely holds items. The settings items Mesh, Initial Condition and Analysis
  Settings are the user's own items, so a mistake in them turns their dot red.

Each dot's tooltip says what is still to do, what is done, or what is wrong, above the
item's summary.

When it runs
------------
A single-shot timer (:data:`DEBOUNCE_MS`) restarted on every change of the model, the
build, the mesh, the results or their staleness validates the document
(:func:`~thermalfea.gui.checklist.findings`), so typing does not validate on every
keystroke. The same findings refresh the Issues list (held item 32), so the tree and the
list never disagree. A failure of the validation leaves no red dots; it never reaches the
user from here.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWidgets import QTreeWidgetItem

from thermalfea.gui.checklist import (
    Step,
    blank_icon,
    dot_icon,
    findings,
    shown_issues,
)
from thermalfea.gui.issues import address_for_issue
from thermalfea.gui.tree import SECTION_OBJECTS
from thermalfea.model.validate import Issue

if TYPE_CHECKING:
    from thermalfea.gui.document import Document
    from thermalfea.gui.issues import IssuePanel
    from thermalfea.gui.main_window import MainWindow
    from thermalfea.gui.tree import ModelTree

#: Milliseconds the model must stay unchanged before it is validated.
DEBOUNCE_MS = 300
#: Column of the dots (in front of the summary text).
DOT_COLUMN = 1
_SETTINGS_SECTION = {address: key for key, address in SECTION_OBJECTS.items()}


class TreeIssueController(QObject):
    """Validates after a pause, puts the checklist dots on the tree and fills the Issues list.

    Parameters
    ----------
    document : Document
    tree : ModelTree
    parent : QObject, optional
    issue_panel : IssuePanel, optional
        The Issues list to refresh with the same findings.

    Attributes
    ----------
    issues : list of Issue
        The issues of the last validation (empty after a failure).
    steps : list of Step
        The checklist of the last validation.
    timer : QTimer
        The single-shot debounce timer.
    """

    def __init__(
        self,
        document: Document,
        tree: ModelTree,
        parent: QObject | None = None,
        issue_panel: IssuePanel | None = None,
    ) -> None:
        super().__init__(parent)
        self.document = document
        self.tree = tree
        self.issue_panel = issue_panel
        self.issues: list[Issue] = []
        self.steps: list[Step] = []
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(DEBOUNCE_MS)
        self.timer.timeout.connect(self.refresh)
        for signal in (document.model_changed, document.geometry_built, document.mesh_changed,
                       document.results_changed, document.stale_changed):
            signal.connect(self.schedule)
        # new items on a rebuild, new summary tooltips on a refresh: put the dots back at once
        tree.rebuilt.connect(self.apply)
        tree.summaries_refreshed.connect(self.apply)
        self.schedule()

    def schedule(self) -> None:
        """(Re)start the debounce timer."""
        self.timer.start()

    def refresh(self) -> None:
        """Validate now, put the dots on the tree and refresh the Issues list."""
        self.timer.stop()
        self.issues, self.steps = findings(self.document)
        self.apply()
        if self.issue_panel is not None:
            self.issue_panel.set_findings(shown_issues(self.issues), self.steps)

    def step(self, key: str) -> Step | None:
        """The step of section ``key``, if it has one."""
        return next((s for s in self.steps if s.key == key), None)

    def apply(self) -> None:
        """Put the dots of the last run on the current items (and take the others off)."""
        tree = self.tree
        dots: dict[int, tuple[QTreeWidgetItem, str, list[str]]] = {}
        for s in self.steps:
            item = self._section(s.key)
            if item is not None:
                state = "done" if s.done else "todo"
                dots[id(item)] = (item, state, [("Done: " if s.done else "To do: ") + s.text])
        for issue in shown_issues(self.issues):
            item = self._item_of(issue)
            if item is None:
                continue
            line = f"{issue.severity}: {issue.message}"
            if id(item) in dots and dots[id(item)][1] == "mistake":
                dots[id(item)][2].append(line)
            else:
                dots[id(item)] = (item, "mistake", [line])
        blocked = tree.blockSignals(True)  # setIcon/setToolTip must not look like a rename
        try:
            self._walk(dots)
        finally:
            tree.blockSignals(blocked)

    # ------------------------------------------------------------------ internals
    def _section(self, key: str) -> QTreeWidgetItem | None:
        try:
            return self.tree.section_item(key)
        except KeyError:
            return None

    def _item_of(self, issue: Issue) -> QTreeWidgetItem | None:
        """The user's own item an issue is about; ``None`` for a section of items."""
        address = address_for_issue(self.document.model, issue)
        if address is None or address[0] == "section":
            return None
        key = _SETTINGS_SECTION.get(tuple(address))
        if key is not None:  # Mesh, Initial Condition, Analysis Settings
            return self._section(key)
        return self.tree.item_for(address)

    def _walk(self, dots: dict[int, tuple[QTreeWidgetItem, str, list[str]]]) -> None:
        def walk(item: QTreeWidgetItem) -> None:
            entry = dots.get(id(item))
            summary = item.text(DOT_COLUMN)
            if entry is None:
                item.setIcon(DOT_COLUMN, blank_icon())
                item.setToolTip(DOT_COLUMN, summary)
            else:
                _item, state, lines = entry
                item.setIcon(DOT_COLUMN, dot_icon(state))  # type: ignore[arg-type]
                item.setToolTip(DOT_COLUMN, "\n".join([*lines, summary] if summary else lines))
            for i in range(item.childCount()):
                walk(item.child(i))

        for i in range(self.tree.topLevelItemCount()):
            walk(self.tree.topLevelItem(i))

    # ------------------------------------------------------------------ queries
    def state_of(self, item: QTreeWidgetItem) -> str | None:
        """``"todo"``, ``"done"``, ``"mistake"`` or ``None``: the dot an item carries."""
        key = item.icon(DOT_COLUMN).cacheKey()
        for state in ("todo", "done", "mistake"):
            if key == dot_icon(state).cacheKey():  # type: ignore[arg-type]
                return state
        return None


def attach_tree_issues(
    window: MainWindow, document: Document, tree: ModelTree
) -> TreeIssueController:
    """Put the checklist dots on the tree (C13) and refresh the Issues list with them when
    the window has one (attach it after :func:`~thermalfea.gui.solve_tools.attach_solve`);
    lives as long as ``window``."""
    dock = getattr(window, "issues_dock", None)
    panel = dock.widget() if dock is not None else None
    controller = TreeIssueController(
        document, tree, window, issue_panel=panel if hasattr(panel, "set_findings") else None
    )
    window.tree_issues = controller  # type: ignore[attr-defined]
    return controller

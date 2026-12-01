"""Screenshots of the oil-cooler example's window steps (examples/oil_cooler/README.md, 7).

Builds the real application offscreen, follows section 7 "Building the model in the window"
of the README step by step through the same entry points a user action reaches (menu
actions, tree context actions, panel widgets, the dialogs, clicks and wheel turns in the
view, the pick strip), and saves a PNG of the window (or of a panel, dialog or chart) at
each step. It reuses the helpers of ``walkthrough_screenshots.py``. The model files and the
results are written to ``build/oil-cooler-screenshots`` (removed at the end).

Usage (project virtual environment)::

    .venv\\Scripts\\python.exe scripts\\oil_cooler_screenshots.py [OUTPUT_FOLDER]

The default output folder is ``examples/oil_cooler/img``. The numbers of the README are
checked and printed (a ``MISMATCH`` line where they differ); where the window does not do
what the README says, a line starting with ``NOTE:`` is printed.
"""

from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import walkthrough_screenshots as ws  # noqa: E402
from matplotlib.backend_bases import MouseEvent  # noqa: E402
from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QPushButton,
    QScrollArea,
    QToolButton,
    QWidget,
)

from thermalfea.gui.history_tools import HistoryPanel  # noqa: E402
from thermalfea.post.flow import stream_summary  # noqa: E402
from thermalfea.post.results import Results  # noqa: E402

DEFAULT_OUT = ws.ROOT / "examples" / "oil_cooler" / "img"

# README values
R_IN = 0.0051054
R_WALL = 0.0012446
R_OUT = R_IN + R_WALL
R_MID = R_IN + 0.5 * R_WALL
LENGTH = 2.0


class OilWalk(ws.Walk):
    """``Walk`` with a status line that never shows the temporary folder, and view helpers."""

    def wait_until(self, condition: Any, what: str) -> None:
        """Wait for a background job, letting its thread run.

        ``QTest.qWait`` keeps the Python lock while it sleeps, which starves a solver thread
        (the start-up solve then takes half an hour instead of half a minute); here the wait
        is a Python sleep between two rounds of events.
        """
        start = time.monotonic()
        while not condition() and time.monotonic() - start < ws.WAIT / 1000:
            QApplication.processEvents()
            time.sleep(0.005)
        if not condition():
            raise RuntimeError(f"timed out waiting for {what}")

    def clear_temp_status(self) -> None:
        bar = self.ctx.window.statusBar()
        message = bar.currentMessage()
        if str(self.work) in message:
            print("status message with the work folder (cleared):", message)
            bar.clearMessage()

    def shot(self, name: str, widget: QWidget | None = None, **kwargs: Any) -> None:
        self.clear_temp_status()
        super().shot(name, widget, **kwargs)

    def check(self, label: str, actual: float, expected: float, decimals: int) -> None:
        text = f"{actual:.{decimals}f}"
        want = f"{expected:.{decimals}f}"
        print(f"CHECK {label}: {text} (README {want})")
        if text != want:
            print(f"MISMATCH {label}: window gives {text}, README says {want}")

    def check_text(self, label: str, actual: str, expected: str) -> None:
        print(f"CHECK {label}: {actual!r} (README {expected!r})")
        if actual != expected:
            print(f"MISMATCH {label}: window gives {actual!r}, README says {expected!r}")

    # -------------------------------------------------------------- the view, by mouse
    def _mouse(self, name: str, px: float, py: float, button: Any = None, step: float = 0) -> None:
        canvas = self.ctx.view.canvas
        MouseEvent(name, canvas, px, py, button=button, step=step)._process()

    def zoom_to(self, z0: float, z1: float, r: float = R_MID) -> None:
        """Wheel turns and a middle-button drag until z0..z1 fills the view, around ``r``."""
        view = self.ctx.view
        ax = view.axes
        box = ax.bbox
        cx, cy = box.x0 + box.width / 2, box.y0 + box.height / 2
        for _ in range(200):
            lo, hi = ax.get_ylim()
            if hi - lo <= 1.15 * (z1 - z0):
                break
            self._mouse("scroll_event", cx, cy, button="up", step=1)
        self.settle()
        (xl0, xl1), (yl0, yl1) = ax.get_xlim(), ax.get_ylim()
        dx = (0.5 * (xl0 + xl1) - r) * box.width / (xl1 - xl0)
        dy = (0.5 * (yl0 + yl1) - 0.5 * (z0 + z1)) * box.height / (yl1 - yl0)
        self._mouse("button_press_event", cx, cy, button=2)
        self._mouse("motion_notify_event", cx + dx, cy + dy, button=2)
        self._mouse("button_release_event", cx + dx, cy + dy, button=2)
        self.settle()
        print(f"view limits: r {ax.get_xlim()}, z {ax.get_ylim()}")

    def scroll_top(self, widget: QWidget) -> None:
        """Scroll the Properties dock so that ``widget`` is at the top of it."""
        area = widget.parentWidget()
        while area is not None and not isinstance(area, QScrollArea):
            area = area.parentWidget()
        if isinstance(area, QScrollArea):
            inner = area.widget()
            y = widget.mapTo(inner, QPoint(0, 0)).y()
            area.verticalScrollBar().setValue(max(y - 30, 0))
        self.settle()

    def results_file(self) -> Path:
        path = self.ctx.document.results_path
        if path is None:
            raise RuntimeError("no results file")
        return Path(path)


def section_titles(walk: OilWalk, panel: Any, wanted: list[str], where: str) -> None:
    have = list(panel.sections)
    print(f"{where} boxes:", have)
    for title in wanted:
        if title not in have:
            walk.note(f"README names the box {title!r} in {where}; the window has {have}")


def combo_texts(combo: Any) -> list[str]:
    return [combo.itemText(i) for i in range(combo.count())]


def steps(walk: OilWalk, work: Path) -> None:
    ctx = walk.ctx
    window = ctx.window

    # ------------------------------------------------------------------ 7.1
    walk.trigger("file.new")
    panel = walk.open_panel(("solution",))
    print("Analysis Settings, Geometry type choices:", combo_texts(panel.analysis_combo))
    index = panel.analysis_combo.findData("axisymmetric")
    panel.analysis_combo.setCurrentIndex(index)
    panel.analysis_combo.activated.emit(index)
    walk.settle()
    walk.open_panel(("solution",))
    print("Model dock title:", window.model_dock.windowTitle())
    walk.check_text(
        "dock title", window.model_dock.windowTitle(), "Model — Untitled · axisymmetric · K"
    )
    walk.shot("gui-01-axisymmetric.png")

    # ------------------------------------------------------------------ 7.2
    dialog = walk.rectangle(R_IN, 0.0, R_WALL, LENGTH)
    walk.shot("gui-02-rectangle-dialog.png", dialog)
    walk.accept_rectangle(dialog)
    walk.trigger("view.fit")
    print("status after the rebuild:", walk.status())
    walk.trigger("view.stretch.x10")
    walk.zoom_to(0.0, 0.03)
    walk.shot("gui-03b-geometry-zoom.png")
    walk.print_tree("after the rectangle")

    # whole tube, stretched, for the picks
    walk.trigger("view.stretch.x100")
    walk.trigger("view.fit")

    # ------------------------------------------------------------------ 7.3
    tree = ctx.tree
    dialogs = []
    for _ in range(2):
        walk.tree_action("folded", ("add_stream", None))
        dialogs.append(tree.stream_dialog)
    print("open New stream dialogs:", [d.windowTitle() for d in dialogs if d.isVisible()])
    if len(dialogs) != 2 or dialogs[0] is dialogs[1]:
        walk.note("two Add stream actions did not give two different New stream dialogs")
    oil_dialog, water_dialog = dialogs

    def fill(dialog: Any, fluid: str, area: str, perimeter: str, cross: str, ratio: str,
             inlet: str) -> None:
        print("Fluid choices:", combo_texts(dialog.fluid_box)[:12], "...")
        print("Cross-section choices:", combo_texts(dialog.cross_box))
        index = dialog.fluid_box.findText(fluid)
        if index < 0:
            walk.note(f"README says Fluid {fluid!r}; the window offers "
                      f"{combo_texts(dialog.fluid_box)}")
            raise RuntimeError(f"no fluid {fluid!r}")
        dialog.fluid_box.setCurrentIndex(index)
        dialog.flow_area_edit.setText(area)
        dialog.wetted_edit.setText(perimeter)
        index = dialog.cross_box.findData(cross)
        dialog.cross_box.setCurrentIndex(index)
        dialog.diameter_ratio_edit.setText(ratio)
        dialog.inlet_edit.setText(inlet)
        walk.settle()

    fill(oil_dialog, "Engine Oil (Unused)", "8.1886e-05", "0.032078", "circular", "", "350")
    water_dialog.hide()  # only to keep the two grabs apart; shown again below
    walk.shot("gui-04a-new-stream-oil.png", oil_dialog)
    water_dialog.show()
    fill(water_dialog, "Water", "1.8748e-04", "0.10273", "annulus_inner", "0.635", "290")
    walk.shot("gui-04b-new-stream-water.png", water_dialog)
    print("Cross-section texts:", combo_texts(water_dialog.cross_box))
    water_text = water_dialog.cross_box.currentText()
    if "inner surface heated" not in water_text:
        walk.note(f"README says the cross-section 'Annulus, inner surface heated'; "
                  f"the window shows {water_text!r}")
    for dialog in (oil_dialog, water_dialog):
        if not dialog.submit():
            raise RuntimeError(f"New stream refused: {dialog.message_label.text()}")
        walk.settle()
    streams = ctx.document.model.streams
    print("streams after Create:", [(s.name, s.fluid, s.cross_section) for s in streams])
    if [s.name for s in streams] != ["Stream 1", "Stream 2"]:
        walk.note(f"README says the streams are 'Stream 1' and 'Stream 2'; the window "
                  f"made {[s.name for s in streams]}")
    walk.print_tree("two streams")
    tree.rename(("streams", 0), "Oil")
    tree.rename(("streams", 1), "Water")
    walk.settle()

    def stream_steps(index: int, wall_name: str, r: float, flow: str, path: str) -> None:
        address = ("streams", index)
        panel = walk.open_panel(address)
        section_titles(walk, panel, ["Fluid and flow", "Path", "Heat-transfer coefficient"],
                       "the stream panel")
        walk.print_panel(f"stream {index}")
        walk.new_selection(panel, "walls", [(r, 1.0)], wall_name)
        editor = walk.open_panel(address).editors["mass_flow"]
        print("mass flow modes:", combo_texts(editor.mode_combo),
              "| mode on open:", editor.mode_combo.currentText(),
              "| number box enabled:", editor.value_edit.isEnabled())
        if "From network" not in combo_texts(editor.mode_combo):
            walk.note("README says the mass-flow mode box starts on 'From network'; "
                      f"the window offers {combo_texts(editor.mode_combo)}")
        walk.set_function(address, "mass_flow", flow)
        walk.enter(walk.open_panel(address).editors["path"], path)
        walk.settle()
        stream = ctx.document.model.streams[index]
        print(f"stream {stream.name}: walls {stream.walls} mass_flow {stream.mass_flow} "
              f"path {stream.path} mode {stream.mode} n_cells {stream.n_cells}")
        if stream.mode != "in_plane":
            walk.note("README says Mode stays 'Along a path in the plane'; the window has "
                      f"{stream.mode!r}")

    def wall_shot(index: int, wall_name: str, file_name: str) -> None:
        """The panel with the wall highlighted: the pencil of the wall's entry starts an edit
        of its entities, which draws the highlight; the edit is cancelled afterwards."""
        address = ("streams", index)
        walk.open_panel(address)
        editor = walk.panel().editors["walls"]
        selection = ctx.document.model.selections[wall_name]
        # an internal read, only to decide the NOTE: the entities the view has highlighted
        shown = sorted(ctx.view._sel_tags)
        print(f"entities highlighted when the panel of stream {index} opens:", shown,
              "| the wall's:", selection.tags)
        if not shown:
            walk.note(
                "README 7.3 says the selected wall is highlighted in the view; on opening the "
                "stream's panel nothing is highlighted (the pencil of the Walls entry shows it)"
            )
        button = next(
            b for b in editor.findChildren(QToolButton)
            if b.toolTip() == f"Edit the entities of {wall_name}"
        )
        button.click()
        walk.settle()
        print("edit strip:", editor.strip.instruction_label.text().replace("\n", " / "),
              "| selection:", selection.tags)
        # a taller Properties dock, so the mass flow and path rows show below the strip
        walk.layout_docks(tree=200, props=620)
        walk.scroll_top(editor)
        walk.shot(file_name)
        walk.layout_docks()
        editor.strip.cancel_button.click()
        walk.settle()

    stream_steps(0, "oil wall", R_IN, "0.002", f"{R_IN}, 0; {R_IN}, 2")
    wall_shot(0, "oil wall", "gui-05-stream-oil.png")
    stream_steps(1, "water wall", R_OUT, "0.003", "0.00635, 2; 0.00635, 0")
    wall_shot(1, "water wall", "gui-06-stream-water.png")

    # ------------------------------------------------------------------ 7.4
    walk.tree_action("loads", ("add_bc", "adiabatic"))
    walk.new_selection(
        ctx.properties.panel, "selection", [(R_MID, 0.0), (R_MID, LENGTH)], "tube ends"
    )
    print("tube ends:", ctx.document.model.selections.get("tube ends"))

    walk.tree_action("materials", ("add_material", None))
    material = next(iter(ctx.document.model.materials))
    panel = walk.open_panel(("materials", material))
    panel.library_combo.setEditText("Copper (pure)")
    walk.settle()
    panel.use_button.click()
    walk.settle()
    print("material:", material, "| summary:", ctx.tree.item_for(("materials", material)).text(1),
          "| kind:", panel.kind_combo.currentText(), "| k:", panel.editors["k"].function())
    walk.print_panel("material")
    walk.shot("gui-07-material.png")

    walk.tree_action("regions", ("add_region", None))
    walk.new_selection(ctx.properties.panel, "selection", [(R_MID, 1.0)], "tube")
    walk.choose(("regions", 0), "material", material)
    tree.rename(("regions", 0), "Tube")
    walk.settle()
    walk.open_panel(("regions", 0))
    walk.print_panel("part")
    walk.shot("gui-08-part.png")

    # ------------------------------------------------------------------ 7.5
    panel = walk.open_panel(("mesh_settings",))
    section_titles(walk, panel, ["Element type", "Element size", "Structured mesh"], "Mesh")
    print("Element shape choices:", combo_texts(panel.editors["element_shape"]))
    walk.choose(("mesh_settings",), "element_shape", "quad")
    walk.set_number(("mesh_settings",), "global_size", "0.01")
    panel = walk.open_panel(("mesh_settings",))
    structured = panel.editors["structured_surfaces"]
    structured.choose("tube")
    print("structured parts pending:", structured.has_pending(), "|",
          structured.pending_label.text())
    structured.update()
    walk.settle()
    print("structured parts:", ctx.document.model.mesh_settings.structured_surfaces)
    table = panel.editors["curve_divisions"]
    print("division table buttons:", [b.text() for b in table.findChildren(QPushButton)])
    for name, count in (("oil wall", "200"), ("water wall", "200"), ("tube ends", "4")):
        row = table.add_row()
        combo = table.row_widgets(row).combo
        print("row choices:", combo_texts(combo))
        combo.setCurrentIndex(combo.findData(name))
        combo.activated.emit(combo.currentIndex())
        edits = table.row_widgets(row).edits
        edits[0].setText(count)
        edits[0].returnPressed.emit()
        walk.settle()
    print("divisions:", ctx.document.model.mesh_settings.curve_divisions)
    print("mesh settings:", ctx.document.model.mesh_settings)
    ws.generate_mesh(walk)
    status = walk.status()
    print("mesh status:", status)
    walk.check_text("mesh status", status, "Mesh generated: 1005 nodes, 800 elements")
    walk.open_panel(("mesh_settings",))
    walk.trigger("view.stretch.x10")
    walk.zoom_to(0.0, 0.05)
    walk.shot("gui-09-mesh.png")
    walk.print_panel("Mesh")
    walk.trigger("view.stretch.x100")
    walk.trigger("view.fit")

    # tree before the solve: a tall tree so that every row is in view
    walk.print_tree("before the solve")
    ctx.tree.clearSelection()
    walk.layout_docks(tree=700, props=200)
    walk.shot("gui-10-tree-before-solve.png", tree_top=True)
    walk.layout_docks()

    # ------------------------------------------------------------------ 7.6
    steady = work / "oil-cooler.tfea"
    ctx.files.choose_save = lambda _parent, _suggested: str(steady)
    walk.trigger("file.save_as")
    print("saved:", ctx.document.path, "| title:", window.windowTitle())
    walk.trigger("solve.validate")
    walk.check_text("validate", walk.status(), "Validation: no issues")
    ws.solve(walk)
    print("dock title:", window.model_dock.windowTitle())
    ctx.tree.select_address(("result", "Temperature 1"))
    walk.settle()
    if walk.panel() is None:
        walk.note("README says the result item panel is shown; no panel for Temperature 1")
    walk.print_panel("result item")
    walk.print_tree("after the steady solve")
    walk.shot("gui-14-result-panel.png")

    results = Results(walk.results_file())
    temp = results.temperature()
    rows = {r.name: r for r in stream_summary(results, -1)}
    print("steady summary:", rows)
    walk.check("oil outlet [K]", rows["Oil"].T_out, 321.781, 3)
    walk.check("water outlet [K]", rows["Water"].T_out, 299.517, 3)
    heat = max(abs(rows["Oil"].heat), abs(rows["Water"].heat))
    walk.check("heat [W]", heat, 119.537, 3)
    print("heat oil / water:", rows["Oil"].heat, rows["Water"].heat)
    walk.check("copper max [K]", float(temp.max()), 303.35, 2)
    walk.check("copper min [K]", float(temp.min()), 292.82, 2)

    walk.trigger("results.flow")
    flow = ctx.flow.flow_window
    flow.table.selectRow([r.name for r in flow.rows].index("Oil"))
    walk.settle(200)
    print("flow results rows:", [flow.row_texts(r) for r in flow.rows])
    walk.shot("gui-12-flow-results.png", flow)
    flow.plot_button.click()
    walk.settle(400)
    walk.shot("gui-13-stream-plot-oil.png", flow.plot_windows[-1])
    flow.hide()
    for chart in list(flow.plot_windows):
        chart.hide()

    # ------------------------------------------------------------------ 7.7
    startup = work / "oil-cooler-startup.tfea"
    ctx.files.choose_save = lambda _parent, _suggested: str(startup)
    walk.trigger("file.save_as")
    print("saved:", ctx.document.path)
    panel = walk.open_panel(("solution",))
    walk.choose(("solution",), "kind", "transient")
    panel = walk.open_panel(("solution",))
    section_titles(walk, panel, ["Time", "Time stepping", "Results to store"],
                   "Analysis Settings (transient)")
    walk.set_number(("solution",), "end_time", "120")
    walk.set_number(("solution",), "dt_max", "0.25")
    walk.set_number(("solution",), "initial_dt", "0.02")
    print("Output steps choices:", combo_texts(panel.editors["output"]))
    walk.choose(("solution",), "output", "every_n")
    panel = walk.open_panel(("solution",))
    every = [n for n in panel.editors if "every" in n]
    print("every-n editors:", every)
    walk.set_number(("solution",), every[0], "1")
    panel = walk.open_panel(("solution",))
    more = panel.sections["Time stepping"].more
    if more is not None:
        more.set_open(True)
    walk.settle()
    print("solution:", ctx.document.model.solution)
    walk.print_panel("Analysis Settings, transient")
    walk.shot("gui-15-analysis-transient.png")
    if more is not None:
        more.set_open(False)

    ic = walk.open_panel(("initial_condition",))
    print("Initial Condition kinds:", combo_texts(ic.editors["kind"]))
    walk.choose(("initial_condition",), "kind", "from_results")
    ic = walk.open_panel(("initial_condition",))
    h5 = Path(str(steady) + ".h5")
    print("steady results file:", h5.exists(), "| document's:", walk.results_file().name)
    ic.choose_open = lambda _parent, _caption, _filter: str(h5)
    ic.browse_button.click()
    walk.settle()
    print("initial condition:", ctx.document.model.initial_condition)
    walk.print_panel("Initial Condition")
    walk.shot("gui-16-initial-condition.png")

    address = ("streams", 0)
    editor = walk.open_panel(address).editors["T_inlet"]
    print("T_inlet modes:", combo_texts(editor.mode_combo))
    editor.mode_combo.setCurrentIndex(editor.mode_combo.findData("table"))
    walk.settle()
    print("table variable choices:", combo_texts(editor.variable_combo),
          "| extrapolation:", combo_texts(editor.extrapolate_combo))
    editor.variable_combo.setCurrentIndex(editor.variable_combo.findData("t"))
    editor.variable_combo.activated.emit(editor.variable_combo.currentIndex())
    editor.extrapolate_combo.setCurrentIndex(editor.extrapolate_combo.findData("hold"))
    editor.extrapolate_combo.activated.emit(editor.extrapolate_combo.currentIndex())
    grid = editor.grid
    print("grid rows after the switch to Table:", grid.rowCount(),
          [[grid.item(r, c).text() for c in range(2)] for r in range(grid.rowCount())])
    if grid.rowCount() == 0:
        editor.add_row()
    grid.item(0, 0).setText("0")
    grid.item(0, 1).setText("350")
    editor.add_row()
    grid.item(1, 0).setText("1")
    grid.item(1, 1).setText("370")
    walk.settle()
    print("oil inlet temperature:", ctx.document.model.streams[0].T_inlet,
          "| error:", editor.error_text() or "(none)")
    walk.layout_docks(tree=200, props=620)
    walk.open_panel(address)
    walk.scroll_top(walk.panel().editors["T_inlet"])
    walk.shot("gui-17-oil-inlet-table.png")
    walk.layout_docks()

    ws.solve(walk)
    message = ctx.solve.message
    head, _, tail = message.partition(" (")
    if tail:
        walk.note("README 7.7 quotes the message 'Solve finished at t = 120 s: 485 stored "
                  "step(s)'; the window appends the results file path in parentheses "
                  f"({tail.rstrip(')')})")
    walk.check_text("transient solve message", head,
                    "Solve finished at t = 120 s: 485 stored step(s)")
    ctx.tree.select_address(("result", "Temperature 1"))
    walk.settle()
    result_panel = walk.panel()
    print("result step spin:", getattr(result_panel, "step_spin", None) and
          result_panel.step_spin.value())
    walk.print_panel("result item, end of the start-up")
    walk.trigger("view.fit")
    walk.shot("gui-18b-result-panel-end.png")
    results = Results(walk.results_file())
    walk.check("copper max at 120 s [K]", float(results.temperature(-1).max()), 307.77, 2)
    print("steps:", results.n_steps, "| last time:", float(results.times[-1]))

    # Results > Nodal history...
    if ctx.charts.request_history() is not None:
        walk.note("README says Results > Nodal history... starts a pick; it plotted at once")
    walk.settle()
    (item,) = ctx.charts.history_items.items()
    (hpanel,) = [p for p in window.findChildren(HistoryPanel) if p.name == item.name]
    print("history item:", item.name, "| picking:", hpanel.picking,
          "| toolbar:", walk.toolbar_mode(), "| strip:",
          hpanel.strip.instruction_label.text().replace("\n", " / "),
          "| button:", hpanel.strip.confirm_button.text())
    node_xy = (R_IN, 1.0)
    walk.click(*node_xy)
    print("history strip count:", hpanel.strip.count_label.text())
    hpanel.strip.confirm_button.click()
    walk.settle()
    nodes = ctx.charts.history_items.nodes_of(ctx.charts.history_items.get(item.name))
    print("history nodes:", nodes, [tuple(results.mesh.nodes[n, :2]) for n in nodes])
    hpanel.plot_button.click()
    walk.settle(400)
    walk.shot("gui-18-nodal-history.png", ctx.charts.windows[-1])

    walk.trigger("results.energy")
    walk.settle(400)
    walk.shot("gui-19-energy-balance.png", ctx.charts.windows[-1])


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    out = Path(argv[1]) if len(argv) > 1 else DEFAULT_OUT
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication(["oil-cooler"])
    app.setFont(QFont("Segoe UI", 9))
    ws.WAIT = 600000  # ms; every wait is bounded
    # a fixed folder in the project's build/ (ignored by git), not the user's temporary
    # folder: its path shows in the Initial Condition panel and must not name the user
    work = ws.ROOT / "build" / "oil-cooler-screenshots"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    walk = OilWalk(out, work, "oil")
    try:
        steps(walk, work)
        print("notes:", walk.notes or "none")
        print("error dialogs:", walk.errors or "none")
    finally:
        walk.close()
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

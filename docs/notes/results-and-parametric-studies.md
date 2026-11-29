# Results files and parametric studies: discussion notes (2026-11-29)

A record of a discussion with the owner during the fourth M8.G review. **No change is
planned from it** (owner: "Make a note of this conversation but don't plan any changes right
now associated with results processing"). Do not turn anything here into a task without the
owner.

## The owner's question

How to study V-10 for several convection coefficients (h = 700, 750, 800 W/(m² K)), save
each run's results and compare them. The owner described an earlier FEA program: the model
in an input file (`.INP`), the results in a separate results file (`.RES`); any results file
whose mesh, nodes and elements matched the loaded model could be read onto it, and two
results sets could be subtracted to map temperature differences.

## How ThermalFEA handles results today (facts, checked in the code)

- The model is in `<name>.tfea`; the results are in `<name>.tfea.h5` in the same folder
  (`api.results_path`). The results file holds the mesh, node sets, results and a copy of
  the solved model, so it describes itself.
- The results file is written **when solving**, not when saving
  (`gui/solve_tools.py`, `path = api.results_path(document.path)`). For an untitled model
  it goes to a temporary folder (`api.solve`, `tempfile.mkdtemp`). Save and Save As write
  only the `.tfea` file (`gui/file_tools.py`, `_write`) and do not carry results along.
  So in the window: **save the model before solving** to keep its results.
- On File › Open, only the results file with the same name beside the model is attached,
  and only when the whole model matches the solved one (`results_match`), once a current
  mesh exists (Generate mesh). A results file from a run with another h is not attached.
- One results set at a time; no difference of two results sets; no "Open results file"
  command. Parametric runs exist only as scripts, for example
  `examples/pump_closure/seat_study.py`.
- **Documentation error found:** optional step 1.9 (c) of `docs/gui-walkthrough.md` (and
  the session page) solves an untitled model, then saves it as `v10.tfea`, and says the
  results "saved beside the model" are attached again after reopening. They are not: they
  were written to the temporary folder. To be corrected (text or program) when the owner
  decides; it is listed here so it is not lost.

## How other programs do it (general knowledge, not checked against current releases)

| Program | Model vs results | Parametric runs | Comparing runs |
|---|---|---|---|
| Ansys MAPDL | `.db` model, separate `.rth` results; any results file read into post-processing if the nodes and elements match | scripted (APDL) | load-case operations (subtract one set from another) |
| Ansys Workbench / Mechanical | project folder, results per analysis system | parameters and a Design Points table, results kept per point | charts and tables of outputs against inputs |
| Abaqus | `.inp`/`.cae` model, `.odb` results carrying their own mesh | scripted | field operations within one `.odb`; across runs mostly scripted |
| COMSOL | model and solutions in one `.mph` | Parametric Sweep, all solutions in one dataset | Join dataset can show the difference of two solutions |
| Femap / Simcenter 3D | model with output sets attached from solver files | scripting / optimization tools | linear combinations of output sets (A − B, envelopes) |
| SolidWorks Simulation | results files per study | Design Study | tables, charts, plots side by side |

Common patterns: self-describing results files; parametric runs managed as named design
points each with its own results; field differences only where the meshes match.

## Options discussed (none chosen)

1. Results › Open results file…: attach any `.h5` whose nodes and elements match the
   current mesh, labeled with the model differences ("from another model: h 800 → 750").
2. Several named results sets under Results, with an A − B difference item.
3. Save and Save As carry the current results file to the new name.
4. A parameter study item in the window (close to the "sweep helpers" excluded by the
   no-scripting rule).

## The owner's preferred direction (2026-11-29)

Use an AI agent to create models and write scripts that run parametric analyses outside the
window, and use the window mainly for post-processing by opening the model and results files
those scripts write. This keeps the window simple and needs no parametric features in it.

What already supports it (no change needed):

- `api.save(model, path)` writes the model; `api.solve(model, mesh, built=built,
  path=api.results_path(path))` writes the results beside it. The window then attaches them
  on File › Open after Generate mesh, as long as the saved model is the solved one (one
  file pair per case, e.g. `v10_h700.tfea` and `v10_h700.tfea.h5`).
- Scalar comparisons (T at a point, heat flows) and field differences can be computed by the
  script from the results files (`thermalfea.post.results.Results`) and plotted there.

Points to keep in mind if this direction is followed (not planned):

- The window shows one case at a time; comparing cases on screen means opening each file.
- Results attach only after Generate mesh on opening, which costs a mesh per case. This is
  a rule of the window, not missing data: the `.tfea` file holds no mesh, and the window
  attaches results only when it has a current mesh of its own (`_attach_pending` waits for
  `can_solve`), but the results file holds the mesh it was solved on and the contours,
  probes and paths are drawn from that stored mesh (`results.mesh`). The regenerated mesh
  is not compared with the stored one; only the model is (`results_match`). An option,
  not planned: attach on opening and show the stored mesh, generating a mesh only when the
  user wants to solve again.
- **Is the regenerated mesh the solved mesh?** In practice yes. The model holds every
  meshing input, and meshing is deterministic: on 2026-11-29 four example models
  (v10, v06, v35, v12, and v10 quadratic) were meshed three times each in fresh processes,
  and the nodes, element and facet connectivity were byte-identical. Two gaps: `gmsh` is
  not pinned in `pyproject.toml`, so another environment or an upgrade may number the mesh
  differently; and nothing checks it (only the models are compared on attach).
- **Node-based tools:** contours, probes, path plots and the CSV export work on the stored
  results mesh, by position. A nodal history stores positions and shows the nearest nodes
  of the results mesh. Picking a node for it is the one place that mixes the two meshes:
  the view shows the regenerated mesh, and the picked node number is turned into a position
  with the results mesh's coordinates (`history_tools.points_of`). Correct while the meshes
  are identical; with different meshes it would silently use another place. **Closed on
  2026-11-29 at the owner's request:** gmsh is pinned (M11.86) and results whose stored
  mesh differs from the window's mesh are not attached, with a status message (M11.87).
- The standing "no scripting features" rule (`docs/CONTINUE.md` §1) concerns building
  scripting features into the product; agent-written scripts that use the existing `api`
  do not conflict with it, but any new API convenience they would want does.

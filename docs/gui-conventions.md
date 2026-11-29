# GUI conventions

Rules that every panel, pick mode and result display of the window follows, so that a user
who learns one part of the window can predict the rest. Approved by the owner on
2026-11-27 after the second M8.G review; they come from the consistency pass over the
held window fixes and a comparison with Ansys Mechanical, COMSOL and Abaqus/CAE.

Every held window fix in `docs/tasks.md` follows these rules. Where an item's text and a
rule disagree, the rule wins. A new panel or tool follows them from the start. The owner's
decisions A–H of 2026-11-27 are written into the rules.

## C1. When a change takes effect

- **Changing which geometry an object applies to waits for "Update"; changing a value
  applies at once.** Update covers: the selection of a load, part or contact, a stream's
  walls, the mesh panel's structured parts, and the selection column of every
  value-per-selection table (boundary and point sizes, boundary divisions, temperature per
  part, and the Mesh panel's Refinements table).
- Values apply at once as today: a number or text on Enter or leaving the box, a dropdown
  of values (material, fluid, correlation, analysis type, time integration) when chosen, a
  checkbox when ticked. The network's From/To dropdowns name network nodes, not geometry,
  so they apply at once.
- Precedent in the window: the Material panel's library entry does nothing until "Use
  library values" is pressed.
- A change waiting for Update is marked (a colored border on the dropdown and the note
  "not applied"), with Update (✓) and Revert (↶) beside it. Update is one undo step.
- In a table row, Enter in the value box applies the whole row, its pending selection
  included, so a row is never half-applied.
- Leaving the panel with a change pending discards it, and the status bar says "Selection
  change not applied" (owner, decision A).

## C2. Picking in the view

Every pick works the same way: the selection field's New and Edit, the Selections panel's
Add and Remove, a stream's path, the nodal history's nodes, a path plot's points, the
probe and the geometry tool dialogs.

- A strip in the panel (or the dialog) shows an instruction and a running count ("2
  boundaries picked"); it is shown only while picking.
- What has been picked is marked in the view (highlight, markers, numbers).
- The toolbar switches to the kind of entity the pick needs and switches back afterwards.
  A field that accepts points or boundaries (Fixed Temperature) starts in Boundary.
- **Enter confirms, Esc cancels**, besides the strip's buttons. Cancel changes nothing.
- The probe's strip reads "Click to read values · Esc to stop".
- **A click adds or removes** (owner, 2026-11-28). In a pick of several entities (the
  selection field's New and Edit, the Selections panel's Add and Remove, a stream's path,
  the nodal history's nodes, the list fields) a click on an entity that is not picked adds
  it and a click on a picked one removes it; a click on empty space changes nothing; a
  drag box adds everything inside it. A pick of one entity (the probe, a path plot's ends,
  the geometry tool dialogs) keeps "a click chooses it". Outside a pick (browsing in the
  toolbar's Boundary/Part/Node mode) a click selects only the clicked entity. There is no
  Ctrl+click anywhere.
- A strip that creates a selection says what a selection is ("The boundaries you pick are
  saved as a selection: a named set that this load uses and that other loads can
  reuse.") and its button reads "Create selection".

## C3. Result displays are saved tree items

- Contour, vector plot, path plot and nodal history are items under Results, each with a
  panel, saved in the model file.
- The nodal history panel holds the node list with its pick strip (C2), the quantity and
  Plot; the path plot panel is held item 15.
- A new solve redraws them all. Each shows the contour's status words: "current", "out of
  date" or "unavailable" (its nodes or boundaries no longer exist).
- Heat-flow history and energy balance need no input; they stay Results-menu windows and
  also redraw after a new solve.
- This adds saved types to `docs/data-model.md`; the owner approves the entries.
- Adding, deleting, renaming and changing a result item is an undo step and marks the
  model as changed, like every model edit (owner, decision B).

## C4. Show and hide

Each result item has an eye toggle. The toggle of the displayed contour hides the field
and keeps its settings. Path drawings and node labels have their own toggles.

## C5. Grouping in panels

A panel long enough to need grouping uses framed boxes, each with a title and a one-line
description. Today's bold-label headings (Mesh, network) become boxes.

## C6. Icons and words

- An action on **one field or one table row** is an icon from one shared set: + add,
  ✕ remove, ✎ edit, ✓ update, ↶ revert, a crosshair for pick, a folder for browse. Each
  has a tooltip and an accessible name that say what it does.
- A command on **the whole object or panel** keeps words: Generate mesh, Validate, Solve,
  Use library values, Plot.
- This covers the Refinements, network and function-editor tables as well as the selection
  fields and value tables.
- Each icon has one meaning everywhere: "+" adds a row or item without picking; the
  crosshair starts a pick in the view (a new selection, a point). A table's own commands
  show an icon and a word ("+ Add", "⌖ New…"), since they act on the whole table
  (M11.71).

## C7. What an empty box means

- Every optional box shows the meaning of an empty value in grey hint text: "no limit",
  "suggested from the mesh", "from the geometry", "one per wall edge".
- An optional formula field names its empty mode by its meaning instead of "None":
  "Isotropic", "From network", "Use correlation".
- A required formula field starts in Constant, never in an empty mode.
- So the meaning of empty is never put in a label. A choice that changes which fields
  exist is its own control, not an empty mode: the Material panel asks Isotropic or
  Orthotropic, then shows one conductivity or two (owner, 2026-11-28; replaces decision E).

## C8. Readable choices

Every dropdown shows readable text ("Transient", "Every n-th step", "Per part",
"Quadratic (2)", "Vertical plate, natural convection, laminar"); the model stores the same
values as before. The mapping lives in the window, as for "Time integration".

## C9. Words for geometry

- Part, Boundary and Point everywhere outside the Geometry section: labels, tooltips,
  summaries, status lines, error and validation messages, the Issues panel and the View
  menu ("Part names", not "Region names"). No "region", and no "surface" or "curve" as a
  name for a part or boundary.
- The Geometry section keeps shape words, since its operations make shapes ("Surface from
  curves").
- A field with a symbol carries it in its panel label ("Fluid temperature T∞",
  "Heat-transfer coefficient h", "Emissivity ε"), and labels in the view and the tree's
  summaries use that same symbol, typeset (T∞, not `T_inf`) (owner, decision H).

## C10. Highlighting

Whenever a tree item or a focused field uses geometry, that geometry is highlighted in the
selection yellow: selections, parts, materials, loads, contacts (as today), and also a
stream's walls and path, an enclosure's surfaces, the Mesh panel's sized, divided and
structured entities while their row has focus, a path plot's ends A and B, and a nodal
history's nodes. Labels are drawn in front of lines.

## C11. Error messages

An error appears once, directly under its field. The message at the top of a panel is only
for an error that belongs to no single field.

## C12. Advanced fields

- An advanced field has a default that suits most models and changes how the solver or
  mesher works, not the physics. A field without a default, or one that reveals other
  fields, is never advanced.
- Advanced fields stay in their purpose box under a collapsed "More" line at its bottom; a
  box that is wholly advanced is collapsed itself. A field that applies only in some cases
  is hidden when it does not apply, not collapsed.
- A collapsed part stays collapsed and its title counts the values that are not the default:
  "Convergence (advanced) · 2 changed" (owner, decision C).
- Per panel:
  - Analysis Settings: Time stepping › More holds Initial time step, Smallest time step,
    Time-step tolerance and Largest temperature change per step; Integration (Time
    integration, Lumped capacitance; its title shows the method) and Convergence are
    collapsed boxes (owner, decision G: both changes to held item 11 accepted).
  - Mesh: Element type › More holds Algorithm and Smoothing passes.
  - Correlation convection: More holds Characteristic length, Face direction, Wall
    temperature and Multiplier.
  - Stream: Coefficient › More holds Wall roughness, Number of cells, Nusselt option,
    Coefficient multiplier and Coefficient override.
  - Part: Material angle is hidden unless the material has a conductivity across the axis.
  - Material, loads, contact, Initial Condition, Results: nothing collapsed. Tables are
    not split.

## C13. The to-do checklist in the tree

Replaces the warning marks (owner, 2026-11-28, after the third review). A narrow column
of dots after the tree items works as a checklist of what a solve needs:

- A **yellow hollow dot** marks a step still to do, a **green filled dot** a step done.
  The steps: Geometry (built and current), Parts (every part has a material), Mesh
  (generated and current), Loads & Boundary Conditions (something sets the temperature
  level), Initial Condition (transient analyses only; green from the start), Results
  (green when the results match the model, yellow when there are none or they are out of
  date). Other items have no dot.
- A **red dot** marks a mistake on one of the user's own items (a load with an empty
  selection, a material with a property not set), on that item only, never on a section.
- Each dot's tooltip says what is still to do or what is wrong ("2 parts have no
  material").
- Validate lists every unfinished step at once ("To do: build the geometry; generate the
  mesh"), then the mistakes.
- The Issues list is refreshed by the same validation after each edit, so the tree and
  the list never disagree; a solve's own messages stay until the next solve.

## C14. The mouse wheel

The wheel never changes a field the user has not opened. Over a closed dropdown, or a
spin box or slider without the keyboard focus, the wheel scrolls the panel. An open
dropdown list, and a spin box or slider the user has clicked into, take the wheel. The
view (zoom), the tree, tables and lists keep their wheel.

# Example: counterflow double-pipe oil cooler

**What it is.** Hot engine oil flows through a copper tube. Cooling water flows the opposite
way through the annulus between the tube and a shell. The copper wall is modeled as an
axisymmetric solid, and each liquid as a one-dimensional *stream* that gives off or picks up
heat along the wall. The two streams exchange heat only through the copper.

**What it shows.**

- both outlet temperatures, the heat duty and the temperature difference that drives the
  heat through the wall, in steady operation;
- how the copper stores heat when the oil inlet gets hotter, in a start-up;
- three independent checks: against the effectiveness–NTU method, against an LMTD balance,
  and against an energy balance on the copper.

!!! warning "Illustrative inputs"
    The tube is a standard size and the properties come from the program's library, but the
    shell bore, the length, the flows and the inlet temperatures are assumptions chosen for
    the example. The model does not represent a particular cooler.

The scripts, the saved models and the specification are in the repository folder
[`examples/oil_cooler`](https://github.com/dilleyrd/thermal-fea/tree/main/examples/oil_cooler).
Unlike the [pump closure](pump-closure.md), this model can also be built step by step in the
window: see [Building the model in the window](#building-the-model-in-the-window).

![Cutaway and half-section of a double-pipe lube-oil cooler](img/cooler-cutaway.png)

*A double-pipe (tube-in-tube) oil cooler. Oil enters the copper tube at the left and leaves
at the right; water enters the shell at the right and leaves at the left. The model is the
straight copper span between the fittings (illustration).*

## The model

![Model definition](img/cooler-model.png)

*The modeled half-section. Radii are to scale; the 2 m length is compressed.*

- **Copper tube wall:** the only meshed solid, an axisymmetric ring from r = D_i/2 to D_o/2
  and z = 0 to L. Both tube ends are insulated.
- **Oil stream:** an in-plane stream on the inner face of the tube, flowing from z = 0 to L.
    - Its duct is the tube bore: flow area π D_i²/4, wetted perimeter π D_i.
    - Cross-section `circular`.
- **Water stream:** an in-plane stream on the outer face of the tube, flowing from z = L
  to 0.
    - Its duct is the annulus: flow area π (D_s² − D_o²)/4, wetted perimeter
      π (D_s + D_o), so the hydraulic diameter is D_s − D_o.
    - Cross-section `annulus_inner` (heated inner surface, outer surface insulated) with
      the diameter ratio D_o/D_s.
- **Shell:** adiabatic and not meshed. All the heat the oil releases goes to the water,
  apart from what the copper stores in a transient.

In an axisymmetric model the program's x is the radius r and y is the axial position z, so
the axis is vertical on screen. The figures on this page draw z horizontally, as the
illustration does. A wall's heated area is ∫ 2πr ds, so the oil sees π D_i L and the water
π D_o L.

Each stream solves its own energy balance cell by cell along its path
([Theory §9.1](../theory.md#sec-9-1)):

- one fluid temperature per cell boundary;
- heat exchanged with the wall nodes of that cell;
- the film coefficient from the duct correlation of [Theory §8.1](../theory.md#sec-8-1),
  at the local fluid temperature.

The mesh has 200 elements along the tube and 4 across the wall (1005 nodes, 800
quadrilaterals). Each stream has one cell per wall element, 200 cells.

### Inputs

| Quantity | Value | Source |
|---|---|---|
| Tube | copper, D_o = 12.70 mm, wall 1.245 mm, D_i = 10.21 mm | ASTM B88 Type K, 3/8 in nominal |
| Copper | k = 401 W/(m K), ρ = 8933 kg/m³, c_p = 385 J/(kg K) | library "Copper (pure)", Incropera Table A.1, 300 K |
| Shell bore D_s | 20.0 mm (D_o/D_s = 0.635, annulus D_h = 7.30 mm) | assumption |
| Length L | 2.0 m | assumption |
| Oil | library "Engine Oil (Unused)", 273–430 K | Incropera Table A.5, "unused engine oil" |
| Oil flow, inlet | 0.002 kg/s, 350 K (76.9 °C); start-up: 370 K (96.9 °C) | assumption |
| Water | library "Water", liquid at 0.1 MPa, 280–370 K | library |
| Water flow, inlet | 0.003 kg/s, 290 K (16.9 °C) | assumption |

The oil table is not a particular SAE grade. Fluid properties are evaluated at each cell's
fluid temperature; each stream's specific heat is taken at its inlet temperature. See
[Materials](../materials.md) for the library entries.

## Results

### Steady operation

![Counterflow temperature profiles](img/cooler-profiles.png)

*Steady operation with the duct correlations. The oil (top) cools from 76.9 °C to 48.6 °C;
the water (bottom) warms from 16.9 °C to 26.4 °C in the opposite direction. The circles
are the outlets predicted by the effectiveness–NTU method.*

| | Oil | Water |
|---|---|---|
| Reynolds number | 3.9 (laminar) | 120 (laminar) |
| Correlation | circular duct, Nu = 3.66 | annulus, heated inner surface, Nu interpolated at D_o/D_s = 0.635 |
| Mean film coefficient | 50.2 W/(m² K) | 452 W/(m² K) |
| Inlet → outlet | 350.00 → 321.78 K | 290.00 → 299.52 K |
| Heat | 119.5 W released | 119.5 W gained |
| Pressure drop | 1.12 kPa | 18.7 Pa |

What an engineer would look for:

- **The two duties are equal.** Both are 119.537 W, and the solid's energy balance closes
  to a relative 2 × 10⁻¹¹.
- **It is counterflow.** The oil inlet (76.9 °C) meets the water outlet (26.4 °C) at z = 0,
  and the oil outlet (48.6 °C) meets the water inlet (16.9 °C) at z = L. For the same UA
  and heat-capacity rates, counterflow gives an effectiveness of 0.466 against 0.450 for
  parallel flow (Incropera Table 11.3), about 3.5 % more duty.
- **The oil film controls.** The oil's film coefficient is about a ninth of the water's.
  So the copper sits close to the water temperature (3–4 K above it) and 30–47 K below the
  oil. The drop across the copper wall itself is under 0.1 K. To improve this cooler,
  improve the oil side (turbulators, fins, a smaller bore), not the water side.
- **The LMTD balance holds.** LMTD = 40.41 K, and Q/LMTD = 2.958 W/K equals the UA built
  from the two mean film coefficients and the wall resistance (2.959 W/K) to 0.02 %.

![Local temperature difference and heat transfer](img/cooler-local.png)

*The local temperature difference between the two streams falls from 50.5 K at the oil
inlet to 31.8 K at the oil outlet, and the heat transferred per meter of tube follows it.
The LMTD of the two end differences is 40.4 K.*

### Start-up: a 20 K rise in oil inlet temperature

The start-up begins from the steady solution above (initial condition "from a results
file"):

- the oil inlet temperature rises from 350 K to 370 K over 1 s and then holds;
- the water inlet and both flows are unchanged;
- the run covers 120 s with time steps of at most 0.25 s (485 stored steps).

![Start-up](img/cooler-startup.png)

*Top: oil inlet and outlet, water outlet and the copper at mid-length. Bottom: the heat
released by the oil, the heat gained by the water, and between them the heat stored in the
copper.*

- **The duty rises from 119.5 W to 159.9 W.** At 120 s both outlets are within 0.001 K of a
  separate steady solution at the new oil inlet (oil 333.76 K, water 302.73 K).
- **The copper stores the difference.** The integral of (oil release − water gain) over the
  run is 804.7 J. The change of the copper's internal energy, ρ c_p ∫ ΔT dV, is 803.4 J, a
  difference of 0.16 %. With a time step four times smaller the two agree to 0.01 %.
- **The wall responds with a time constant of about 20 s.** The copper (about 300 J/K) is
  heated through the weak oil film and cooled through the strong water film.

![Wall response](img/cooler-wall-response.png)

*Copper temperature along the tube at several times after the step.*

## Verification against effectiveness–NTU

For this check both streams get a constant film coefficient (the stream's "Coefficient
override"). The values are the fully developed ones with properties at the inlet
temperatures: h_oil = 49.47 W/(m² K) and h_water = 446.4 W/(m² K). The specific heats are
those of the inlet temperatures, as the solver uses them. Then, by hand:

- 1/UA = 1/(h_oil π D_i L) + ln(D_o/D_i)/(2π k L) + 1/(h_water π D_o L), so UA = 2.914 W/K;
- C_oil = ṁ_oil c_p,oil = 4.236 W/K and C_water = 12.560 W/K, so C_min = C_oil,
  C_r = 0.3373 and NTU = UA/C_min = 0.6878;
- counterflow effectiveness ε = (1 − E)/(1 − C_r E) with E = exp[−NTU (1 − C_r)]:
  ε = 0.4656 (Incropera Table 11.3);
- Q = ε C_min (T_oil,in − T_water,in) = 118.35 W, T_oil,out = 322.06 K,
  T_water,out = 299.42 K.

| Axial elements = stream cells | 50 | 100 | 200 | 400 |
|---|---|---|---|---|
| Oil outlet − ε-NTU (K) | +0.0046 | +0.0042 | +0.0041 | +0.0040 |
| Water outlet − ε-NTU (K) | −0.0016 | −0.0014 | −0.0014 | −0.0014 |
| Duty − ε-NTU (%) | −0.017 | −0.015 | −0.015 | −0.014 |

![Verification](img/cooler-verification.png)

*The solver against the hand calculation as the number of axial elements grows.*

- **The agreement is within 0.005 K on the outlets and 0.015 % on the duty,** already on the
  coarsest mesh. The stream discretization is exact for a constant wall temperature in each
  cell, which is why 50 cells already suffice.
- **The small residual does not shrink with refinement,** so it is not a discretization
  error. The likely cause is physics the hand calculation leaves out, such as axial
  conduction along the copper. It is far below any engineering tolerance.
- **With the duct correlations** instead of constant coefficients, the duty is 1 % higher
  (119.5 W against 118.3 W), because each cell evaluates the film coefficient at its own
  fluid temperature, not at the inlet.

## Building the model in the window

These steps build the steady model in the window. The model they build gives the same
results as the script: oil outlet 321.781 K, water outlet 299.517 K, 119.537 W. See
[Getting started](../getting-started.md) for the window's layout and the pick workflow.
The screenshots are taken with the current window by `scripts/oil_cooler_screenshots.py`,
which follows these steps.

Every pick works the same way:

1. Press the crosshair icon of a selection field.
2. Click in the view. Each click adds an entity; a click on a picked one removes it.
3. Type a name and press **Create selection**. Enter confirms and Esc cancels.

!!! tip "Seeing a 1.2 mm wall that is 2 m long"
    At true scale the wall is invisible when the whole length is in view. Choose
    **View > Stretch > Stretch r × 100** to see the whole tube; the view says "Stretched

    r × 100: not true scale" in its corner. **View > Stretch > True scale** goes back. The
    screenshots of the whole tube use r × 100, those zoomed near z = 0 use r × 10.

### An axisymmetric model

1. **File > New.** Click **Analysis Settings** in the tree and set "Geometry type" to
   **Axisymmetric**.
    - The Model dock title reads "Model — Untitled · axisymmetric · K".
    - x is now the radius r and y the axial position z.

    ![An axisymmetric model](img/cooler-gui-01-axisymmetric.png)

### The copper wall

1. **Geometry > Rectangle...**: x = `0.0051054`, y = `0`, Width = `0.0012446`,
   Height = `2.0`. Press **OK**.
    - This is the wall from r = D_i/2 to D_o/2, from z = 0 to 2 m.
2. **View > Fit view.**
    - The wall is a thin vertical line. Zoom with the wheel near the bottom end (z = 0) to
      see it.

    ![Rectangle dialog](img/cooler-gui-02-rectangle-dialog.png)

    ![The wall near z = 0](img/cooler-gui-03b-geometry-zoom.png)

    *The bottom 3 cm of the wall after zooming (Stretch r × 10).*

### The two streams

A later **Add stream** copies the first stream, and a copied circular stream cannot be
changed to the annulus. So open both "New stream" dialogs before creating either stream.

1. Right-click **Contacts · Flow · Enclosures** > **Add stream**, then do it again.
    - Two "New stream" dialogs are open.
2. In the first, for the oil, press **Create** with:
    - Fluid **Engine Oil (Unused)**;
    - Flow area [m^2] `8.1886e-05`, Wetted perimeter [m] `0.032078`;
    - Cross-section **Circular**, Inlet temperature [K] `350`.
3. In the second, for the water, press **Create** with:
    - Fluid **Water**;
    - Flow area `1.8748e-04`, Wetted perimeter `0.10273`;
    - Cross-section **Annulus, inner surface heated**, Diameter ratio D_i/D_o (annulus
      only) `0.635`, Inlet temperature `290`.

    ![New stream: oil](img/cooler-gui-04a-new-stream-oil.png) ![New stream: water](img/cooler-gui-04b-new-stream-water.png)

4. Under Flow > Streams, rename "Stream 1" and "Stream 2" (right-click > Rename) to `Oil`
   and `Water`.
5. **Walls**, in each stream's "Fluid and flow" box: press the crosshair icon of the
   "Walls" row and pick the wall.
    - Oil: the inner face of the wall (the left edge, r = D_i/2), named `oil wall`.
    - Water: the outer face (the right edge, r = D_o/2), named `water wall`.
    - The toolbar goes to **Boundary** by itself, and the wall is highlighted while you
      pick it.
    - To see a stream's wall again later, press the pencil of its entry; **Cancel** closes
      the strip unchanged.
6. **Mass flow:** set the mode to **Constant** first, then type `0.002` for the oil and
   `0.003` for the water and press Enter.
    - The mode starts on "From network", with the number box disabled. Left in place,
      Validate reports the stream as having no mass flow, because the model has no network.
7. **Path**, in the "Path" box: the path from inlet to outlet, as `x, y` pairs separated by
   semicolons.
    - Oil: `0.0051054, 0; 0.0051054, 2` (up the bore).
    - Water: `0.00635, 2; 0.00635, 0` (down the annulus: this makes it counterflow).
8. Leave "Mode" at **Along a path in the plane**, and "Number of cells" (under **More** in
   the "Heat-transfer coefficient" box) empty.
    - Its hint reads "one per wall edge".

    ![Oil stream panel](img/cooler-gui-05-stream-oil.png)

    *The oil stream's panel, with the pencil of the wall's entry pressed: the oil wall is the left face of the tube (highlighted).*

    ![Water stream panel](img/cooler-gui-06-stream-water.png)

    *The water stream's panel: the water wall is the right face.*

### Insulated ends, material and part

1. **Tube ends:** right-click **Loads & Boundary Conditions** > **Add** > **Add Adiabatic**.
   Pick the bottom end edge, zoom to the top and pick the top end edge, name them
   `tube ends` and press **Create selection**.
    - The strip reads "2 boundaries picked".
    - The ends would be insulated anyway; the selection is needed for the mesh.
2. **Material:** right-click **Materials** > **Add material**. In the "From library" box
   type `Copper (pure)` and press **Use library values**.
    - The Conductivity box shows **Isotropic** with "Conductivity k" 401 W/(m K).
    - The tree's summary reads "Copper (pure) · library".
3. **Part:** right-click **Parts** > **Add part**, name it `Tube`. In its Selection field
   pick inside the wall and name the selection `tube`. Material "Material 1".
    - The toolbar goes to **Part** by itself.

    ![Material from the library](img/cooler-gui-07-material.png)

    ![The part](img/cooler-gui-08-part.png)

### Mesh

1. Click **Mesh** and set:
    - **Element type** box: "Element shape" **Quadrilaterals (quad-dominant)**;
    - **Element size** box: "Global element size" `0.01`.
2. In the **Structured mesh** box, "Structured parts": open "(add a selection…)", choose
   **tube · 1 part** and press the check mark (**Update**).
3. "Boundary divisions": press **+ Add** three times and fill the rows, pressing Enter after
   each number:
    - **oil wall · 1 boundary**, Elements `200`;
    - **water wall**, `200`;
    - **tube ends**, `4`.
4. Press **Generate mesh**.
    - "Mesh generated: 1005 nodes, 800 elements": 200 along the tube, 4 across the wall.

    ![The mesh](img/cooler-gui-09-mesh.png)

    *The structured mesh near z = 0 (Stretch r × 10): 4 quadrilaterals across the wall, each 10 mm long.*

    ![The model tree before the solve](img/cooler-gui-10-tree-before-solve.png)

    *The tree now describes the whole model.*

### Solve and read the results

1. **File > Save As...** `oil-cooler.tfea`.
    - Save before solving: the results are written beside a saved model, as
      `oil-cooler.tfea.h5`, when it is solved.
2. **Solve > Validate**, then **Solve > Solve**.
    - "Validation: no issues".
    - The copper's temperature runs from 30.2 °C (303.35 K) at the oil inlet end to
      19.7 °C (292.82 K) at the water inlet end.

    ![Temperature of the copper](img/cooler-gui-14-result-panel.png)

    *The copper over the whole length (Stretch r × 100). The result's panel reads "Status: current".*

3. **Results > Flow results.** Select a row and press **Plot**.
    - The table lists each stream: Re, regime, mean h, pressure drop, inlet and outlet
      temperatures and heat.
    - The plot shows the fluid and wall temperature along that stream's path. The path
      coordinate s runs from the stream's own inlet, so for the water s = L − z.

    ![Flow results](img/cooler-gui-12-flow-results.png)

    ![Oil stream plot](img/cooler-gui-13-stream-plot-oil.png)

    *The oil stream plot: the oil and the mean wall temperature along its path.*

### The start-up

1. **File > Save As...** `oil-cooler-startup.tfea`.
    - Do this first, so the start-up does not overwrite the steady results it starts from.
2. **Analysis Settings:**
    - "Analysis type" **Transient**;
    - **Time** box: "End time" `120`;
    - **Time stepping** box: "Largest time step" `0.25`, and under **More** "Initial time
      step" `0.02`;
    - **Results to store** box: "Output steps" **Every n-th step**, "Store every n-th step"
      `1`.

    ![Transient settings](img/cooler-gui-15-analysis-transient.png)

3. **Initial Condition:** "Kind" **From a results file**. Press the folder icon beside
   "Results file" and choose `oil-cooler.tfea.h5`.
    - Validate refuses the model if this is the file the start-up itself would write.

    ![Initial condition from a results file](img/cooler-gui-16-initial-condition.png)

4. **Oil stream, Inlet temperature:** mode **Table**, "As a function of" **time (t)**,
   **hold ends**, rows `0, 350` and `1, 370`.
    - The rise over 1 s, then held.

    ![Oil inlet temperature table](img/cooler-gui-17-oil-inlet-table.png)

5. **Solve > Solve.**
    - "Solve finished at t = 120 s: 485 stored step(s)", followed by the results file's
      path.
    - At 120 s the copper is 34.6 °C (307.77 K) at the oil inlet end.

    ![The copper at 120 s](img/cooler-gui-18b-result-panel-end.png)

    *The copper at the end of the start-up (Stretch r × 100).*

6. **Results > Nodal history...**, click a node at mid-length, press **Use nodes**, then
   **Plot**.
    - The chart shows the node's temperature against time; the node is marked in the view
      with its number.

    ![Nodal history at mid-length](img/cooler-gui-18-nodal-history.png)

    *The copper on the oil face at mid-length (z = 1 m) warms by 2.5 K.*

7. **Results > Energy balance.**
    - It lists the heat flows of every step.

    ![Energy balance](img/cooler-gui-19-energy-balance.png)

    *Heat in from the oil, heat out to the water, and the rate stored in the copper.*

## Running the example

### Open the saved models

The repository holds the two models the script writes, in
[`examples/oil_cooler/models`](https://github.com/dilleyrd/thermal-fea/tree/main/examples/oil_cooler/models),
without results:

1. **File > Open...** `oil-cooler.tfea`, press **Generate mesh**, then **Solve > Solve**.
2. **File > Open...** `oil-cooler-startup.tfea`, press **Generate mesh**, then **Solve >
   Solve**.
    - Its initial condition names the steady results file `oil-cooler.tfea.h5`, so solve
      the steady model first.

### Run the script

From the project folder:

```
.venv\Scripts\python.exe examples\oil_cooler\oil_cooler.py
```

`oil_cooler.py` does all of this in one run:

- builds the models with the scripting interface and solves them;
- prints the checks and writes them to `results.txt`;
- draws the figures on this page (with `figures.py`);
- saves the models to `models/`.

The specification of the example is in `spec/`: the engineering brief (PDF), the
model-creation brief, and the illustration.

## Limits of the model

State these when you show the results:

- **Fully developed duct correlations.** The film coefficients are the fully developed
  values of [Theory §8.1](../theory.md#sec-8-1) (Nu = 3.66 for the oil). The program does
  not model the thermal entrance region. At Re ≈ 4 and Pr ≈ 400–550, the oil's thermal
  entry length, roughly 0.05 Re Pr D_i, is about as long as the tube. So the real oil film
  coefficient is higher than 3.66 k/D_i over much of the length, and the correlation run
  under-predicts the duty. The effectiveness–NTU verification prescribes the film
  coefficients and is not affected.
- **Quasi-steady streams, no transit delay.** The liquids store no heat
  ([Theory §9.1](../theory.md#sec-9-1)), so in the start-up both outlets respond as soon as
  the inlet changes. In a real cooler the oil takes about 70 s to travel the 2 m tube
  (28.6 mm/s) and the water about 125 s (16.0 mm/s), so the real outlets lag by those
  times. The start-up shows the copper's heat storage, not the fluids' residence time.
- **Constant solid properties** at 300 K (the library's copper).
- **The annulus correlation assumes the outer wall is insulated,** which is why the shell
  is adiabatic.
- **One specific heat per stream,** taken at its inlet temperature.

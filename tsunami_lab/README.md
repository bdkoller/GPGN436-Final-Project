# Tsunami Lab

A Python/Panel application for exploring how a piecewise linear seafloor changes
long-wave propagation, coastal surface amplitude, shoreline run-up, inundation,
and mechanical-energy transport. This is a new implementation, independent of
the earlier `tsunami-explorer` directory.

The layout follows the supplied sketch: controls on the left, an interactive
x-z bathymetry/source editor above, a shoreline animation below it, and a full
cross-section energy animation at the bottom. Calculations run in Python on
your computer; the interface opens in your browser.

The default computation is **CTCS propagation + nonlinear run-up**: a linear
CTCS wave stage followed by one global handover to nonlinear shallow-water
evolution. **Nonlinear shallow-water** retains the original nonlinear update
throughout. Both computation options support the existing coastal outputs;
the nonlinear stage is responsible for moving the shoreline and flooding land.

**Development status:** The files have been authored without running the app,
tests, browser checks, or verification calculations, as requested. The included
verification notebook is deliberately unexecuted. Run it and save its outputs
before treating the project as verified or submitting it for the assignment.

## Install and launch

Create a dedicated Conda environment named `tsunami-lab`. In Bash, start from
the repository root:

```bash
cd tsunami_lab
conda env create -f environment.yml --solver libmamba
conda activate tsunami-lab
python -m panel serve app.py --show
```

The environment file installs Python 3.11, Panel, and the application/notebook
dependencies. These commands work in Git Bash on Windows and Bash on
Linux/macOS/WSL with Conda installed.

The file uses only `conda-forge`; `nodefaults` prevents adding global default
channels to this environment. The command selects the `libmamba` solver. If
environment creation appears stuck collecting metadata, cancel with Ctrl+C and
retry with progress logging:

```bash
conda env create -f environment.yml --solver libmamba -v
```

Metadata collection can take time on the first run. If it still stalls, the
verbose output can help distinguish a download problem from slow processing.

On later runs, start from the repository root:

```bash
cd tsunami_lab
conda activate tsunami-lab
python -m panel serve app.py --show
```

If Bash reports that Conda has not been initialized, run this once, then close
and reopen the terminal:

```bash
conda init bash
```

The app uses Panel's local Python server. Opening `app.py` as a file or placing
it directly on GitHub Pages will not serve the application.

After changing `app.py`, stop the running server with Ctrl+C and start it again,
then hard-refresh the browser with Ctrl+Shift+R. Panel assets are embedded from
the installed environment, and the app groups linked plots into one main layout
with explicit plot heights.

To open the verification notebook, from `tsunami_lab`:

```bash
conda activate tsunami-lab
python -m ipykernel install --user --name tsunami-lab --display-name "Python (tsunami-lab)"
python -m jupyter lab verification.ipynb
```

Kernel registration is needed only once. Select **Python (tsunami-lab)** in the
notebook. Run all cells, examine the
figures and errors, then save the notebook with its outputs. The notebook
imports the application's actual `simulation.py`; it does not use a separate
verification solver.

The simplified notebook has four numbered checks. Run **Sections 1-3** first
(CTCS accuracy, nonlinear dry-front accuracy, and still-water balance), then
**Section 4** for the two longer deep-basin runs. The calculations are already
configured. Fill in each **Your observations** cell and **Section 5: Your
conclusion and submission check** using your actual results, then save outputs.

## Use

Choose **Computation method** in the sidebar. In the default staged option,
**CTCS stage limit (min)** sets a maximum initial CTCS interval (default 40 min).
The solver can switch earlier when the wave reaches coastal guard cells or a
local displacement/flow ratio reaches 5%. The full water-depth and discharge
arrays then continue on the same grid with the nonlinear solver. This is a
single change of method over the whole domain; CTCS does not continue offshore
after the handover. The stage-limit control is disabled in nonlinear-only mode.

The stage limit and automatic triggers are conservative selection heuristics,
not guarantees of physical accuracy. If the initial state already needs
nonlinear treatment, or Manning friction is enabled, CTCS is skipped and the
interface reports that nonlinear evolution starts at t = 0. It does not silently
lower the source amplitude, turn off friction, or claim CTCS steps were taken.
If the simulation ends before a trigger, the interval can remain entirely in
CTCS. The completed summary always reports which steps actually ran.

Numeric sidebar controls use sliders with editable values for precise entry.
Drag a handle and release it to update the preview, or type a value and press
Enter. The exact node-coordinate editor retains its numeric input fields.

Hover over the circled **i** beside **Source peak amplitude (m)** to open the
amplitude scale references. Click the icon to keep the card open for reading,
scrolling, or following its source links; click it again, close the card, or
click elsewhere to dismiss it. The card includes 0.1, 1, 5, 8, 15, 50, and 100 m
reference values. These are synthetic or approximate historical source/near-source
comparisons, with the 5 m Sumatra reference explicitly describing seafloor uplift.
Choosing the same amplitude alone does not reproduce an event. Source width,
shape, flow, and geography also matter, and coastal crest/run-up are separate
outputs. This help card does not change the solver or parameter values.

The matching **i** beside **Source width scale (km)** explains horizontal source
breadth, approximate energy scaling, pulse duration, and the Gaussian width
definition (4 km gives about 9.4 km between half-height points). It also explains
how historical source dimensions matter and distinguishes this control from
**Cross-section width (m)**, which only scales volume and energy in the 1D model.
Hover and click behavior matches the amplitude card.

Under **Geometry**, set **Maximum depth (m)** and **Maximum land elevation (m)**
to choose the node editor's visible vertical range. For example, 3000 m depth
and 200 m land elevation show z from -3000 to +200 m. These view settings keep
your node coordinates and simulation results intact. The plot's Reset tool
returns to the selected vertical limits, and **Reset all** restores 1600 m depth
and 250 m land elevation. The shoreline and energy panels retain their own
vertical ranges.

1. Choose **Add nodes** and click the main plot. The program sorts nodes by x
   and connects them with straight lines. A bed profile must be single valued:
   two nodes cannot have the same x coordinate.
2. Choose **Move nodes** and drag the dots, or expand **Edit exact node
   coordinates**, select a node, type its position, and press **Apply node
   coordinates**. x uses km in the editor; z uses m, positive
   upward. Endpoint x positions are fixed at the domain boundaries; their
   elevations can change. Use **Delete nodes** to remove an interior dot.
3. Extend the bed from negative elevations offshore to positive elevations on
   land to create a beach. The dashed vertical line marks the first initially
   dry shoreline to the right of the source. The shoreline animation includes
   some offshore water and the entire profile from that line to the right
   domain boundary, with all land elevations in view. Land and submerged bed
   share the same ground color. Entirely submerged profiles are supported,
   but have no run-up result.
   The initial ocean extends from the left boundary to the first shoreline.
   Dips behind that shoreline start dry even below sea level; water can enter
   them by flowing over the coastal barrier during the simulation.
4. Choose **Place source** and click above submerged bed. Only the click's x
   coordinate is used: the star is a water-surface source, without a source-depth
   parameter. Its amplitude is in metres and its shape is a spatial initial
   condition, not a continuous acoustic pressure injection.
5. Set source width, direction, requested dx, maximum dt, and duration. **CFL-
   limited** stepping uses a constant step selected from sqrt(gH) during CTCS,
   adjusted to fit its stage interval. Nonlinear evolution reevaluates the
   |u| + sqrt(gh) limit every step. Fixed stepping stops if the applicable CFL
   bound is exceeded, including after handover.
6. Press **Run simulation**. The calculation runs in a background thread so
   progress and cancellation remain available. The player then drives both
   animation panels at the same simulation time. Playback speed controls movie
   speed, not the numerical time step.
7. Switch the energy coloring between total, kinetic, and potential energy.
   Expand the coastal gauge/energy-accounting plots for time histories. Save
   scenarios as JSON or download every-step diagnostic histories as CSV.

Playback labels the active stage. A purple dashed vertical line in the time
histories marks the handover, including t = 0 when CTCS was skipped. CSV
`solver_phase` is 0 for CTCS and 1 for nonlinear evolution; the state at the
handover instant is labeled nonlinear because it is the next stage's initial
state. The result summary reports the handover time, reason, and both step counts.
Older JSON scenarios without a solver field load as nonlinear-only to preserve
their previous behavior. Newly saved files include the computation choice and
CTCS stage limit; **Reset all** restores the new staged default.

Changing a physical input or geometry clears old results, so the displayed
outputs always correspond to the configuration that was actually simulated.
Presets, undo, and reset are available. Increasing domain length rescales node
positions and source x while retaining bed elevations and physical source width.
The source-position slider and exact-entry field are limited to the current
domain length. Source width is limited to 20 km and simulation duration to
60 minutes.

## Model and connection to class

The course notes in `../Class Notes` were read during development, including
Modules 04 through 09. The main connections are:

| Course material | Application |
| --- | --- |
| Module 06, hyperbolic PDEs | Three-level CTCS wave stencil, initial conditions, boundaries, and CFL stability in the default computation |
| Module 07, interpolation | Piecewise linear interpolation of the seafloor |
| Module 08, numerical integration | Cell sums for volume and mechanical energy |
| Modules 04 and 05 | Background on PDE classification, boundary conditions, and explicit versus implicit updates; no elliptic or heat-diffusion equation is added to the tsunami model |

### Governing equations

Let b(x) be the fixed bed elevation, eta(x,t) the free surface, h = eta - b
the water-column depth, u the depth-averaged horizontal velocity, and q = hu
the discharge per unit cross-section width. Still-water level is eta = 0.

The one-dimensional nonlinear shallow-water equations are

```text
dh/dt + dq/dx = 0
dq/dt + d(q²/h + g h²/2)/dx = -g h db/dx - g n² q |q| / h^(7/3)
```

The last term is optional Manning bottom friction. Gravity is 9.81 m/s².
Water density changes the calculated energy, but does not change the shallow-
water solution for a single homogeneous fluid. The constant cross-section width
also scales volume and energy without changing the computed wave or run-up.

For small disturbances over submerged bed, linearization about h0 = max(-b, 0)
gives

```text
deta/dt + dq/dx = 0
dq/dt + g h0 deta/dx = 0
d²eta/dt² = g d/dx(h0 deta/dx)
```

Over a flat bottom this reduces to the class wave equation, with
c = sqrt(g h0). Its small-amplitude Gaussian solutions are used in the notebook.
Keeping h0 inside the spatial derivative matters when the depth varies.

### Default computation: CTCS, then nonlinear evolution

`Model()` defaults to `solver="hybrid"`; `solver="nonlinear"` selects the original
nonlinear-only calculation. Both use `simulate` in `simulation.py`, independently
of the UI. The hybrid first stage adapts the Module 06 centered-in-time,
centered-in-space update to the variable-depth long-wave equation, with
H = h0 fixed on the initial connected ocean:

```text
H[i+1/2] = (H[i] + H[i+1])/2
L(eta)[i] = g/dx² [H[i+1/2](eta[i+1] - eta[i])
                  - H[i-1/2](eta[i] - eta[i-1])]
eta[n+1] = 2 eta[n] - eta[n-1] + dt² L(eta[n])
```

For smooth positive depth and smooth solutions this has second-order interior
truncation error. The first interior step uses the second-order Taylor start
eta[1] = eta[0] - dt D(q[0]) + dt² L(eta[0])/2. Discharge lives on faces at
half times during CTCS and is reconstructed at full times and cell centers for
the displayed state and later nonlinear evolution. Initial face discharge is
interpolated from the requested cell-center discharge; this is also a numerical
approximation. The CTCS step is constant, selected using

```text
dt <= 0.45 dx / max(sqrt(gH))
```

The requested maximum dt is reduced in CFL-limited mode. A whole number of equal
steps fits min(ctcs_duration, duration), with `ctcs_duration = 2400` seconds by
default. Fixed mode rejects a requested dt above the stage's CFL bound. Reflecting
edges have zero face discharge. Open domain edges use the approximate outgoing
linear relation q = -sqrt(gH) eta on the left and +sqrt(gH) eta on the right,
centered in time. The initial ocean's landward edge is fixed and reflecting
during CTCS; the coastal signal guard is intended to switch before appreciable
waves interact with that fixed shoreline. Very small tails below the detection
threshold are not excluded mathematically.

Before accepting a CTCS trial, the solver hands over if either
max(|eta|/H, |q|/(H sqrt(gH))) reaches `linear_tolerance` (default 0.05), or the
signal in the last three offshore wet cells reaches a fixed threshold. That
coastal threshold is max(10^-9 m, 10^-4 times the initial maximum of
|eta| and |q|/sqrt(gH)). Reaching the time cap also causes a handover. A triggering
trial is discarded; nonlinear evolution begins at the last accepted state and
time. No bed-exposing linear state is committed. The thresholds are practical
heuristics to investigate with refinement and handover sensitivity studies,
not a universal boundary of linear theory.

At handover, h = H + eta and reconstructed q are retained without resampling,
resetting the source, setting q to zero, or resetting diagnostic budgets.
`Result.handover_depth` and `handover_discharge` store copies of that state for
verification. All subsequent propagation, reflection, run-up, and flooding use
the nonlinear update below throughout the domain. There is no simultaneous
linear/nonlinear interface or two-way nesting. Nonzero Manning friction,
preexisting water on dry land, an unsuitable ocean region, or an already
nonlinear initial disturbance selects nonlinear evolution immediately, with a
recorded reason and zero CTCS steps. The constant-time class stencil is not
being extended to solve dry cells or nonlinear bores.

The hybrid result does not inherit second-order accuracy from its initial CTCS
stage: the later nonlinear flux is first order, and physical linearization,
boundary treatment, discharge interpolation, and switching also contribute error.
The notebook checks CTCS separately, the state transfer, and coastal comparison
of both computation options. None of these comparisons has been executed here.

**The necessary extension:** The fixed-domain CTCS acoustic-wave stencil in
Module 06 does not by itself move the wet/dry shoreline. The nonlinear stage uses
an explicit conservative flux-difference update for the nonlinear system,
with hydrostatic reconstruction at bed changes. These are additions to the
provided notes, included specifically to support the requested run-up; they
are not presented as material already taught in the notes. No full x-z fluid
solver, pressure Poisson solve, turbulence model, or specialized tsunami package
is introduced.

### Nonlinear numerical update

The domain is divided into N = ceil(length / requested_dx) equal cells, so the
actual spacing dx = length/N spans the domain exactly. h and q live at cell
centers. The bed is evaluated there by `numpy.interp` between control nodes.

For a flat interface, write U = (h,q) and F(U) = (q, q²/h + gh²/2). The local
Lax-Friedrichs (also called Rusanov) flux is

```text
Fhat[i+1/2] = (F(U_left) + F(U_right))/2
             - a[i+1/2] (U_right - U_left)/2
a = max(|u_left| + sqrt(g h_left), |u_right| + sqrt(g h_right))
U_new[i] = U[i] - dt/dx (Fhat[i+1/2] - Fhat[i-1/2])
```

This is an explicit, first-order conservative scheme, with a finite-volume
interpretation. The stabilizing flux term introduces numerical smoothing.
It is not the second-order CTCS or eighth-order acoustic stencil from class.
It is used after the staged handover, or throughout when nonlinear-only is chosen.

With variable bed elevation, each interface first uses

```text
b_star = max(b_left, b_right)
h_left_star  = max(0, eta_left  - b_star)
h_right_star = max(0, eta_right - b_star)
q_left_star  = h_left_star  * u_left
q_right_star = h_right_star * u_right
```

The flux is evaluated on these reconstructed states. Its momentum component
gets the left/right pressure corrections g(h²-h_star²)/2. This balances pressure
against the bed slope for water at rest, avoiding a spurious wave caused solely
by a sloping bed. `_interfaces` shows the full implementation.

The stability restriction is

```text
dt <= 0.45 dx / max_i(|u_i| + sqrt(g h_i))
```

It is re-evaluated every step. The final step may be shortened to reach the
requested end time. A conservative CFL factor is used for the positivity-
preserving first-order update. Non-roundoff negative depth stops the run instead
of being silently clipped. Discharge is zeroed in cells with h <= 1e-6 m;
remaining positive depths are retained, rather than deleting water mass.

Manning friction uses a local semi-implicit update of q with h held fixed:

```text
q_after = q_before / (1 + dt g n² |q_before| / h^(7/3))
```

This decreases the kinetic energy without reversing the local flow. The actual
discrete reduction is recorded separately from the other energy residuals.
The default n = 0 leaves this friction term off so the class wave behavior is
easier to isolate.

### Initial disturbance and boundaries

With r = (x-source_x)/source_width and peak amplitude A:

| Shape | Initial surface profile |
| --- | --- |
| Gaussian uplift | A exp(-r²/2) |
| Ricker wavelet | A(1-r²) exp(-r²/2) |
| N-wave | A r exp((1-r²)/2), with the positive lobe toward +x |
| Solitary-shaped pulse | A sech²(r); a shape option, not an exact nonlinear solitary-wave solution |

Initially, only the ocean connected to the left domain boundary is filled to
sea level. Its still-water reference depth h0 is max(-b, 0) before the first
shoreline and zero throughout the inland terrain. This includes dry depressions
below sea level behind a coastal barrier. Their water depth evolves through
the same conservative fluxes as every other cell; there is no automatic inland
filling or clamping of terrain elevations to sea level. The source must be in
the connected offshore ocean. Keep barriers resolved on the chosen grid.

Profiles are restricted to the source's initially connected wet basin. An
initial trough that would expose the bed is rejected. Finite-domain/basin
truncation can change net displaced volume, even for a nominally zero-mean
Ricker or N-wave. Gaussian and sech² uplift add water relative to still water;
this is an imposed initial surface displacement, not a mass-conserving
earthquake rupture model. All subsequent volume accounting starts from that
actual initial condition.

**Both directions** starts with q = 0, so a small wave splits. The two one-way
options use the linearized relation q = +/-sqrt(g h0) eta. This gives an
approximately directional wave for small amplitude; it is not an exact
nonlinear one-way solution over arbitrary bed shapes.

In nonlinear evolution, open boundaries copy h and q to the ghost cell (zero-gradient outflow). They
are approximate and may reflect some energy. Reflecting boundaries copy h
and reverse q. There is no absorbing sponge and no unexplained exponential
distance-decay factor. The default right boundary is beyond the dry beach.

## What the outputs mean

- **Coastal crest:** the largest wet free-surface elevation eta at an offshore
  gauge. Its actual position, initial depth, and distance to shore are reported.
  It is not a claim of finite wave amplitude exactly at zero still-water depth.
- **Run-up:** the highest initially dry bed elevation wetted by the connected
  advancing water above the specified reporting threshold (default 0.01 m).
  It is referenced to still-water level, not a wave-height multiplier.
- **Inundation:** the landward distance from the initial shoreline to the edge
  of the last consecutively wetted land cell. Horizontal uncertainty is of
  order dx; vertical uncertainty also depends on local bed slope.
- **Arrival:** the first coastal-gauge time with |eta| >= max(0.01 m, 1% of
  |source amplitude|). It is a reporting threshold, not an exact leading-front
  travel time.

The coastal metrics refer to the first shore to the right of the source. A
submerged ridge or canyon is allowed. Inundation tracking continues into
flooded inland depressions below sea level while the wet path from the coast
remains connected. Initially filled inland lakes and multiple oceans separated
by islands are outside this setup. A steep beach can be poorly resolved even
when the source is well resolved.

Peak metrics and histories use every numerical step. Up to about 241 full
states are retained for animation, at approximately uniform time spacing;
actual times are displayed. Source width must span at least three cells.
The grid limit is 6000 cells. Calculations may use up to 2,000,000 time steps
or 1,200,000,000 cell updates (cells multiplied by steps), whichever is reached
first. These work limits are ten times the previous budgets; there is no
elapsed-time timeout. Long runs can still be cancelled, and CFL and numerical
stability checks remain active. The work-limit message reports the counts and
caps when a calculation stops.

### Energy and units

For constant cross-section width W, a cell has horizontal area W dx. Its
available mechanical energy relative to still water is

```text
K_i = rho W dx q_i² / (2 h_i)
P_i = rho g W dx [(h_i-h0_i)²/2 + (b_i+h0_i)(h_i-h0_i)]
E_i = K_i + P_i                  [joules]
E_total = sum_i E_i
```

The same diagnostic is used throughout both stages so state transfer does not
change the definition of energy. CTCS is derived for a linearized system whose
quadratic kinetic energy instead uses H in the denominator. Evaluating the full
mechanical diagnostic on a linear CTCS state therefore includes a linearization
approximation as well as reconstructed-discharge and quadrature error. Do not
interpret its drift as a measured physical loss or an exactly conserved CTCS
stencil energy. The handover itself preserves the diagnostic because its h and q
are unchanged.

Here h0 is the fixed initial still-water reference: ocean depth offshore and
zero on initially dry land, including inland depressions. In the ocean,
P_i = rho g W dx (h_i-h0_i)²/2. On initially dry ground,
P_i = rho g W dx (h_i²/2 + b_i h_i). The latter includes lifting water up a
beach or lowering it into a depression. Dry depressions have zero initial
energy. Flooded ground below sea level can have negative potential and total
cell energy relative to this sea-level reference; the color scale includes
those signed values. These sums are
the cell-centered rectangular quadrature from Module 08. Energy cells get
smaller when dx decreases, so **J/cell** values should not be compared across
grids as if they were an energy density. Compare total energy or divide by
W dx when comparing densities in J/m². W = 1 m gives energy in a one-metre-wide
slice; multiplying W multiplies the reported joules.

The colors are uniform through each water column because no vertical energy
distribution is resolved. Select kinetic, potential, or total energy, with a
color scale fixed over the full movie. The x-z display is a cross-section of
a one-dimensional model, not a two-dimensional fluid simulation.

The mechanical-energy flux per unit density and width is

```text
psi = q [u²/2 + g(h+b)]
```

An interface-consistent local Lax-Friedrichs energy flux is integrated at the
domain boundaries during nonlinear evolution. CTCS instead integrates the linear
flux rho W g eta q using its time-centered boundary states. Both contribute to
one continuous boundary budget, without an artificial internal boundary at
handover. The budget is reported as

```text
initial energy = remaining energy + net outward boundary transport
               + modeled friction loss + unresolved/numerical residual
```

The final residual is defined by subtraction; that identity is accounting, not
proof of numerical accuracy. It includes numerical diffusion, dry-cell
momentum treatment, time-discretization error, and unresolved bore/shock
dissipation, plus linear-model approximation and discharge reconstruction during
CTCS. It may be signed. It is **not** a physically measured heat or
turbulence field. No unmodeled loss is relabeled as bottom friction. Net
boundary transport may also be signed if energy enters through an open edge.

This model is nondispersive in the shallow-water sense: it does not include
physical frequency dispersion. It does include splitting, reflection, shoaling,
advection of mechanical energy, and optional friction loss. The single transect
has no radial/alongshore spreading; distance alone does not impose 1/r decay.

## Examples and expected behavior

The default continental-shelf case is saved in
`examples/continental_shelf.json`. Load it in the sidebar or use **Reset all**.
With a positive Ricker center and zero initial flow, the disturbance should
split during the CTCS stage, then continue with the nonlinear solver at handover,
with one part traveling toward the shelf and one offshore. The shelf
changes wave speed and amplitude; run-up appears only after water reaches the
beach. Reflection from bed changes and numerical smoothing can change peaks.
These are qualitative expectations, not reported results from an executed run.

**Deep basin and gentle beach** is a synthetic profile with a long, flat
offshore basin, a rising shelf, and low coastal terrain. At its intended
**200 km domain length**, the bed nodes are:

| Distance x (km) | Elevation z (m) |
| --- | --- |
| 0 | -1000 |
| 140 | -1000 |
| 160 | -200 |
| 178 | -20 |
| 180 | 0 |
| 200 | 50 |

The deep basin provides a long propagation interval at small relative wave
amplitude. The land rises 50 m over the final 20 km (1:400), giving the moving
wet front room to advance inland after nonlinear evolution begins. The geometry
is an idealized experiment, not a surveyed location.

For a class-method walkthrough that includes CTCS propagation and nonlinear
run-up, open **`examples/deep_basin_gentle_beach.json`** using the sidebar's
scenario file control. It supplies these settings together:

| Control | Setting |
| --- | --- |
| Computation method | CTCS propagation + nonlinear run-up |
| Domain length | 200 km |
| CTCS stage limit | 30 min |
| Spatial wavelet shape | Gaussian uplift |
| Source peak amplitude | 5 m |
| Source position | 20 km |
| Source width scale | 4 km |
| Initial propagation | Toward shore (+x) |
| Requested dx | 100 m |
| Maximum dt | 0.5 s |
| Time stepping | CFL-limited |
| Simulation duration | 55 min |
| Manning n | 0 |

The initial 5 m source is 0.5% of the 1000 m offshore depth. Its shoreward
initialization directs the main pulse toward the beach, while the low coastal
slope makes inundation easier to see. CTCS can hand over before its 30-minute
limit if a guard triggers. Nonzero Manning roughness would skip CTCS entirely.
Use the reported CTCS/nonlinear step counts and handover reason when explaining
which methods actually ran. This scenario has not been executed here; its
run-up height, inundation distance, and exact handover time remain to be measured.
It complements the notebook's analytical comparisons rather than replacing them.

Choosing the bathymetry dropdown instead changes only the nodes. Set the domain
to **200 km** and use the settings above to reproduce the saved scenario;
at other domain lengths, horizontal node positions scale as with all presets.

**Netherlands - Delfland coast** is a simplified regional cross-section of the
Delfland coast in South Holland, with a shallow North Sea shelf, sandy beach,
one dune ridge, and low polder land behind it. At the standard 60 km domain
length, its 12 nodes put the shore at x = 50 km, the dune crest at +12 m, and
the inland terrain around -2 to -4 m. Offshore depths are approximated by a
smooth profile from -35 m at the left boundary to -20 m eight kilometres from
shore, then a steeper approach to the beach.

The regional elevation anchors come from Hoogheemraadschap van Delfland's
[General Water Defences Policy, sections 2.3.1 and 2.3.2](https://lokaleregelgeving.overheid.nl/CVDR691791/):
it describes dunes around +10 to +20 m NAP and much of the polder ground
around -2 to -5 m NAP. The coastal-zone description also identifies the
-20 m NAP contour offshore. The specific node positions and intermediate
seabed elevations are hand-chosen approximations, not sampled survey data.
For this preset, NAP is approximated as the model's zero sea level.

Select this option under **Bathymetry preset** and press **Load bathymetry**.
It uses the existing node interpolation, dry inland initialization, and solver.
Like the other presets, horizontal distances scale with domain length while
elevations stay fixed; 60 km retains the intended regional dimensions. To see
the relatively shallow profile clearly in the editor, you can set maximum
depth to 50 m and maximum land elevation to 20 m. With the default source
position, a longer duration than 25 minutes may be needed for arrival at shore.
Loading the preset changes only geometry, using the existing preset behavior.

A simple analytical travel-time reference is a flat 100 m water depth. Its
linear long-wave speed is sqrt(9.81*100) = approximately 31.32 m/s. A 10 km
travel distance then takes approximately 319.3 s, or 5.32 min. Use a small,
well-resolved disturbance and avoid boundary reflections when comparing.

The simplified notebook includes four checks for you to run:

1. **CTCS propagation:** compare a flat-bottom Gaussian to the exact linear
   d'Alembert solution, including surface/discharge errors and three grids.
   The interval deliberately stays entirely in CTCS. A separate fixed-grid dt
   study compares against a smaller-step numerical reference; its own finite
   time error and the remaining analytical spatial error are explained.
2. **Ritter dry-bed dam break:** compare the nonlinear solver to an exact
   shallow-water rarefaction solution at three resolutions, including depth,
   discharge, and a wet-front comparison using matched depth thresholds.
3. **Still-water balance:** an uneven bed with zero disturbance and dry land
   should remain stationary, with absolute depth/discharge errors reported.
4. **Deep basin and gentle beach:** load the saved scenario and run the staged
   calculation at dx = 200 and 100 m, keeping all physical inputs fixed.
   Report actual stage counts, handover, coastal metrics, and budget residuals.
   This is a functional and resolution comparison, not an analytical run-up
   benchmark or a handover-time sensitivity study.

The duplicate nonlinear small-wave study, separate nonlinear time study,
standalone continuation/handover sweep, and six-run coastal solver comparison
were removed to keep the notebook focused. The two analytical problems cover
the actual CTCS and nonlinear update paths; the full coastal application need
not itself have an analytical solution. Execution, interpretation, and saved
outputs are still required before numerical conclusions can be drawn.

Green's law (amplitude proportional to h0^(-1/4)) is a gradual-depth,
small-amplitude approximation; it should not be extrapolated to zero depth
as an infinite shoreline amplitude or used in place of wetting/drying.

## Scope and limitations

The shallow-water approximation assumes hydrostatic pressure, long wavelengths
relative to water depth, and depth-averaged horizontal flow. Sharp ridges,
short source widths, large slopes, large nonlinear disturbances, open-boundary
reflections, and coarse nearshore cells can all affect accuracy. First-order
numerical smoothing in the nonlinear stage is deliberately visible rather than hidden; use the
notebook to quantify refinement behavior. Halving dt alone does not remove
spatial smoothing. Coastal run-up needs its own refinement study and should
not be assumed accurate merely because a flat-bottom test looks reasonable.
The staged approximation also depends on the handover duration and heuristic
triggers. Some setups legitimately start nonlinear evolution immediately; these
do not demonstrate use of CTCS. Use actual stage counts when presenting class
method evidence. CTCS numerical dispersion is distinct from physical frequency
dispersion, which is absent from both modes.

This is an educational cross-section experiment. It does not resolve vertical
motion, overturning breakers, real earthquake generation, frequency dispersion,
regional bathymetry, buildings, erosion, or alongshore geometry. It estimates
what this stated model predicts, not a calibrated real-coast forecast.

## Files and references

- `simulation.py`: parameters, sources, interpolation, boundaries, explicit
  CTCS and nonlinear updates, staged handover, energy accounting, and diagnostics;
  independent of Panel/Bokeh.
- `app.py`: Panel/Bokeh editor, controls, calculation thread, playback, and files.
- `verification.ipynb`: unexecuted analytical comparisons and refinement studies.
- `environment.yml`: dedicated Conda environment with Python and dependencies.
- `requirements.txt`: application and notebook package version bounds.
- `AI_USE.md`: development attribution and verification status.

References:

- GPGN 436/536 course notebooks, Dr. Ge Jin and Dr. Jeff Shragge, especially
  Modules 06, 07, and 08 in `../Class Notes`.
- Final Project Instructions and Grading Policy, Fall 2026, in `../Assignment`.
- [Instructor's demo repository](https://github.com/jinwar/GPGN436_FinalProject_Demo),
  particularly the local Panel apps: separate simulation/UI modules, Bokeh data
  sources, a background calculation thread, and a Panel player informed the
  architecture. The tsunami solver is a new implementation.
- [The shallow water equations, Clawpack Riemann book](https://www.clawpack.org/riemann_book/html/Shallow_water.html).
- Audusse, Bouchut, Bristeau, Klein, and Perthame, *A Fast and Stable Well-Balanced
  Scheme with Hydrostatic Reconstruction for Shallow Water Flows*, SIAM J. Sci.
  Comput., 25(6), 2050-2065, 2004.
  [Author preprint](https://www.math.ntnu.no/conservation/2003/044.html).
- Ritter, A., *Die Fortpflanzung der Wasserwellen*, 1892: analytical dry-bed
  dam-break rarefaction used in the notebook.
- [GeoClaw description](https://www.clawpack.org/geoclaw.html): depth-averaged
  tsunami modeling and wetting/drying context. GeoClaw itself is not a dependency.
- [Panel documentation](https://panel.holoviz.org/) and
  [Bokeh documentation](https://docs.bokeh.org/).

Amplitude-card references:

- [NOAA, The Tsunami Story](https://tsunami.noaa.gov/tsunami-story/): general
  earthquake generation and metre-scale vertical-displacement illustration.
- [Kowalik et al., 2005, Indonesian tsunami source model](https://research.cfos.uaf.edu/tsunami/global/index.html):
  modelled maximum seafloor uplift of 5.07 m for the 2004 event.
- [Saito et al., 2011](https://doi.org/10.1029/2011GL049089): reconstructed 8 m
  peak initial water elevation for the 2011 Tohoku tsunami.
- [Sabeti and Heidarzadeh, 2020](https://doi.org/10.1007/s11069-020-04050-4):
  published 11-16 m initial-amplitude estimates for the 1998 Papua New Guinea
  submarine landslide tsunami; these are reconstructions, not direct source gauges.
- [Grilli et al., 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6697749/):
  modelled leading elevation wave nearly 50 m high near Anak Krakatau following
  its 2018 flank collapse.
- [Higman et al., 2018](https://repository.library.noaa.gov/view/noaa/26556/noaa_26556_DS1.pdf):
  estimated 100 m near-source crest for the 2015 Taan Fiord rockslide tsunami.

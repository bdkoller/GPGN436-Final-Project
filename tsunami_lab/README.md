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
evolution. **Nonlinear shallow-water** uses the nonlinear update throughout.
**CTCS propagation only** uses the class wave stencil throughout, with a fixed
coastline and no flooding. It reports offshore wave height, arrival, speed,
current, and water transport. Moving-shoreline run-up and inundation require
one of the options with nonlinear evolution.

**Current solver:** the nonlinear update uses limited MUSCL reconstruction
and SSP-RK2 to reduce numerical smoothing. CTCS and the PDEs are unchanged.
The original first-order coastal runs remain available as labeled comparisons.

**Verification status:** Benjamin restarted the kernel and ran
`verification.ipynb` against this project's `simulation.py` in the `tsunami-lab`
environment on November 30, 2026. Tests 1-4 have saved
outputs and interpretations: linear CTCS propagation, the nonlinear Ritter
dry-bed problem, still-water balance, and nonbreaking plane-beach run-up.
The run-up test exercises both solver stages and shows smaller changes between
successively finer grids. Its finest results exceed the approximate reference,
and the final nonlinear refinement changes the reported maximum by about 0.34%.
Benjamin also ran the separate smooth-wave energy check and the updated
deep-basin example at 50 m and 25 m. These results support the tested cases,
not arbitrary coastline accuracy or a global second-order convergence claim.
The deep-basin application results are documented
under [Examples and expected behavior](#examples-and-expected-behavior).
Benjamin also executed the new CTCS-only Test 5 and marked its five manual
interface checks complete. It reports a combined grid/time slope of 1.95,
finest gauge surface/current errors of 1.285%, and a transported-volume
difference of +0.0768%. Its interpretation records these results and their
limits. Codex reviewed saved outputs without running numerical or browser checks.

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
notebook. Keep the notebook's working directory at `tsunami_lab`: its direct
`import simulation` loads the neighboring `simulation.py` without path-selection
conditionals. The setup cell prints the imported module's location.

The notebook has five executed tests and an overall summary. It imports the
same `simulation.simulate` used by the app; it does not implement a separate
verification solver. Model defaults are defined by `Model` in `simulation.py`,
and each test describes its overrides, bed, and initial condition.

For a complete reproduction, restart the kernel, run the cells from top to
bottom, inspect the figures and quantitative errors, and save with outputs.
All five tests retain Benjamin's local results and completed interpretations.
The final section summarizes what those results support and their limitations.
No separate numerical solver or additional benchmark dependency is needed.

## Use

Choose **Computation method** in the sidebar. In the default staged option,
**CTCS stage limit (min)** sets a maximum initial CTCS interval (default 40 min).
The solver can switch earlier when the wave reaches coastal guard cells or a
local displacement/flow ratio reaches 5%. The full water-depth and discharge
arrays then continue on the same grid with the nonlinear solver. This is a
single change of method over the whole domain; CTCS does not continue offshore
after the handover. The stage-limit control is enabled only for this staged mode.

The stage limit and automatic triggers are conservative selection heuristics,
not guarantees of physical accuracy. If the initial state already needs
nonlinear treatment, or Manning friction is enabled, CTCS is skipped and the
interface reports that nonlinear evolution starts at t = 0. It does not silently
lower the source amplitude, turn off friction, or claim CTCS steps were taken.
If the simulation ends before a trigger, the interval can remain entirely in
CTCS. The completed summary always reports which steps actually ran.

In **CTCS propagation only**, the same class stencil runs for the requested
**Simulation duration**, without a nonlinear handover. The initial coastline
is fixed and reflecting; initially dry land stays dry. Set **Manning n = 0**;
the app rejects friction in this mode rather than silently ignoring it.
The wet-front control is unused and disabled. A wave exceeding the 5% local
displacement/flow guideline is flagged, but the calculation continues as a
linear-model extrapolation. If a trial would empty an initially wet cell or
become nonfinite, it is rejected and the accepted portion remains available
for playback and CSV download. The summary states the actual duration and
reason for stopping; it does not present a partial run as complete.

The CTCS-only results show the gauge's maximum crest, minimum surface,
crest-to-trough range over the entire record, arrival time, local long-wave
speed sqrt(gH), and peak current magnitude |q/H|. These are measured offshore
at a stated positive initial depth, not at a moving shoreline. CTCS-only targets
**1.5 km offshore**, snapped to the nearest initially wet cell. With no coast,
that distance is measured from the right domain end. The adjustable gauge-distance
control is shown only for the other methods, whose settings are unchanged.
Arrival is the first |eta| reaching
max(10^-9 m, 1% of the absolute source amplitude), so small waves can register.

**Cumulative shoreward water transport** is W integral(max(q, 0) dt) at that
gauge over all accepted time steps, using the **Module 08 trapezoidal rule**.
It appears in the results and a time-history plot. This is water crossing an
offshore section, not flooded-land volume or water retained on land. Repeated
crossings after reflection count again. Wave speed describes propagation;
current describes water motion. Neither predicts flood-front speed.
Run-up and inundation explicitly show **Not calculated** in CTCS-only mode;
their CSV histories contain NaN and their summary values are None, not zero.
The additional CSV columns are `coastal_velocity_m_s`,
`coastal_discharge_m3_s` (Wq), and `shoreward_volume_m3`.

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
   them by flowing over the coastal barrier when nonlinear evolution is used.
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
| Module 06, hyperbolic PDEs | Three-level CTCS wave stencil, initial conditions, boundaries, and CFL stability in the staged and CTCS-only computations |
| Module 07, interpolation | Piecewise linear interpolation of the seafloor |
| Module 08, numerical integration | Rectangular cell sums for volume and energy; trapezoidal time integration of shoreward gauge flow |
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

`Model()` defaults to `solver="hybrid"`; `solver="nonlinear"` selects the
nonlinear-only calculation and `solver="ctcs"` selects CTCS propagation only.
All use `simulate` in `simulation.py`, independently of the UI. The shared CTCS
update adapts the Module 06 centered-in-time,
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

For `solver="ctcs"`, equal time steps fit the full `duration`; `ctcs_duration`
is ignored. There is no coastal guard or automatic nonlinear handover.
The 5% guideline records the first warning time, while loss of positive depth
stops before accepting that trial. This makes reflection at the fixed coast
visible, without claiming that it reproduces a moving shoreline or large-wave
inundation. Its energy uses the linear expression
rho W dx (q²/H + g eta²)/2 on the initial ocean cells, with the existing linear
boundary-energy flux. No nonlinear flux, limiter, Runge-Kutta update, or friction
step runs in this option. Interpolation and integration use Modules 07 and 08.

The hybrid result is not established to be globally second order simply because
CTCS and the smooth, fully wet MUSCL/RK2 update are formally second order.
Limiting, wet/dry treatment, physical linearization, boundary treatment,
discharge interpolation, and switching also affect accuracy.
Tests 1-3 check the stages separately with analytical comparisons and still-water
balance. The executed Test 4 compares plane-beach run-up at four spacings and
repeats its finest grid with the staged solver. Both stages take steps, and
the staged maximum is 0.1259 m below the nonlinear-only result for this case.
Its scalar approximate reference does not establish exact handover or wave-field
accuracy. The saved deep-basin scenario provides a separate complete-application
example with recorded coastal outputs and energy-budget limitations below.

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
L(U)[i] = -(Fhat[i+1/2] - Fhat[i-1/2])/dx
```

Interface states now use piecewise linear MUSCL reconstruction. A monotonized-
central limiter restricts the cell increments of depth h, surface h+b, and
velocity u. Reconstructed velocity is depth weighted so the two face discharges
average to the cell discharge. Bed increments follow from surface minus depth
increments. Cells beside dry cells and at domain boundaries use constant states
for the original robust hydrostatic flux. The bed between editor nodes still
uses the same piecewise linear interpolation.

The explicit SSP-RK2 (Heun) update evaluates the spatial operator twice:

```text
U1 = U + dt L(U)
U2 = U1 + dt L(U1)
U_new = (U + U2)/2
```

With zero Manning friction, the method is formally second order in smooth,
fully wet regions. Limiting and wet/dry treatment reduce the local order near
sharp fronts. The Rusanov flux still introduces numerical smoothing; this is
not an exactly energy-conserving method. It is used after the staged handover,
or throughout when nonlinear-only is chosen, and is distinct from class CTCS.

With variable bed elevation, each interface first uses

```text
b_star = max(b_left, b_right)
h_left_star  = max(0, eta_left  - b_star)
h_right_star = max(0, eta_right - b_star)
q_left_star  = h_left_star  * u_left
q_right_star = h_right_star * u_right
```

The flux is evaluated on these reconstructed states. Its momentum component
gets the left/right pressure corrections g(h_face²-h_star²)/2. A centered
within-cell source, -g h (b_plus-b_minus)/dx, balances the reconstructed bed
slope. Both corrections are needed to preserve a resting surface with the
linear reconstruction. `_interfaces` and `_nonlinear_rhs` show the implementation.

The stability restriction is

```text
dt <= 0.45 dx / max_faces(|u| + sqrt(g h_star))
```

The reconstructed face speeds are checked at both RK stages. Adaptive runs
retry from the accepted state with a smaller dt if the second stage tightens
the limit; fixed-step runs report a CFL error instead. The final step may be
shortened to reach the requested end time. Non-roundoff negative depth at
either Euler stage stops the run instead of being silently clipped. Discharge
is zeroed in cells with h <= 1e-6 m; remaining positive depths are retained,
rather than deleting water mass.

Manning friction uses a local semi-implicit update of q with h held fixed:

```text
q_after = q_before / (1 + dt g n² |q_before| / h^(7/3))
```

This decreases the kinetic energy without reversing the local flow. The actual
discrete reduction is recorded separately from the other energy residuals.
This existing full-step friction treatment follows the RK2 transport update;
when friction is enabled, its first-order splitting limits the combined time order.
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
  of the last consecutively wetted land cell. Its reported location is
  quantized at approximately dx, but total numerical error can be much larger
  because of front smoothing and threshold sensitivity. Run-up elevation
  resolution also depends on local bed slope.
- **Arrival:** the first coastal-gauge time with |eta| >= max(0.01 m, 1% of
  |source amplitude|). It is a reporting threshold, not an exact leading-front
  travel time.

The coastal metrics refer to the first shore to the right of the source. A
submerged ridge or canyon is allowed. Inundation tracking continues into
flooded inland depressions below sea level while the wet path from the coast
remains connected. Initially filled inland lakes and multiple oceans separated
by islands are outside this setup. A steep beach can be poorly resolved even
when the source is well resolved.

Peak metrics and histories use every numerical step. Up to about 350 full
states are retained for animation, at approximately uniform time spacing;
actual times are displayed. Source width must span at least three cells.
The grid limit is 12000 cells. Calculations may use up to 2,000,000 time steps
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
domain boundaries during nonlinear evolution, using the average of both RK
stage fluxes. The volume budget uses the same stage weights. Discarded trial
stages do not contribute to either budget. CTCS instead integrates the linear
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

The current working example uses the MUSCL/RK2 nonlinear update. Benjamin's
saved 50 m and 25 m application runs are linked below, alongside the original
first-order runs for comparison. All maxima refer to the selected 55-minute
simulation window.

For a class-method walkthrough that includes CTCS propagation and nonlinear
run-up, open [deep_basin_gentle_beach.json](examples/deep_basin_gentle_beach.json)
using the sidebar's **Open a saved scenario (.json)** control. It supplies
these settings together:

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
| Requested dx | 50 m |
| Maximum dt | 0.5 s |
| Time stepping | CFL-limited |
| Simulation duration | 55 min |
| Manning n | 0 |
| Cross-section width | 1000 m |
| Water density | 1025 kg/m³ |
| Wet-front reporting threshold | 0.01 m |

The initial 5 m source is 0.5% of the 1000 m offshore depth. Its shoreward
initialization directs the main pulse toward the beach, while the low coastal
slope makes inundation easier to see. CTCS can hand over before its 30-minute
limit if a guard triggers. Nonzero Manning roughness would skip CTCS entirely.
Benjamin ran this scenario through the updated app at 50 m and 25 m spacing.
The saved JSON selects 50 m, and the main results below refer to that run.
To reproduce the working
example, load the JSON, retain its settings, press **Run simulation**, and let
the calculation finish. Loading this file sets the CTCS cap to 30 minutes,
overriding the app's 40-minute startup value. Compare the completed metrics
and summary with the following recorded results; the values are rounded for
display and should be approximately reproduced with the same code and inputs.

| Quantity | Saved result |
| --- | --- |
| Completed simulation time | 55 min (3300 s) |
| Actual Δx | 50 m |
| Actual Δt range | 0.148–0.2272 s |
| Explicit steps | 14714: 6987 CTCS and 7727 nonlinear |
| CTCS constant Δt | 0.2272 s |
| Handover time | 26.45 min (1587.15 s) |
| Coastal gauge | x = 179.675 km; initial depth 3.25 m; 325 m offshore |
| Threshold arrival at the gauge | 34.96 min |
| Peak coastal crest at the gauge | 8.93 m above sea level |
| Maximum run-up within 55 min | 42.19 m above sea level |
| Maximum inundation within 55 min | 16900 m inland from the initial shore at x = 180 km |

Handover occurs before the time cap because the local displacement/depth or
linear flow ratio reaches the 5% threshold. Both stages take steps, and the
wave subsequently reaches the coastal gauge and floods the initially dry
beach. The recorded maximum front is at x = 196.900 km. Run-up measures the
highest wetted cell-center bed elevation; inundation uses the cell edge, so
the two outputs have slightly different spatial offsets on the 1:400 slope.
They are cell-resolved estimates at 50 m spacing and a 1 cm reporting
threshold, not calibrated coastal predictions.

**Recorded energy and volume accounting.** Energy totals refer to the selected
1000 m cross-section width. The final values come from the last CSV record
at 3300 s:

| Quantity | Saved result |
| --- | --- |
| Initial mechanical energy | 1.7786 × 10¹² J |
| Mechanical energy remaining in the domain | 1.1646 × 10¹² J |
| Net outward boundary energy transport | 7.0607 × 10¹⁰ J |
| Manning friction loss | 0 J |
| Unresolved/numerical energy residual | 5.4344 × 10¹¹ J (30.55% of initial energy) |
| Volume-balance residual | 1.80 × 10⁻⁵ m³ |

The volume-balance residual is small relative to the initial water volume of
about 1.5405 × 10¹¹ m³. This is the residual after accounting for boundary
transport; the total water volume itself changes through the open boundary.
The energy residual is substantial. It includes numerical smoothing,
unresolved bore dissipation, and the other diagnostic approximations described
in [Energy and units](#energy-and-units). This run does not separate their
contributions, so the residual cannot be assigned to physical heating or
bottom friction. Friction is disabled. Most of the reported energy residual
accumulates after handover; its value at handover is about 2.88 × 10¹⁰ J.
The large final residual limits quantitative interpretation of this
example, even though the accounting records where energy is represented as
remaining, transported, or unresolved. Agreement with this saved run demonstrates
reproducibility, not energy accuracy or converged coastal predictions.

The recorded comparison uses identical physical settings and run duration:

| Nonlinear update | dx (m) | Energy residual (% of initial) | Maximum run-up (m) | Maximum inundation (m) |
| --- | --- | --- | --- | --- |
| Original first order | 100 | 65.17 | 19.38 | 7800 |
| Original first order | 50 | 51.98 | 26.44 | 10600 |
| Original first order | 25 | 42.39 | 32.34 | 12950 |
| MUSCL/RK2 | 50 | 30.55 | 42.19 | 16900 |
| MUSCL/RK2 | 25 | 30.00 | 44.91 | 17975 |

With MUSCL/RK2, halving spacing from 50 m to 25 m changes run-up by 6.44%
and inundation by 6.36%, compared with about 22% for the original update.
The final residual changes by 0.55 percentage points. This is reduced grid
sensitivity for the reported quantities, not proof of grid independence or
that the remaining roughly 30% residual is entirely physical bore dissipation.
Both updated runs reach their reported run-up maxima near the end of the
window, at 54.82 min and 54.97 min respectively. These records do not establish
the maximum that might occur in a longer run. The input JSON retains 50 m spacing.

**Playback and history interpretation.** The shoreline animation should show
the shoreward pulse reaching the beach and wetting land to the right of the
initial shoreline. The energy animation should show the disturbance moving
from the offshore basin toward the shelf and coast. At the final time, the CSV
still reports a wet front 16.9 km inland. The energy histories record decreasing
in-domain energy and increasing unresolved/numerical residual over the complete
run. Expand **Coastal gauge & energy accounting** to see those histories and
the purple handover marker at 26.45 min. At that marker, the saved record has
a coastal elevation of zero, volume near its initial value, and energy of
about 1.7499 × 10¹² J. These recorded quantities do not establish the accuracy
of the later evolution.

The saved evidence is included alongside the input:

- [Current 50 m app metrics and summary](examples/deep_basin_gentle_beach-text-50dx-muscl.md).
- [Current 50 m every-step result history](examples/deep_basin_gentle_beach-history-50dx-muscl.csv),
  containing 14715 records including the initial state. `solver_phase` changes
  from 0 (CTCS) to 1 (nonlinear) at handover.
- Current 25 m comparison: [app summary](examples/deep_basin_gentle_beach-text-25dx-muscl.md)
  and [result history](examples/deep_basin_gentle_beach-history-25dx-muscl.csv),
  containing 29290 records including the initial state.
- Original first-order 100 m comparison: [app summary](examples/deep_basin_gentle_beach-text-100dx.md)
  and [result history](examples/deep_basin_gentle_beach-history-100dx.csv).
- Original first-order 50 m comparison: [app summary](examples/deep_basin_gentle_beach-text-50dx.md)
  and [result history](examples/deep_basin_gentle_beach-history-50dx.csv).
- Original first-order 25 m comparison: [app summary](examples/deep_basin_gentle_beach-text-25dx.md)
  and [result history](examples/deep_basin_gentle_beach-history-25dx.csv).

These are results from Benjamin's local application run; no additional run
was made when documenting them. The example complements the notebook's
analytical comparisons and idealized beach benchmark.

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

`verification.ipynb` contains these five checks. The saved outputs and tables
below describe Benjamin's November 30 local runs with MUSCL/RK2 and the
subsequently added CTCS-only option. Tests 1-4 retain their benchmark settings;
Test 5 adds a separate comparison. Codex reviewed the saved evidence without
executing the notebook.

1. **CTCS propagation:** a 0.1 m Gaussian over a flat 100 m depth, compared
   with the d'Alembert surface solution at 600 s. Five grids range from
   dx = 1000 to 62.5 m, with CFL-limited time steps. A fixed-grid study at
   dx = 250 m varies dt and compares with both the analytical solution and
   a small-step numerical reference. All these runs remain in CTCS.
2. **Ritter dry-bed dam break:** the nonlinear solver releases a 10 m
   reservoir onto a flat dry bed and is compared with the exact solution at
   200 s. Five grids range from dx = 100 to 6.25 m. Depth/discharge errors,
   matched-threshold front errors, and a fixed-grid CFL study are reported.
3. **Still-water balance:** the continental-shelf bed with zero disturbance
   runs for one hour at dx = 100 m using nonlinear evolution. Depth and
   discharge departures from the exact rest state are reported.
4. **Plane-beach run-up:** a nonbreaking solitary-shaped pulse with H/d = 0.019
   approaches a 1:19.85 slope from 100 m depth. Nonlinear runs at dx = 10, 5,
   2.5, and 1.25 m compare the app's reported maximum run-up with the Synolakis
   asymptotic law. The finest case repeats with the staged solver and reports
   actual stage counts, handover, and the change from nonlinear-only. Plots
   show run-up histories, reference differences, and shoreline snapshots.
5. **CTCS-only propagation and gauge outputs:** a 0.1 m Gaussian over a flat
   100 m depth, centered at 80 km in a 100 km domain, runs for 600 s at
   dx = 62.5, 31.25, and 15.625 m. The same d'Alembert reference checks the
   surface and current, and an exact Gaussian time integral checks shoreward
   water transport at the actual gauge coordinate near 98.5 km. Step counts,
   completion past an unused 60 s stage cap, gauge placement, and unavailable
   run-up/inundation values are checked. Benjamin also marked all five manual
   reporting checks complete in the notebook.

Saved results from the executed Tests 1-3 include:

| Check | Measured result |
| --- | --- |
| CTCS at dx = 250 m | Relative L2 surface error 0.006703; maximum pointwise error 0.3387 mm for a 50 mm pulse |
| CTCS grid/time refinement | Fitted order 2.00 when dx and dt shrink together; fixed-grid differences from the small-dt reference have fitted order 2.09 |
| Ritter at dx = 12.5 m | Relative L1 error 0.001169 for depth and 0.005021 for discharge; maximum depth error 0.057 m |
| Ritter grid refinement | Fitted depth/discharge orders 0.99 and 0.98 over the tested grids |
| Ritter thin front at dx = 6.25 m | The 0.01 m threshold front lags the exact matched-threshold position by about 49 m; the 0.5 m threshold error is about -2 m |
| Still water after one hour | 9029 steps; maximum depth departure 7.64e-12 m and maximum discharge magnitude 1.25e-9 m²/s |

Test 4's saved maximum-run-up results use a reference of **8.8974 m**:

| Solver | dx (m) | Maximum run-up (m) | Difference from reference (%) |
| --- | --- | --- | --- |
| Nonlinear | 10 | 8.3123 | -6.58 |
| Nonlinear | 5 | 8.9421 | +0.50 |
| Nonlinear | 2.5 | 9.1310 | +2.63 |
| Nonlinear | 1.25 | 9.1625 | +2.98 |
| Staged CTCS + nonlinear | 1.25 | 9.0365 | +1.56 |

Successive nonlinear grid refinements raise the maximum by 0.6297, 0.1889,
and 0.0315 m. The final change, from 2.5 m to 1.25 m, is about 0.34% of the
2.5 m result. The decreasing increments suggest less sensitivity to spacing,
but do not establish a grid-independent answer or a convergence order.

Agreement with the reference is not monotonic: the 5 m result is 0.50%
above it, while the finest nonlinear result is 2.98% above it. The closer
5 m match may include cancellation between numerical and reference effects;
it does not establish 0.50% numerical accuracy. The reference is approximate,
and this experiment does not isolate the cause of the remaining difference.
The finest-grid bed-elevation increment is 0.0630 m, a reporting scale rather
than a bound on the total run-up error. All four grids are retained.

The finest staged run takes **2549 CTCS steps and 12736 nonlinear steps**,
switching at **45.78 s** when the signal reaches the coastal guard cells.
Its maximum is 0.1259 m (about 1.37%) below nonlinear-only, approximately two
bed-elevation increments at this grid. Reported inundation is 180.00 m versus
182.50 m for nonlinear-only
and a zero-depth reference excursion of 176.61 m. The app measures run-up at a
wet cell center and inundation at a cell edge, so these measures do not have
identical spatial offsets. Both finest-grid runs exceed the reference maximum;
the staged result is closer to it in this comparison, which alone does not
prove that the staged method is more accurate. This is evidence that both
stages ran and records their effect on this output; it is not an exact
handover-accuracy test. The finest nonlinear peak occurs at 175.57 s;
shoreline snapshots use the stored frame nearest each run's own peak time.

In the nonsmooth Ritter problem, limiting and the dry front give measured
refinement rates near one; this is not a measurement of formal accuracy for
smooth wet flow. Reducing the CFL limit from 0.45 to 0.075 at fixed dx = 25 m
reduces relative L1 depth error from 0.002325 to 0.002120 and discharge error
from 0.009943 to 0.008910. The corresponding step count rises from 355 to 2096.
This fixed-grid comparison does not isolate a temporal convergence order.

The small-step reference retains finite temporal error. Its difference from
another numerical run estimates time-discretization differences on the same
grid; its analytical error is predominantly spatial in this test, rather than
an exact pure spatial error. The lower analytical error at the larger CTCS
step is specific to the tested case and steps. Reducing dt at fixed dx stays
within the CFL upper bound but does not necessarily reduce total error.

The Ritter front lag is a limitation observed in that problem, not proof that
every coastal prediction underestimates inundation. The still-water result
supports balance to roundoff for the tested state, without establishing moving
beach accuracy. The full coastal application does not need its own analytical
solution; the deep-basin working example above records its reproducible outputs
and limitations. The first three checks establish neither handover accuracy nor moving-beach run-up accuracy;
Test 4 adds the limited run-up evidence described above.

Test 4 is a focused run-up reference check. Its reference is
`R/d = 2.831 sqrt(cot(beta)) (H/d)^(5/4)` for a small nonbreaking wave.
It is an asymptotic maximum, not an exact time-dependent solution. The source
width and initial flow follow the benchmark approximation. The identical pulse
in both modes has tails below 0.001 of its peak removed, omitting about 0.05%
of the ideal pulse volume and keeping the initial signal away from the coastal
guard. This modification is documented in the notebook and contributes to
reference uncertainty. It does not alter the solver or its trigger thresholds.

The reported run-up retains the app's 0.01 m wet-front threshold; the reference
uses a zero-depth contact line. Interpret differences in light of that mismatch,
bed-cell quantization, numerical smoothing, and the approximate reference.
Grid refinement measures sensitivity rather than guaranteeing convergence to
this particular law. These calculations do not isolate the contributions from
the reporting threshold, initial-condition approximation, cutoff, and numerical
error. They support this one nonbreaking plane-beach case, without establishing
accuracy for arbitrary coastal geometry or breaking waves.

Test 5's saved CTCS-only results are:

| dx (m) | Final surface relative L2 error | Gauge surface relative L2 error | Gauge current relative L2 error | Transport difference (%) |
| --- | --- | --- | --- | --- |
| 62.5 | 0.1992 | 0.1694 | 0.1676 | -0.2773 |
| 31.25 | 0.05320 | 0.05050 | 0.05035 | +0.2877 |
| 15.625 | 0.01336 | 0.01285 | 0.01285 | +0.0768 |

The fitted surface-error slope is 1.95, supporting approximately second-order
combined space/time refinement for this smooth constant-depth problem. All
runs reach 600 s with zero nonlinear steps, no handover, and no linearity
warning. The coarse surface error is about 20%, so adequate resolution still
matters. The finest gauge is 1507.812 m from the right domain end, within
half a cell of the 1.5 km target.

At the finest grid, the crest is 0.049984 m against 0.050000 m, arriving
0.1623 s after the analytical crest. Speed measured from crest travel is
31.3123 m/s against 31.3209 m/s; peak current is 0.015646 m/s against
0.015660 m/s. Threshold arrival is one 0.2245 s solver step earlier than
the sampled analytical reference. Reported water transport is 27757.5504 m³
against 27736.2487 m³, about 21.30 m³ or 0.0768% high. Transport-error
magnitudes are not monotonic across all three grids, so no transport
convergence order is claimed. This comparison covers only the 600 s window,
not the full pulse or flooding. The manual checks document reporting behavior;
the test does not establish variable-depth accuracy, CTCS-only energy
conservation, or physical accuracy beyond the linearity guideline.

Green's law (amplitude proportional to h0^(-1/4)) is a gradual-depth,
small-amplitude approximation; it should not be extrapolated to zero depth
as an infinite shoreline amplitude or used in place of wetting/drying.

## Scope and limitations

The shallow-water approximation assumes hydrostatic pressure, long wavelengths
relative to water depth, and depth-averaged horizontal flow. Sharp ridges,
short source widths, large slopes, large nonlinear disturbances, open-boundary
reflections, and coarse nearshore cells can all affect accuracy. Limited
reconstruction reduces smoothing in smooth wet regions but reverts to constant
states beside dry cells. Use the notebook to quantify refinement behavior;
the measured order depends on the tested solution and norm. Halving dt alone does not remove
spatial smoothing. Coastal run-up needs its own refinement study and should
not be assumed accurate merely because a flat-bottom test looks reasonable.
The staged approximation also depends on the handover duration and heuristic
triggers. Some setups legitimately start nonlinear evolution immediately; these
do not demonstrate use of CTCS. Use actual stage counts when presenting class
method evidence. CTCS numerical dispersion is distinct from physical frequency
dispersion, which is absent from all three modes. CTCS-only additionally retains
a fixed coastline and becomes a flagged linear extrapolation beyond its
small-disturbance guideline; its offshore transport cannot establish flooding.

This is an educational cross-section experiment. It does not resolve vertical
motion, overturning breakers, real earthquake generation, frequency dispersion,
regional bathymetry, buildings, erosion, or alongshore geometry. It estimates
what this stated model predicts, not a calibrated real-coast forecast.

## Comparing the nonlinear update

`energy_check.py` is optional. Neither the app nor the verification notebook
imports it; it is a separate diagnostic for smooth-wave energy behavior.

From a Bash terminal in `tsunami_lab`, activate `tsunami-lab` and run
`python energy_check.py`. This small nonlinear-only study uses a 0.1 m Gaussian
over a flat 100 m bed, with reflecting boundaries, no friction, and a source
far from the walls. It prints energy residuals and volume-balance errors for
250, 125, and 62.5 m grids without saving files. Compare residual magnitudes
across grids; this smooth case is intended to expose numerical energy drift
without a shoreline or breaking-wave interpretation. It has no preset pass
threshold. Benjamin ran it and reported the following terminal output:

| dx (m) | Steps | Energy residual (% of initial) | Boundary export (J) | Volume-balance residual (m³) |
| --- | --- | --- | --- | --- |
| 250 | 183 | 0.43288092 | 0 | 0 |
| 125 | 363 | 0.05339065 | 0 | -1.90735e-6 |
| 62.5 | 723 | 0.00635314 | 0 | -1.90735e-6 |

The residual magnitude falls by about a factor of eight per refinement and
volume errors are at roundoff scale for this case. Energy is an integrated
diagnostic; this trend does not establish third-order solution accuracy or
separate physical and numerical losses in a coastal bore.

To repeat the coastal comparison, restart Panel, load
`examples/deep_basin_gentle_beach.json`, and run it at 50 m and 25 m with all
other inputs unchanged. The saved `muscl` summaries and histories record those
updated runs, while the original files retain the first-order baselines.
Compare quantities at the same grid and duration. For notebook verification
after any future solver change, restart the kernel before running all five
tests so `import simulation` does not reuse an older module. A smaller coastal
residual alone does not verify the solver.

## Files and references

- `simulation.py`: parameters, sources, interpolation, boundaries, explicit
  CTCS and nonlinear updates, staged handover, energy accounting, and diagnostics;
  independent of Panel/Bokeh.
- `app.py`: Panel/Bokeh editor, controls, calculation thread, playback, and files.
- `verification.ipynb`: five executed checks with saved outputs and interpretations:
  CTCS propagation, Ritter dam break, still-water balance, and plane-beach
  run-up with a staged-solver comparison, and CTCS-only propagation with
  analytical gauge/current/transport comparisons; nonlinear outputs use MUSCL/RK2.
- `energy_check.py`: a manually run smooth-wave energy refinement comparison
  using the nonlinear app solver.
- `environment.yml`: dedicated Conda environment with Python and dependencies.
- `requirements.txt`: application and notebook package version bounds.
- `AI_USE.md`: development attribution and verification status.
- `examples/`: saved scenario inputs, plus the deep-basin app summary and
  every-step CSV history used for the documented working example.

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
- [Delestre et al., FullSWOF numerical-method description, Section 4](https://www.idpoisson.fr/lucas/wp-content/uploads/sites/33/2018/12/DeDaJaLuLaCo14.pdf):
  limited linear reconstruction, depth-weighted velocities, hydrostatic source
  corrections, and Heun time stepping. FullSWOF is not a project dependency.
- Ritter, A., *Die Fortpflanzung der Wasserwellen*, 1892: analytical dry-bed
  dam-break rarefaction used in the notebook.
- [Synolakis, 1987, The runup of solitary waves](https://doi.org/10.1017/S002211208700329X):
  nonbreaking plane-beach run-up theory.
- [NOAA, Solitary Wave on a Canonical Beach](https://nctr.pmel.noaa.gov/benchmark/Laboratory/Laboratory_CanonicalBathymetry/index.html):
  benchmark geometry, source positioning, and nonbreaking-wave context.
- [Zhang et al., 2017, NHWAVE benchmark report, Section 4.1](https://bpb-us-w2.wpmucdn.com/sites.udel.edu/dist/0/7241/files/2018/03/CACR-17-03-Zhang-etal-NHWAVE-1z0zfv5.pdf):
  the run-up law and its use as a reference. NHWAVE is not a project dependency.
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

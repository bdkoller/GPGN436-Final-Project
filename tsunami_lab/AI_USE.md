# AI use and verification status

Benjamin Koller used OpenAI Codex to read the supplied class notes and assignment,
discuss modeling scope, and draft the numerical model, Panel interface,
documentation, and example scenarios.
The selected model is a one-dimensional depth-averaged tsunami cross-section.

The implementation uses NumPy rather than an existing specialized tsunami
simulator. Codex drafted the variable-depth CTCS update, Taylor start, discharge
reconstruction, handover logic, nonlinear shallow-water flux, hydrostatic bed
correction, wet/dry handling, energy diagnostics, and interface controls.
The CTCS stage connects to Module 06; the nonlinear shoreline treatment extends
beyond the supplied class wave stencil. The complete staged calculation is not
claimed to be second order simply because its initial stage uses CTCS.

Benjamin selected `verification.ipynb` as the sole verification notebook and
ran the original update on November 28, 2026, then restarted the kernel and
reran all four tests locally with MUSCL/RK2 on November 30, 2026. Its saved
setup output identifies this project's `tsunami_lab/simulation.py`. The notebook
calls the same `simulation.simulate` as the app for four checks: a linear
d'Alembert wave, the nonlinear Ritter dry-bed problem, still-water balance,
and nonbreaking plane-beach run-up against an asymptotic reference.
The numerical tables and interpretations describe that student-run evidence.

Codex reviewed the selected notebook and revised its direct import, comment
formatting, model-default reference, CFL/error explanations, limitations, plot
labels, and dry-land mask. The benchmark inputs and notebook calculations
are unchanged; the nonlinear solver imported by the notebook was subsequently
upgraded as described below.
Codex did not execute the notebook, application, tests, browser checks, or
installation checks.

The analytical tests provide evidence for the individual solver paths under
the stated conditions. They do not establish exact coastal run-up, handover
accuracy, or a calibrated prediction for a real coastline. Thin-front lag in
the Ritter test remains a documented limitation. The synthetic Deep basin and
gentle beach preset and its 200 km JSON scenario were drafted by Codex.
Benjamin ran the full coastal example at 100 m and 50 m spacing and saved
the app summaries and CSV histories. Codex read those files and documented
the measured outputs, solver stages, and energy-budget limitations in the README.
At Benjamin's request, the saved input uses 50 m spacing. The original 50 m
run has a 51.98% energy residual and differs substantially from the original
100 m result; both remain labeled first-order comparisons.
Benjamin also ran the original update at 25 m spacing; its saved residual is
42.39%, with 32.34 m run-up and 12950 m inundation. These three grids remain
comparison baselines rather than outputs of the subsequent solver revision.

On November 30, 2026, at Benjamin's request on a separate development branch,
Codex replaced the nonlinear spatial update with limited MUSCL reconstruction,
depth-weighted face velocities, the matching within-cell bed correction, and
two-stage SSP-RK2. Boundary volume and energy fluxes now use the same two-stage
weights, and both stages enforce CFL limits. The class CTCS stage, PDEs,
handover, and energy diagnostic were retained. Existing full-step Manning
friction was retained; a global second-order claim with friction or wet/dry
fronts is not made.

Codex added the optional `energy_check.py` for a smooth nonlinear-wave energy
refinement comparison. Benjamin ran it and reported residuals of 0.43288092%,
0.05339065%, and 0.00635314% for 250, 125, and 62.5 m grids, with zero boundary
export and volume-balance errors at roundoff scale. This energy diagnostic is
not a measurement of the solution's convergence order.

Benjamin also ran the updated coastal example at 50 m and 25 m and saved
the `muscl` summaries and histories. Their residuals are 30.55% and 30.00%,
with run-up of 42.19 m and 44.91 m and inundation of 16900 m and 17975 m.
Run-up changes by about 6.44% between those grids. These are maxima within
55 minutes, reached near the end of the interval. Remaining numerical losses
and bore dissipation have not been separated.

The kernel-restarted notebook now reports Ritter relative L1 depth/discharge
errors of 0.001169 and 0.005021 at 12.5 m, refinement slopes of 0.99 and 0.98,
and a finest 1 cm front lag of about 49 m. Still-water departures remain tiny.
The final plane-beach refinement changes reported run-up by 0.0315 m, about
0.34%. The finest staged run takes 2549 CTCS and 12736 nonlinear steps.
Its asymptotic-reference and reporting-threshold limitations remain explicit.

Codex read Benjamin's saved outputs and updated the notebook's markdown,
README, completion lists, and presentation notes to match. No code cells,
benchmark settings, or saved numerical outputs were changed by these
documentation edits. No simulations, energy-check runs, tests, notebook cells, or browser
checks were executed by Codex for this revision. These checks support the
stated cases, not arbitrary coastal accuracy or a globally second-order solver.

Codex also researched and drafted the amplitude and source-width help cards,
including historical source-scale references and the distinction between
source breadth and the cross-section width used to scale energy and volume.
Those comparisons describe displacement scales rather than reproducing the
historical events.

On November 30, 2026, Codex added **CTCS propagation only** at Benjamin's request.
It reuses the Module 06 wave update for the requested duration, without invoking
the nonlinear update. Piecewise linear bathymetry and rectangular energy sums
retain the Module 07/08 connections; new offshore water-transport histories use
the Module 08 trapezoidal rule. CTCS-only energy and current use fixed initial
depth. The interface distinguishes nearshore measurements from flooding,
reports run-up and inundation as not calculated, flags the linearity guideline,
and retains partial results if a trial would dry an initially wet cell. The
existing staged default and nonlinear method remain available. No notebook
cells or saved benchmark outputs were changed. Codex did not run simulations,
tests, notebook cells, browser checks, or other validation for this addition;
the saved verification evidence above predates this new selection and diagnostics.

Codex then added Test 5 to `verification.ipynb`, matching the notebook's existing
problem/setup, analytical comparison, refinement, and interpretation format.
It directly selects CTCS-only, compares three grids against d'Alembert's surface
and discharge, and checks the gauge current and transported volume against the
exact Gaussian flow integral. It also includes manual app-reporting checks.
Tests 1-4 and their saved outputs were retained. Benjamin subsequently ran the
new cells and marked all five manual interface checks complete. The three
grids reach 600 s with zero nonlinear steps and no saved errors. Their fitted
surface-error slope is 1.95; the finest gauge surface/current errors are
1.285%, and transported volume is 0.0768% high against the exact finite-window
integral. Volume-error magnitudes are not monotonic over all three grids.
Codex read these saved outputs and updated the notebook's markdown, README,
and completion lists. No code cells, numerical settings, or saved outputs
were changed by those interpretation edits. Codex did not run simulations,
notebook cells, tests, or browser checks. The results support this small
constant-depth case, not general coastal accuracy or CTCS-only energy conservation.

The course notes, instructor's demo, numerical-method sources, bathymetry
context, and source-scale studies are acknowledged in
[README.md](README.md#files-and-references). Benjamin remains responsible for
reviewing the code and results, completing runtime checks, and understanding
the governing equations, numerical methods, assumptions, and limitations.

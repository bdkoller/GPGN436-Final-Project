# AI use and verification status

Benjamin Koller used OpenAI Codex to read the supplied class notes and assignment,
discuss modeling scope, and draft the numerical model, Panel interface,
documentation, example scenarios, and an earlier verification-notebook draft.
The selected model is a one-dimensional depth-averaged tsunami cross-section.
Benjamin reports no Claude assistance.

The implementation uses NumPy rather than an existing specialized tsunami
simulator. Codex drafted the variable-depth CTCS update, Taylor start, discharge
reconstruction, handover logic, nonlinear shallow-water flux, hydrostatic bed
correction, wet/dry handling, energy diagnostics, and interface controls.
The CTCS stage connects to Module 06; the nonlinear shoreline treatment extends
beyond the supplied class wave stencil. The complete staged calculation is not
claimed to be second order simply because its initial stage uses CTCS.

Benjamin selected `verification.ipynb` as the sole verification notebook and
reran it in the local `tsunami-lab` environment on November 28, 2026. Its saved
setup output identifies this project's `tsunami_lab/simulation.py`. The notebook
calls the same `simulation.simulate` as the app for four checks: a linear
d'Alembert wave, the nonlinear Ritter dry-bed problem, still-water balance,
and nonbreaking plane-beach run-up against an asymptotic reference.
The numerical tables and interpretations describe that student-run evidence.

Codex reviewed the selected notebook and revised its direct import, comment
formatting, model-default reference, CFL/error explanations, limitations, plot
labels, and dry-land mask. Benjamin reran Tests 1-3 and saved their refreshed
outputs. Those existing benchmark inputs and solver calculations are unchanged.
Codex did not execute the notebook, application, tests, browser checks, or
installation checks.

At Benjamin's request, Codex added Test 4 in the same notebook style: a
nonbreaking plane-beach run-up check using the Synolakis asymptotic maximum
reference, nonlinear grid refinement, and one finest-grid staged comparison.
Codex consulted the original study, NOAA benchmark description, and the
University of Delaware benchmark report cited in the README. The setup ties
source width and flow to the benchmark and documents a small finite-tail
cutoff, the app's wet-front reporting threshold, and the reference's limits.
Test 4 calls the existing simulator rather than introducing a separate solver.
Benjamin extended its spacing list to 10, 5, 2.5, and 1.25 m and reran the
test after Codex raised the model's cell limit from 6000 to 12000 at his request.
That limit change leaves the numerical equations and updates unchanged.
Benjamin saved the refreshed tables and plots. Codex read those outputs and
updated the interpretation, overall summary, documentation, and presentation notes.
The finest nonlinear run gives 9.1625 m run-up, 2.98% above the 8.8974 m
approximate reference. The staged run gives 9.0365 m, 1.56% above it, and
takes both CTCS and nonlinear steps. The last refinement changes nonlinear
run-up by 0.2834 m, about 3.2%. The interpretation retains all four grids
and distinguishes shrinking changes between grids from the nonmonotonic
agreement with the reference. No grid-independent accuracy is claimed.
Codex did not execute these calculations or change their inputs during this
documentation update.

The analytical tests provide evidence for the individual solver paths under
the stated conditions. They do not establish exact coastal run-up, handover
accuracy, or a calibrated prediction for a real coastline. Thin-front lag in
the Ritter test remains a documented limitation. The synthetic Deep basin and
gentle beach preset and its 200 km JSON scenario were drafted by Codex.
Benjamin ran the full coastal example at 100 m and 50 m spacing and saved
the app summaries and CSV histories. Codex read those files and documented
the measured outputs, solver stages, and energy-budget limitations in the README.
At Benjamin's request, the saved example now uses 50 m spacing. Its energy
residual remains 51.98%, and the two grids give substantially different run-up
and inundation, so these results are described as grid-dependent estimates.
No higher-order solver update was added and no simulation was run by Codex.

Codex also researched and drafted the amplitude and source-width help cards,
including historical source-scale references and the distinction between
source breadth and the cross-section width used to scale energy and volume.
Those comparisons describe displacement scales rather than reproducing the
historical events.

The course notes, instructor's demo, numerical-method sources, bathymetry
context, and source-scale studies are acknowledged in
[README.md](README.md#files-and-references). Benjamin remains responsible for
reviewing the code and results, completing runtime checks, and understanding
the governing equations, numerical methods, assumptions, and limitations.

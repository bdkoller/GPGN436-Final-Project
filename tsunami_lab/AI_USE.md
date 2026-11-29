# AI use and development status

Benjamin Koller used OpenAI Codex to read the supplied class notes and assignment,
discuss modeling scope, and draft the numerical model, Panel interface,
documentation, sample scenario, and verification notebook. The selected scope
is a one-dimensional depth-averaged tsunami cross-section, following a discussion
of the larger scope of a full x-z fluid model.

The implementation uses NumPy rather than an existing specialized tsunami
simulator. The nonlinear flux and hydrostatic shoreline treatment are extensions
of the explicit wave/CFL concepts in class. The default computation now adapts
the Module 06 CTCS wave stencil to linear, variable-depth shallow-water
propagation, then transfers the complete depth and discharge state once to the
nonlinear solver. The original nonlinear-only computation remains selectable.
Codex drafted the CTCS Taylor start, staggered discharge reconstruction, handover
triggers, interface controls, documentation, and notebook comparisons. On November
28, 2026, the notebook was simplified to four checks: exact linear CTCS propagation
with grid/time refinement, an exact nonlinear dry-bed dam break, still-water
balance, and a two-grid deep-basin example. Duplicate small-wave studies and
standalone handover/solver-comparison sweeps were removed. The hybrid's
nonlinear stage is still an extension beyond the class wave stencil; the full
calculation is not claimed to be second order or verified merely by using CTCS.
Relevant external references and the instructor's demo
are acknowledged in README.md.

Codex also drafted the synthetic Deep basin and gentle beach bathymetry preset
and its saved 200 km scenario, with a shoreward Gaussian source and a longer
CTCS stage limit. These are suggested experiment inputs, not measured results
or a surveyed coastal profile; no run-up or handover outcome has been verified.

Codex researched and drafted the source-amplitude reference card, including
links to the cited NOAA explanation and historical source/near-source studies.
The comparisons describe displacement scales, not calibrated event simulations.
Codex also drafted the matching source-width card explaining the width scale,
energy and duration effects, and the separate cross-section-width parameter.

At the user's instruction, Codex did not execute the application, numerical
comparisons, test suites, browser checks, or other validation commands. The
verification notebook has no saved computed outputs. Its figures and error
tables must be generated, reviewed, and saved by the student before submission.
No numerical pass/fail, convergence rate, run-up value, or functioning-runtime
claim is made based on unexecuted code.

The student is responsible for reviewing the code, running independent
verification, understanding the governing equations and numerical extensions,
and explaining assumptions and limitations during the final presentation.

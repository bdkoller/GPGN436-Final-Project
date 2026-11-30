"""UI-independent 1-D staged CTCS and nonlinear shallow-water solvers.

Coordinates are metres, seconds, kilograms, and joules. The bed elevation b is
positive upwards; still-water level is z = 0. Read README.md before interpreting
results. No specialized simulation package is used.
"""

from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np


WAVELETS = ("Gaussian uplift", "Ricker wavelet", "N-wave", "Solitary-shaped pulse")
DIRECTIONS = ("Both directions", "Toward shore (+x)", "Offshore (-x)")
BOUNDARIES = ("Open", "Reflecting")
MAX_STEPS = 2_000_000
MAX_CELL_UPDATES = 1_200_000_000
SOLVERS = {
    "CTCS propagation + nonlinear run-up": "hybrid",
    "Nonlinear shallow-water": "nonlinear",
    "CTCS propagation only": "ctcs",
}
PRESETS = {
    "Continental shelf": (
        (0, -1200), (8000, -1200), (17000, -1100), (26000, -1300),
        (32000, -650), (40000, -180), (47000, -25), (50000, 0), (60000, 50),
    ),
    "Plane beach": ((0, -600), (18000, -600), (50000, 0), (60000, 187.5)),
    # Stored on the common 60 km preset scale; intended dimensions use 200 km.
    "Deep basin and gentle beach": (
        (0, -1000), (42000, -1000), (48000, -200),
        (53400, -20), (54000, 0), (60000, 50),
    ),
    "Submerged ridge": (
        (0, -1000), (15000, -1000), (23000, -180), (28000, -180),
        (35000, -900), (42000, -200), (50000, 0), (60000, 80),
    ),
    "Submarine canyon": (
        (0, -900), (18000, -900), (27000, -450), (33000, -1600),
        (39000, -500), (46000, -60), (50000, 0), (60000, 60),
    ),
    # Simplified Delfland regional profile, not a surveyed transect; see README.
    "Netherlands - Delfland coast": (
        (0, -35), (30000, -25), (42000, -20), (48000, -8),
        (49500, -4), (50000, 0), (50150, 3), (50450, 12),
        (51000, 0), (52500, -2), (56000, -4), (60000, -3),
    ),
}


@dataclass(frozen=True)
class Model:
    length: float = 60000.0
    dx: float = 75.0
    dt: float = 0.5
    duration: float = 1500.0
    amplitude: float = 2.0
    source_x: float = 16000.0
    source_width: float = 4000.0
    wavelet: str = "Ricker wavelet"
    direction: str = "Both directions"
    density: float = 1025.0
    width: float = 1000.0
    gravity: float = 9.81
    manning: float = 0.0
    left_boundary: str = "Open"
    right_boundary: str = "Reflecting"
    adaptive: bool = True
    cfl: float = 0.45
    dry_depth: float = 1e-6
    front_depth: float = 0.01
    gauge_offset: float = 300.0
    max_frames: int = 350
    solver: str = "hybrid"
    ctcs_duration: float = 2400.0
    linear_tolerance: float = 0.05

    def __post_init__(self):
        positive = ("length", "dx", "dt", "duration", "source_width", "density",
                    "width", "gravity", "dry_depth", "front_depth", "gauge_offset",
                    "ctcs_duration", "linear_tolerance")
        for name in positive:
            value = getattr(self, name)
            if not np.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive.")
        if not np.isfinite(self.amplitude) or not np.isfinite(self.source_x):
            raise ValueError("Source amplitude and position must be finite.")
        if not 0 <= self.source_x <= self.length:
            raise ValueError("Place the source inside the horizontal domain.")
        if not np.isfinite(self.manning) or not 0 <= self.manning <= 0.2:
            raise ValueError("Manning roughness must be between 0 and 0.2 s/m^(1/3).")
        if not 0 < self.cfl <= 0.45:
            raise ValueError("Use a CFL number between 0 and 0.45.")
        if not 2 <= self.max_frames <= 501:
            raise ValueError("Choose between 2 and 501 saved frames.")
        if self.wavelet not in WAVELETS or self.direction not in DIRECTIONS:
            raise ValueError("Unknown wavelet or propagation direction.")
        if self.left_boundary not in BOUNDARIES or self.right_boundary not in BOUNDARIES:
            raise ValueError("Unknown boundary condition.")
        if self.solver not in SOLVERS.values():
            raise ValueError("Unknown computation method.")
        if self.linear_tolerance > 0.1:
            raise ValueError("Use a CTCS linearity threshold no larger than 0.1.")
        if self.front_depth < self.dry_depth:
            raise ValueError("The shoreline reporting threshold must exceed the dry tolerance.")
        if not 20 <= self.cells <= 12000:
            raise ValueError("Choose a grid with 20 to 12000 cells; adjust domain length or dx.")

    @property
    def cells(self):
        return int(np.ceil(self.length / self.dx))

    @property
    def actual_dx(self):
        return self.length / self.cells


@dataclass
class Result:
    model: Model
    nodes: np.ndarray
    x: np.ndarray
    bed: np.ndarray
    times: np.ndarray
    depth: np.ndarray
    discharge: np.ndarray
    history: dict
    summary: dict
    shoreline: Optional[float]
    gauge_index: Optional[int]
    maximum_depth: np.ndarray
    reference_depth: np.ndarray
    handover_depth: Optional[np.ndarray] = None
    handover_discharge: Optional[np.ndarray] = None

    @property
    def surface(self):
        return self.depth + self.bed[None, :]


class SimulationCancelled(Exception):
    """Raised only when the caller requests cancellation."""


def preset_nodes(name="Continental shelf", length=60000.0):
    nodes = np.asarray(PRESETS[name], dtype=float).copy()
    nodes[:, 0] *= length / 60000.0
    return nodes


def normalize_nodes(nodes, length):
    """Sort control points and require a single-valued bed spanning the domain."""
    a = np.asarray(nodes, dtype=float)
    if a.ndim != 2 or a.shape[1] != 2 or not 2 <= len(a) <= 64:
        raise ValueError("The bed needs 2 to 64 (x, z) control points.")
    if not np.all(np.isfinite(a)):
        raise ValueError("All seafloor coordinates must be finite.")
    a = a[np.argsort(a[:, 0])].copy()
    tolerance = max(1e-6, length * 1e-9)
    if np.any(np.diff(a[:, 0]) <= tolerance):
        raise ValueError("Seafloor nodes must have distinct x coordinates.")
    if abs(a[0, 0]) > tolerance or abs(a[-1, 0] - length) > tolerance:
        raise ValueError("Keep endpoint nodes at x = 0 and x = domain length.")
    if np.any(a[:, 0] < -tolerance) or np.any(a[:, 0] > length + tolerance):
        raise ValueError("Keep every seafloor node inside the horizontal domain.")
    if np.any(np.abs(a[:, 1]) > 12000):
        raise ValueError("Use bed elevations between -12000 and 12000 m.")
    a[0, 0], a[-1, 0] = 0.0, length
    return a


def wavelet_shape(r, shape):
    """Spatial profiles of unit peak magnitude; r = (x - source_x)/width."""
    r = np.asarray(r, dtype=float)
    if shape == "Gaussian uplift":
        return np.exp(-0.5 * r**2)
    if shape == "Ricker wavelet":
        return (1 - r**2) * np.exp(-0.5 * r**2)
    if shape == "N-wave":
        return r * np.exp(0.5 * (1 - r**2))
    if shape == "Solitary-shaped pulse":
        return 1 / np.cosh(np.clip(r, -350, 350))**2
    raise ValueError("Unknown spatial wavelet.")


def grid(model, nodes):
    nodes = normalize_nodes(nodes, model.length)
    x = (np.arange(model.cells) + 0.5) * model.actual_dx
    # Module 07: piecewise first-degree interpolation, with no extrapolation.
    bed = np.interp(x, nodes[:, 0], nodes[:, 1])
    return x, bed


def still_water_depth(nodes, x, bed, dry_depth=1e-6):
    """Fill only the ocean connected to the left edge, up to its first shore.

    Land behind that shore starts dry even if its elevation falls below zero.
    Locate the barrier on the piecewise linear nodes, not just the cell centers.
    """
    h0 = np.maximum(-np.asarray(bed), 0.0)
    if nodes[0, 1] >= -dry_depth:
        return np.zeros_like(h0)
    coast = shoreline_to_right(nodes, float(nodes[0, 0]))
    if coast is not None:
        h0 = np.where(np.asarray(x) < coast, h0, 0.0)
    return h0


def initial_state(model, nodes, x, bed):
    h0 = still_water_depth(nodes, x, bed, model.dry_depth)
    if np.interp(model.source_x, nodes[:, 0], nodes[:, 1]) >= -model.dry_depth:
        raise ValueError("Place the source over initially wet seafloor (b < 0).")
    source_i = int(np.argmin(abs(x - model.source_x)))
    if h0[source_i] <= model.dry_depth:
        raise ValueError("The source cell is dry. Place the source in the connected offshore water; inland depressions start dry.")
    if model.source_width < 3 * model.actual_dx:
        raise ValueError("Resolve the source width with at least three cells; reduce dx or widen the source.")
    left, right = source_i, source_i
    while left > 0 and h0[left - 1] > model.dry_depth:
        left -= 1
    while right + 1 < len(x) and h0[right + 1] > model.dry_depth:
        right += 1
    eta = model.amplitude * wavelet_shape((x - model.source_x) / model.source_width, model.wavelet)
    # A surface source acts only in the source's initially connected water body.
    eta[:left], eta[right + 1:] = 0.0, 0.0
    if np.any((h0[left:right + 1] + eta[left:right + 1]) < 0):
        raise ValueError("The initial trough exceeds the local water depth. Reduce amplitude or move/widen the source.")
    h = h0 + eta
    sign = {DIRECTIONS[0]: 0, DIRECTIONS[1]: 1, DIRECTIONS[2]: -1}[model.direction]
    # This directional initialization is the small-amplitude relation q = +/-c eta.
    q = sign * np.sqrt(model.gravity * h0) * eta
    q[h <= model.dry_depth] = 0.0
    return h, q


def shoreline_to_right(nodes, source_x):
    """First negative-to-nonnegative bed crossing to the right of the source."""
    for (xa, za), (xb, zb) in zip(nodes[:-1], nodes[1:]):
        if xb > source_x and za < 0 <= zb:
            return float(xa - za * (xb - xa) / (zb - za))
    return None


def energy_components(h, q, bed, density, gravity, width, dx, dry_depth=1e-6,
                      reference_depth=None, linear=False):
    """Available energy relative to still water, integrated per horizontal cell.

    On initially wet bed: PE = rho*g*(h-h0)^2/2.
    On initially dry land: PE = rho*g*(h^2/2 + b*h), including inland b < 0.
    Supply the fixed reference_depth to distinguish dry lowland from ocean.
    Below sea level this potential-energy change can be negative as water falls.
    Linear CTCS uses the fixed reference depth in its kinetic energy.
    """
    h = np.asarray(h)
    q = np.asarray(q)
    h0 = np.maximum(-bed, 0.0) if reference_depth is None else np.asarray(reference_depth)
    kinetic_depth = h0 if linear else h
    u = np.divide(q, kinetic_depth, out=np.zeros_like(q), where=kinetic_depth > dry_depth)
    scale = density * width * dx
    kinetic = scale * 0.5 * kinetic_depth * u**2
    change = h - h0
    potential = scale * gravity * (0.5 * change**2 + (bed + h0) * change)
    return kinetic, potential


def _limited_slope(values):
    """Return monotonized-central cell increments without new extrema."""
    slope = np.zeros_like(values)
    backward = values[1:-1] - values[:-2]
    forward = values[2:] - values[1:-1]
    centered = 0.5 * (backward + forward)
    magnitude = np.minimum(abs(centered), 2 * np.minimum(abs(backward), abs(forward)))
    slope[1:-1] = np.where(backward * forward > 0, np.sign(centered) * magnitude, 0.0)
    return slope


def _interfaces(h, q, bed, model):
    """Limited MUSCL states, Rusanov flux, and hydrostatic bed correction.

    Everything here is an explicit array operation. This is the small extension
    beyond the class CTCS wave equation needed for a moving wet/dry shoreline.
    """
    hg, qg, bg = (np.pad(a, 1, mode="edge") for a in (h, q, bed))
    if model.left_boundary == "Reflecting":
        qg[0] *= -1
    if model.right_boundary == "Reflecting":
        qg[-1] *= -1
    u = np.divide(qg, hg, out=np.zeros_like(qg), where=hg > model.dry_depth)
    dh = _limited_slope(hg)
    deta = _limited_slope(hg + bg)
    du = _limited_slope(u)
    reconstruct = np.zeros_like(hg, dtype=bool)
    reconstruct[1:-1] = ((hg[:-2] > model.dry_depth)
                          & (hg[1:-1] > model.dry_depth)
                          & (hg[2:] > model.dry_depth))
    # Constant states beside dry cells and boundaries retain the robust update.
    reconstruct[[1, -2]] = False
    for slope in (dh, deta, du):
        slope[~reconstruct] = 0.0
    h_minus, h_plus = hg - 0.5 * dh, hg + 0.5 * dh
    db = deta - dh
    b_minus, b_plus = bg - 0.5 * db, bg + 0.5 * db
    inverse_h = np.divide(1.0, hg, out=np.zeros_like(hg), where=hg > model.dry_depth)
    # Depth-weighted velocities preserve the cell's mean discharge.
    u_minus = u - 0.5 * h_plus * inverse_h * du
    u_plus = u + 0.5 * h_minus * inverse_h * du
    high_bed = np.maximum(b_plus[:-1], b_minus[1:])
    hl = np.maximum(0.0, h_plus[:-1] + b_plus[:-1] - high_bed)
    hr = np.maximum(0.0, h_minus[1:] + b_minus[1:] - high_bed)
    ul, ur = u_plus[:-1], u_minus[1:]
    ql, qr = hl * ul, hr * ur
    g = model.gravity
    speed = np.maximum(abs(ul) + np.sqrt(g * hl), abs(ur) + np.sqrt(g * hr))
    mass_flux = 0.5 * (ql + qr) - 0.5 * speed * (hr - hl)
    momentum_flux = (0.5 * (ql * ul + 0.5 * g * hl**2 + qr * ur + 0.5 * g * hr**2)
                     - 0.5 * speed * (qr - ql))
    # The bed-source correction balances pressure exactly for still water.
    flux_for_left = momentum_flux + 0.5 * g * (h_plus[:-1]**2 - hl**2)
    flux_for_right = momentum_flux + 0.5 * g * (h_minus[1:]**2 - hr**2)
    bed_source = g * hg[1:-1] * db[1:-1]
    # Consistent numerical mechanical-energy flux for the boundary budget.
    el = 0.5 * hl * ul**2 + 0.5 * g * hl**2 + g * high_bed * hl
    er = 0.5 * hr * ur**2 + 0.5 * g * hr**2 + g * high_bed * hr
    psi_l = ql * (0.5 * ul**2 + g * (hl + high_bed))
    psi_r = qr * (0.5 * ur**2 + g * (hr + high_bed))
    energy_flux = 0.5 * (psi_l + psi_r) - 0.5 * speed * (er - el)
    return mass_flux, flux_for_left, flux_for_right, energy_flux, bed_source, float(np.max(speed))


def _nonlinear_rhs(h, q, bed, model):
    """Return depth/flow rates, net outward fluxes, and the reconstructed CFL limit."""
    fm, fq_left, fq_right, fe, bed_source, speed = _interfaces(h, q, bed, model)
    dx = model.actual_dx
    dh = -(fm[1:] - fm[:-1]) / dx
    dq = -(fq_left[1:] - fq_right[:-1] + bed_source) / dx
    stable_dt = model.cfl * dx / max(speed, 1e-12)
    return dh, dq, float(fm[-1] - fm[0]), float(fe[-1] - fe[0]), stable_dt


def _nonlinear_euler(h, q, dh, dq, dt, dry_depth):
    """Form one Euler stage and reject invalid states before dry-cell handling."""
    next_h, next_q = h + dt * dh, q + dt * dq
    if not np.all(np.isfinite(next_h)) or not np.all(np.isfinite(next_q)):
        raise ValueError("A nonlinear stage became nonfinite. Use a less extreme configuration.")
    if np.min(next_h) < -1e-8:
        raise ValueError("A negative water depth occurred. Refine the bed/grid or use a smaller time step.")
    next_h = np.maximum(next_h, 0.0)
    next_q[next_h <= dry_depth] = 0.0
    return next_h, next_q


def _nonlinear_step(h, q, bed, model, remaining_time):
    """Advance SSP-RK2 with stage CFL checks and matching boundary quadrature."""
    dh0, dq0, mass0, energy0, stable_dt = _nonlinear_rhs(h, q, bed, model)
    if not model.adaptive and model.dt > stable_dt * (1 + 1e-10):
        raise ValueError(f"Fixed dt exceeds the current CFL limit ({stable_dt:.6g} s). Reduce dt or enable CFL-limited stepping.")
    dt = min(model.dt, stable_dt, remaining_time)
    while True:
        if dt < 1e-10 or not np.isfinite(dt):
            raise ValueError("The time step became too small. Reduce amplitude or smooth extreme bed changes.")
        h1, q1 = _nonlinear_euler(h, q, dh0, dq0, dt, model.dry_depth)
        dh1, dq1, mass1, energy1, stage_limit = _nonlinear_rhs(h1, q1, bed, model)
        if dt > stage_limit * (1 + 1e-10):
            if not model.adaptive:
                raise ValueError(f"Fixed dt exceeds the second-stage CFL limit ({stage_limit:.6g} s). Reduce dt or enable CFL-limited stepping.")
            # Retry from the accepted state without advancing time or budgets.
            dt = min(0.9 * dt, 0.95 * stage_limit)
            continue
        h2, q2 = _nonlinear_euler(h1, q1, dh1, dq1, dt, model.dry_depth)
        next_h, next_q = 0.5 * (h + h2), 0.5 * (q + q2)
        next_q[next_h <= model.dry_depth] = 0.0
        volume_out = 0.5 * dt * model.width * (mass0 + mass1)
        energy_out = 0.5 * dt * model.density * model.width * (energy0 + energy1)
        return next_h, next_q, dt, volume_out, energy_out


def _front(h, bed, x, coast, front_depth, dx):
    if coast is None:
        return np.nan, np.nan, np.nan
    land = np.flatnonzero(x >= coast)
    if not len(land):
        return 0.0, 0.0, coast
    start = int(land[0])
    end = start
    # Flooded lowland remains part of this coast even where its bed is below zero.
    while end < len(x) and h[end] >= front_depth:
        end += 1
    if end == start:
        return 0.0, 0.0, coast
    last = end - 1
    runup = max(0.0, float(np.max(bed[start:end])))
    front_x = min(float(x[-1] + dx / 2), float(x[last] + dx / 2))
    return runup, max(0.0, front_x - coast), front_x


def ctcs_time_step(model, reference_depth):
    """One constant CTCS step, shortened to fit the stage's time limit exactly."""
    maximum_depth = float(np.max(reference_depth))
    if maximum_depth <= model.dry_depth:
        raise ValueError("CTCS needs an initially wet ocean.")
    limit = model.cfl * model.actual_dx / np.sqrt(model.gravity * maximum_depth)
    if not model.adaptive and model.dt > limit * (1 + 1e-10):
        raise ValueError(f"Fixed CTCS dt exceeds the CFL limit ({limit:.6g} s).")
    target = min(model.dt, limit) if model.adaptive else model.dt
    stage_end = model.duration if model.solver == "ctcs" else min(model.ctcs_duration, model.duration)
    steps = int(np.ceil(stage_end / target))
    dt = stage_end / steps
    if dt < 1e-10 or not np.isfinite(dt):
        raise ValueError("The CTCS time step is too small. Increase dt or the stage duration.")
    return dt, steps, float(limit)


def observation_index(model, x, reference_depth, coast):
    """Choose a connected wet gauge offshore of the coast or the domain end."""
    if coast is None and model.solver != "ctcs":
        return None
    wet = np.flatnonzero(reference_depth > model.dry_depth)
    if not len(wet):
        return None
    offset = 1500.0 if model.solver == "ctcs" else model.gauge_offset
    target = (model.length if coast is None else coast) - offset
    return int(wet[np.argmin(abs(x[wet] - target))])


def ctcs_only_setup_reason(model, h, q, reference_depth):
    """Reject states that a fixed-ocean, frictionless linear update cannot use."""
    if model.manning > 0:
        return "CTCS propagation only requires Manning n = 0. Choose another method to include friction."
    wet = reference_depth > model.dry_depth
    count = int(np.count_nonzero(wet))
    if count < 2 or not np.all(wet[:count]) or np.any(wet[count:]):
        return "CTCS needs a continuous initially wet ocean connected to the left boundary."
    if np.any(h[~wet] > model.dry_depth) or np.any(q[~wet] != 0):
        return "CTCS propagation only cannot evolve water on initially dry land."
    if np.any(h[wet] <= model.dry_depth):
        return "CTCS propagation only needs positive water depth in every initially wet cell."
    return None


def ctcs_handover_reason(model, h, q, reference_depth, has_shore=False,
                         signal_threshold=None):
    """Return why linear evolution should end, or None while it is admissible.

    These conservative triggers are model-selection heuristics, not accuracy
    bounds. The wave should enter nonlinear evolution before reaching dry land.
    """
    if model.manning > 0:
        return "Manning friction requires nonlinear evolution from the start."
    wet = reference_depth > model.dry_depth
    count = int(np.count_nonzero(wet))
    if count < 2 or not np.all(wet[:count]) or np.any(wet[count:]):
        return "The initial state has no continuous offshore region for CTCS."
    if np.any(h[~wet] > model.dry_depth) or np.any(q[~wet] != 0):
        return "Water or flow on initially dry ground requires nonlinear evolution."
    depth = reference_depth[wet]
    eta = h[wet] - depth
    speed = np.sqrt(model.gravity * depth)
    ratio = max(float(np.max(abs(eta) / depth)),
                float(np.max(abs(q[wet]) / (depth * speed))))
    if np.any(h[wet] <= model.dry_depth) or ratio >= model.linear_tolerance:
        return (f"Local displacement/depth or linear flow ratio reached the "
                f"{100 * model.linear_tolerance:g}% handover threshold.")
    if has_shore:
        # Guard several wet cells before the fixed linear coastline can reflect
        # an appreciable wave. The threshold is frozen from the initial signal.
        signal = np.maximum(abs(eta), abs(q[wet]) / speed)
        if signal_threshold is None:
            signal_threshold = max(1e-9, 1e-4 * float(np.max(signal)))
        if np.any(signal[-3:] >= signal_threshold):
            return "The wave signal reached the coastal guard cells."
    return None


class _CTCSStage:
    """Module 06 three-level wave stencil with variable-depth face coefficients.

    eta_tt = g*d/dx(H*eta_x). Face discharge is staggered by half a time step;
    the first step is a second-order Taylor start. Only the connected ocean is
    advanced. Land stays dry in CTCS-only mode; hybrid mode can hand the state
    to the nonlinear update. A proposed step may be discarded without altering
    the accepted state.
    """

    def __init__(self, model, reference_depth, h, q):
        self.model = model
        self.reference = reference_depth
        self.count = int(np.count_nonzero(reference_depth > model.dry_depth))
        depth = reference_depth[:self.count]
        self.eta = h[:self.count] - depth
        self.previous = self.eta.copy()
        self.dt, self.steps, _ = ctcs_time_step(model, reference_depth)
        self.index = 0
        self.face_depth = np.r_[depth[0], .5 * (depth[:-1] + depth[1:]), depth[-1]]
        self.q_half = np.zeros(self.count + 1)
        self.q_half[1:-1] = .5 * (q[:self.count - 1] + q[1:self.count])
        self.speeds = np.sqrt(model.gravity * depth[[0, -1]])
        self.left_open = model.left_boundary == "Open"
        self.right_open = self.count == len(h) and model.right_boundary == "Open"
        self.damping = np.zeros(self.count)
        if self.left_open:
            self.damping[0] = self.speeds[0] * self.dt / (2 * model.actual_dx)
        if self.right_open:
            self.damping[-1] = self.speeds[1] * self.dt / (2 * model.actual_dx)
        signal = np.maximum(abs(self.eta), abs(q[:self.count]) / np.sqrt(model.gravity * depth))
        self.signal_threshold = max(1e-9, 1e-4 * float(np.max(signal)))

    def advance(self):
        m, dt, dx = self.model, self.dt, self.model.actual_dx
        gradient = m.gravity * self.face_depth[1:-1] * np.diff(self.eta) / dx
        if self.index == 0:
            self.q_half[1:-1] -= .5 * dt * gradient
            eta_next = (self.eta - dt * np.diff(self.q_half) / dx
                        - self.damping * self.eta) / (1 + self.damping)
        else:
            flux_gradient = np.zeros(self.count + 1)
            flux_gradient[1:-1] = gradient
            spatial_operator = np.diff(flux_gradient) / dx
            # Literal centered-in-time, centered-in-space surface update.
            eta_next = (2 * self.eta - (1 - self.damping) * self.previous
                        + dt**2 * spatial_operator) / (1 + self.damping)
            self.q_half[1:-1] -= dt * gradient
        midpoint = .5 * (self.eta + eta_next)
        self.q_half[0] = -self.speeds[0] * midpoint[0] if self.left_open else 0.
        self.q_half[-1] = self.speeds[1] * midpoint[-1] if self.right_open else 0.
        q_full = self.q_half.copy()
        q_full[1:-1] -= .5 * dt * m.gravity * self.face_depth[1:-1] * np.diff(eta_next) / dx
        q_full[0] = -self.speeds[0] * eta_next[0] if self.left_open else 0.
        q_full[-1] = self.speeds[1] * eta_next[-1] if self.right_open else 0.
        h = self.reference.copy()
        h[:self.count] += eta_next
        q = np.zeros_like(h)
        q[:self.count] = .5 * (q_full[:-1] + q_full[1:])
        volume_out = dt * m.width * (self.q_half[-1] - self.q_half[0])
        energy_out = dt * m.density * m.width * m.gravity * (
            midpoint[-1] * self.q_half[-1] - midpoint[0] * self.q_half[0])
        self.previous, self.eta = self.eta, eta_next
        self.index += 1
        return h, q, float(volume_out), float(energy_out)


def simulate(
    model: Model,
    nodes,
    progress: Optional[Callable[[int, str], None]] = None,
    cancelled: Optional[Callable[[], bool]] = None,
    initial: Optional[Callable] = None,
):
    """Run the same solver used by the app and verification notebook.

    `initial(x, bed, model) -> (h, q)` permits analytical benchmark initial
    conditions without substituting a different solver. UI state never enters
    this module. `dt` is the requested maximum in adaptive mode. Hybrid mode
    evolves CTCS first, then passes h and q unchanged to the nonlinear update.
    CTCS-only mode keeps a fixed coastline, flags linearity limits, and returns
    a partial result before a trial would remove water from a wet cell.
    """
    nodes = normalize_nodes(nodes, model.length)
    x, bed = grid(model, nodes)
    dx, g = model.actual_dx, model.gravity
    reference_depth = still_water_depth(nodes, x, bed, model.dry_depth)
    if initial is None:
        h, q = initial_state(model, nodes, x, bed)
    else:
        h, q = (np.asarray(a, dtype=float).copy() for a in initial(x.copy(), bed.copy(), model))
        if h.shape != x.shape or q.shape != x.shape or not np.all(np.isfinite(h)) or not np.all(np.isfinite(q)) or np.any(h < 0):
            raise ValueError("The initial condition must supply finite h >= 0 and q on the model grid.")
        q[h <= model.dry_depth] = 0.0
    coast = shoreline_to_right(nodes, model.source_x)
    ctcs_only = model.solver == "ctcs"
    gauge_i = observation_index(model, x, reference_depth, coast)
    times, depths, discharges = [], [], []
    history = {name: [] for name in (
        "time_s", "coastal_eta_m", "runup_m", "inundation_m", "front_x_m",
        "kinetic_j", "potential_j", "remaining_j", "boundary_out_j",
        "friction_loss_j", "residual_j", "volume_m3", "mass_balance_m3", "solver_phase",
        "coastal_velocity_m_s", "coastal_discharge_m3_s", "shoreward_volume_m3",
    )}
    maximum_depth = h.copy()
    initial_k, initial_p = energy_components(h, q, bed, model.density, g, model.width, dx,
        model.dry_depth, reference_depth=reference_depth, linear=ctcs_only)
    initial_energy = float(np.sum(initial_k + initial_p))
    initial_volume = float(model.width * dx * np.sum(h))
    boundary_energy = friction_loss = boundary_volume = 0.0
    peak_runup = peak_inundation = 0.0
    crest, trough = -np.inf, np.inf
    arrival = None
    peak_runup_time = 0.0
    peak_coast_time = None
    dt_min, dt_max = np.inf, 0.0
    t, step, last_percent = 0.0, 0, -1
    frame_interval = model.duration / (model.max_frames - 1)
    next_frame = 0.0
    ctcs = None
    phase = 1  # CSV/history convention: 0 = CTCS, 1 = nonlinear.
    ctcs_steps = nonlinear_steps = 0
    ctcs_dt = None
    handover_time = handover_reason = None
    handover_h = handover_q = None
    linearity_warning = linearity_warning_time = stop_reason = None
    shoreward_volume = 0.0
    arrival_threshold = max(1e-9 if ctcs_only else 0.01, abs(model.amplitude) * 0.01)
    ocean_shore = shoreline_to_right(nodes, float(nodes[0, 0])) is not None

    def handover(reason):
        nonlocal ctcs, phase, handover_time, handover_reason, handover_h, handover_q
        # No restart, resampling, surface-only initialization, or budget reset.
        handover_time, handover_reason = t, reason
        handover_h, handover_q = h.copy(), q.copy()
        ctcs, phase = None, 1
        if history["solver_phase"]:
            history["solver_phase"][-1] = 1

    if ctcs_only:
        reason = ctcs_only_setup_reason(model, h, q, reference_depth)
        if reason is not None:
            raise ValueError(reason)
        linearity_warning = ctcs_handover_reason(model, h, q, reference_depth)
        if linearity_warning is not None:
            linearity_warning_time = 0.0
        ctcs = _CTCSStage(model, reference_depth, h, q)
        ctcs_dt, phase = ctcs.dt, 0
    elif model.solver == "hybrid":
        reason = ctcs_handover_reason(model, h, q, reference_depth, ocean_shore)
        if reason is not None:
            handover(reason)
        else:
            ctcs = _CTCSStage(model, reference_depth, h, q)
            ctcs_dt, phase = ctcs.dt, 0

    def save_diagnostics():
        nonlocal peak_runup, peak_inundation, crest, trough, arrival, peak_runup_time, peak_coast_time
        nonlocal shoreward_volume
        k, p = energy_components(h, q, bed, model.density, g, model.width, dx,
            model.dry_depth, reference_depth=reference_depth, linear=ctcs_only)
        kj, pj = float(k.sum()), float(p.sum())
        runup, inundation, front_x = ((np.nan, np.nan, np.nan) if ctcs_only else
            _front(h, bed, x, coast, model.front_depth, dx))
        if coast is not None and not ctcs_only:
            if runup > peak_runup:
                peak_runup, peak_runup_time = runup, t
            peak_inundation = max(peak_inundation, inundation)
        eta = velocity = discharge = np.nan
        gauge_depth_limit = model.dry_depth if ctcs_only else model.front_depth
        if gauge_i is not None and h[gauge_i] > gauge_depth_limit:
            eta = float(h[gauge_i] + bed[gauge_i])
            velocity = float(q[gauge_i] / (reference_depth[gauge_i] if ctcs_only else h[gauge_i]))
            discharge = float(model.width * q[gauge_i])
            if eta > crest:
                crest, peak_coast_time = eta, t
            trough = min(trough, eta)
            if arrival is None and abs(eta) >= arrival_threshold:
                arrival = t
        if history["time_s"] and np.isfinite(discharge):
            previous = history["coastal_discharge_m3_s"][-1]
            if np.isfinite(previous):
                # Module 08 trapezoidal rule for positive flow through the gauge.
                shoreward_volume += 0.5 * (t - history["time_s"][-1]) * (max(previous, 0.0) + max(discharge, 0.0))
        volume = float(model.width * dx * h.sum())
        values = (
            t, eta, runup, inundation, front_x, kj, pj, kj + pj,
            boundary_energy, friction_loss, initial_energy - kj - pj - boundary_energy - friction_loss,
            volume, volume - initial_volume + boundary_volume, phase,
            velocity, discharge, shoreward_volume if gauge_i is not None else np.nan,
        )
        for name, value in zip(history, values):
            history[name].append(value)

    save_diagnostics()
    while True:
        if t + 1e-9 >= next_frame or t >= model.duration:
            times.append(t)
            depths.append(h.copy())
            discharges.append(q.copy())
            while next_frame <= t + 1e-9:
                next_frame += frame_interval
        if t >= model.duration:
            break
        if cancelled is not None and cancelled():
            raise SimulationCancelled("Calculation cancelled.")
        if step >= MAX_STEPS or step * model.cells >= MAX_CELL_UPDATES:
            raise ValueError(
                f"Calculation limit reached ({step:,} steps; "
                f"{step * model.cells:,} cell updates). Limits are "
                f"{MAX_STEPS:,} steps or {MAX_CELL_UPDATES:,} cell updates. "
                "Increase dx or shorten the duration."
            )
        if not ctcs_only and ctcs is not None and ctcs_steps >= ctcs.steps:
            handover("The requested CTCS stage time limit was reached.")
        if ctcs is not None:
            dt = ctcs.dt
            new_h, new_q, volume_out, energy_out = ctcs.advance()
            if not np.all(np.isfinite(new_h)) or not np.all(np.isfinite(new_q)):
                if ctcs_only:
                    stop_reason = "The next CTCS state was nonfinite; only earlier accepted steps are reported."
                    break
                raise ValueError("CTCS produced a nonfinite trial state. Check the grid and time step.")
            if ctcs_only and np.any(new_h[reference_depth > model.dry_depth] <= model.dry_depth):
                stop_reason = "The next CTCS step would empty an initially wet cell. A fixed-ocean linear model cannot continue through drying."
                break
            reason = ctcs_handover_reason(model, new_h, new_q, reference_depth,
                ocean_shore and not ctcs_only, ctcs.signal_threshold)
            if ctcs_only:
                if reason is not None and linearity_warning is None:
                    linearity_warning, linearity_warning_time = reason, (ctcs_steps + 1) * dt
                boundary_volume += volume_out
                boundary_energy += energy_out
                ctcs_steps += 1
            elif reason is not None:
                # Discard this trial; the nonlinear step starts at the last
                # accepted time, from the unmodified h and q below.
                handover(reason)
            else:
                boundary_volume += volume_out
                boundary_energy += energy_out
                ctcs_steps += 1
        if ctcs is None:
            new_h, new_q, dt, volume_out, energy_out = _nonlinear_step(
                h, q, bed, model, model.duration - t)
            boundary_energy += energy_out
            boundary_volume += volume_out
            if model.manning > 0:
                wet = new_h > model.dry_depth
                old_q = new_q.copy()
                coefficient = np.zeros_like(new_h)
                coefficient[wet] = g * model.manning**2 * abs(new_q[wet]) / new_h[wet]**(7 / 3)
                new_q /= 1 + dt * coefficient
                # Actual discrete kinetic-energy reduction from the friction update.
                friction_loss += float(np.sum(np.divide(
                    old_q**2 - new_q**2, 2 * new_h,
                    out=np.zeros_like(new_h), where=wet,
                ))) * model.density * model.width * dx
            nonlinear_steps += 1
        if not np.all(np.isfinite(new_h)) or not np.all(np.isfinite(new_q)):
            raise ValueError("The solution became nonfinite. Use a less extreme configuration.")
        h, q = new_h, new_q
        maximum_depth = np.maximum(maximum_depth, h)
        if ctcs is not None:
            stage_end = model.duration if ctcs_only else min(model.ctcs_duration, model.duration)
            t = stage_end if ctcs_steps == ctcs.steps else ctcs_steps * dt
        else:
            t = min(model.duration, t + dt)
        dt_min, dt_max = min(dt_min, dt), max(dt_max, dt)
        step += 1
        save_diagnostics()
        percent = min(100, int(100 * t / model.duration))
        if progress is not None and percent != last_percent:
            progress(percent, "CTCS offshore propagation" if phase == 0 else "Nonlinear propagation and run-up")
            last_percent = percent

    if not times or times[-1] != t:
        times.append(t)
        depths.append(h.copy())
        discharges.append(q.copy())
    history = {name: np.asarray(values) for name, values in history.items()}
    gauge_speed = float(np.sqrt(g * reference_depth[gauge_i])) if gauge_i is not None else None
    currents = history["coastal_velocity_m_s"]
    finite_currents = currents[np.isfinite(currents)]
    summary = dict(
        initial_energy_j=initial_energy, final_energy_j=float(history["remaining_j"][-1]),
        boundary_out_j=boundary_energy, friction_loss_j=friction_loss,
        residual_j=float(history["residual_j"][-1]), steps=step,
        dt_min_s=dt_min if step else 0.0, dt_max_s=dt_max, actual_dx_m=dx,
        max_runup_m=peak_runup if coast is not None and not ctcs_only else None,
        max_inundation_m=peak_inundation if coast is not None and not ctcs_only else None,
        max_coastal_crest_m=float(crest) if np.isfinite(crest) else None,
        coastal_trough_m=float(trough) if np.isfinite(trough) else None,
        coastal_crest_time_s=peak_coast_time, arrival_time_s=arrival,
        peak_runup_time_s=peak_runup_time if coast is not None and not ctcs_only else None,
        initial_volume_m3=initial_volume,
        mass_balance_m3=float(history["mass_balance_m3"][-1]),
        final_maximum_speed_m_s=float(np.max(np.divide(abs(q), reference_depth if ctcs_only else h,
            out=np.zeros_like(q), where=(reference_depth if ctcs_only else h) > model.dry_depth))),
        ctcs_steps=ctcs_steps, nonlinear_steps=nonlinear_steps, ctcs_dt_s=ctcs_dt,
        handover_time_s=handover_time, handover_reason=handover_reason,
        coastal_wave_height_m=float(crest - trough) if np.isfinite(crest) and np.isfinite(trough) else None,
        coastal_wave_speed_m_s=gauge_speed,
        max_coastal_current_m_s=float(np.max(abs(finite_currents))) if finite_currents.size else None,
        shoreward_volume_m3=shoreward_volume if gauge_i is not None else None,
        arrival_threshold_m=arrival_threshold, completed_duration_s=t,
        stopped_early=stop_reason is not None, stop_reason=stop_reason,
        linearity_warning=linearity_warning, linearity_warning_time_s=linearity_warning_time,
    )
    return Result(model, nodes, x, bed, np.asarray(times), np.asarray(depths),
                  np.asarray(discharges), history, summary, coast, gauge_i, maximum_depth,
                  reference_depth, handover_h, handover_q)

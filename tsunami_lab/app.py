"""Launch from this directory: python -m panel serve app.py --show"""

import csv
import io
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from queue import Empty, SimpleQueue
from threading import Event
from time import perf_counter

import numpy as np
import panel as pn
from bokeh.events import Tap
from bokeh.models import (
    BoxAnnotation, ColorBar, ColumnDataSource, HoverTool,
    LinearColorMapper, NumeralTickFormatter, PointDrawTool, Range1d, Span, Tooltip,
)
from bokeh.models.dom import HTML as BokehHTML
from bokeh.palettes import Viridis256
from bokeh.plotting import figure
from bokeh.transform import transform

from simulation import (
    BOUNDARIES, DIRECTIONS, PRESETS, SOLVERS, WAVELETS, Model, SimulationCancelled,
    ctcs_handover_reason, ctcs_only_setup_reason, ctcs_time_step, energy_components,
    grid, initial_state, normalize_nodes, observation_index, preset_nodes,
    shoreline_to_right, simulate, still_water_depth, wavelet_shape,
)


LAB_CSS = """
:host { font-family: Inter, 'Segoe UI', sans-serif; font-size: 16px; }
body { font-family: Inter, 'Segoe UI', sans-serif; font-size: 16px; }
.bk-root { font-family: Inter, 'Segoe UI', sans-serif; }
.lab-intro { color: #1c3549; padding: 4px 2px 12px; }
.lab-intro h1 { margin: 0 0 7px; font-size: 30px; letter-spacing: -.6px; }
.lab-intro p { margin: 0; color: #4d6475; font-size: 16px; line-height: 1.6; }
.lab-kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.lab-kpi { background: #f1f7fa; border: 1px solid #d5e3eb; border-radius: 10px; padding: 15px 16px; }
.lab-kpi span { display: block; color: #496477; font-size: 14px; }
.lab-kpi strong { display: block; color: #103c53; font-size: 25px; margin-top: 5px; }
.lab-kpi small { display: block; font-size: 13px; color: #5d7483; margin-top: 5px; }
.lab-caption { color: #4c6475; font-size: 14px; line-height: 1.6; }
@media (max-width: 800px) { .lab-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
"""

# Embed the installed Panel assets instead of requiring a CDN at page load.
pn.extension(inline=True, raw_css=[LAB_CSS])
# Commit slider changes on release instead of rebuilding previews during a drag.
pn.config.throttled = True


TEAL, NAVY, GOLD, BED = "#147d92", "#123e52", "#dc9b27", "#aa8970"
GROUND = "#dfd5ca"
MODES = ["Add nodes", "Move nodes", "Delete nodes", "Place source", "Pan / inspect"]


AMPLITUDE_HELP = """
<section aria-label="Amplitude scale references" style="
    width: min(360px, calc(100vw - 64px)); max-height: 65vh; overflow-y: auto;
    box-sizing: border-box; padding: 8px 12px; background: #ffffff; color: #1c3549;
    font: 14px/1.45 'Segoe UI', sans-serif; white-space: normal; overflow-wrap: anywhere;">
  <h3 style="margin: 0 0 8px; font-size: 16px;">Amplitude scale references</h3>
  <p style="margin: 0 0 8px;">Amplitude sets the initial surface displacement
    relative to still water. Coastal wave height and run-up are calculated separately.</p>
  <p style="margin: 0 0 10px; font-size: 12px;">Click the info icon to keep this
    card open while reading or following a reference.</p>
  <dl style="margin: 0;">
    <dt><strong>0.1 m &middot; Small synthetic disturbance</strong></dt>
    <dd style="margin: 2px 0 10px;">Useful for linear-wave comparisons when the
      amplitude is small relative to water depth.</dd>
    <dt><strong>&asymp;1 m &middot; Earthquake-driven displacement</strong></dt>
    <dd style="margin: 2px 0 10px;">A general metre-scale vertical-displacement
      illustration, without assigning an earthquake magnitude.
      <a href="https://tsunami.noaa.gov/tsunami-story/" target="_blank"
         rel="noopener noreferrer">NOAA</a></dd>
    <dt><strong>&asymp;5 m &middot; 2004 Sumatra earthquake</strong></dt>
    <dd style="margin: 2px 0 10px;">One published source-deformation model estimated
      peak seafloor uplift of 5.07 m; an approximate water-displacement comparison.
      <a href="https://research.cfos.uaf.edu/tsunami/global/index.html" target="_blank"
         rel="noopener noreferrer">Kowalik et al., 2005</a></dd>
    <dt><strong>&asymp;8 m &middot; 2011 Tohoku earthquake</strong></dt>
    <dd style="margin: 2px 0 10px;">A reconstruction estimated initial water-surface
      elevation of 8 m near the trench.
      <a href="https://doi.org/10.1029/2011GL049089" target="_blank"
         rel="noopener noreferrer">Saito et al., 2011</a></dd>
    <dt><strong>&asymp;15 m &middot; 1998 Papua New Guinea landslide tsunami</strong></dt>
    <dd style="margin: 2px 0 10px;">Published reconstructions estimated maximum
      initial wave amplitudes of 11&ndash;16 m for this submarine landslide event.
      <a href="https://doi.org/10.1007/s11069-020-04050-4" target="_blank"
         rel="noopener noreferrer">Sabeti &amp; Heidarzadeh, 2020</a></dd>
    <dt><strong>&asymp;50 m &middot; 2018 Anak Krakatau flank collapse</strong></dt>
    <dd style="margin: 2px 0 10px;">A numerical reconstruction generated a leading
      elevation wave nearly 50 m high near the volcano.
      <a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC6697749/" target="_blank"
         rel="noopener noreferrer">Grilli et al., 2019</a></dd>
    <dt><strong>&asymp;100 m &middot; 2015 Taan Fiord rockslide tsunami</strong></dt>
    <dd style="margin: 2px 0 10px;">Researchers estimated a near-source crest
      elevation of 100 m.
      <a href="https://repository.library.noaa.gov/view/noaa/26556/noaa_26556_DS1.pdf"
         target="_blank" rel="noopener noreferrer">Higman et al., 2018</a></dd>
  </dl>
  <p style="margin: 0;">These compare displacement scales. Reproducing an event
    also requires its source width, shape, flow, and geography. The app prescribes
    an initial wave; landslide impact, volcanic collapse, and wave breaking are
    outside its physics. Negative amplitude reverses the disturbance.</p>
</section>
"""

SOURCE_WIDTH_HELP = """
<section aria-label="Source width scale explained" style="
    width: min(360px, calc(100vw - 64px)); max-height: 65vh; overflow-y: auto;
    box-sizing: border-box; padding: 8px 12px; background: #ffffff; color: #1c3549;
    font: 14px/1.45 'Segoe UI', sans-serif; white-space: normal; overflow-wrap: anywhere;">
  <h3 style="margin: 0 0 8px; font-size: 16px;">Source width scale</h3>
  <p style="margin: 0 0 10px;">Sets the horizontal breadth of the initial
    disturbance along x. Amplitude controls its height. Width is a shape scale;
    its relationship to the full footprint depends on the selected wavelet.</p>
  <dl style="margin: 0;">
    <dt><strong>Gaussian example</strong></dt>
    <dd style="margin: 2px 0 10px;">For Gaussian uplift, this is the standard
      deviation. A 4 km setting gives about 9.4 km between the two points at
      half the peak height.</dd>
    <dt><strong>Energy and duration</strong></dt>
    <dd style="margin: 2px 0 10px;">For a small-amplitude source contained offshore,
      with the same shape, propagation direction, and cross-section width,
      initial energy is approximately proportional to amplitude squared times
      source width. Doubling width approximately doubles energy. A broader pulse
      lasts longer as it passes a point; run-up also depends on the bathymetry.</dd>
    <dt><strong>Historical comparisons</strong></dt>
    <dd style="margin: 2px 0 10px;">Matching an event's amplitude alone does not
      match its size. A 2011 Tohoku reconstruction combined an 8 m peak with a
      region above 2 m about 100 km wide. That region width is a different
      measure from this Gaussian width scale.
      <a href="https://doi.org/10.1029/2011GL049089" target="_blank"
         rel="noopener noreferrer">Saito et al., 2011</a></dd>
    <dt><strong>Cross-section width is separate</strong></dt>
    <dd style="margin: 2px 0 10px;">Cross-section width (m) represents the slice
      perpendicular to the screen. It scales reported joules and water volume;
      wave heights and run-up stay the same in this 1D model.</dd>
  </dl>
  <p style="margin: 0; font-size: 12px;">Click the info icon to keep this card
    open for reading or following the reference.</p>
</section>
"""

# Keep Panel's hover/click behavior, with a circled i in place of its help glyph.
INFO_ICON_CSS = """
.bk-description { margin: 0; padding: 0; }
.bk-description > .bk-icon {
  background: none !important; mask: none !important; -webkit-mask: none !important;
  width: 18px; height: 18px; box-sizing: border-box; border: 1.5px solid #147d92;
  border-radius: 50%; color: #147d92; cursor: pointer; opacity: 1;
  display: inline-flex; align-items: center; justify-content: center;
}
.bk-description > .bk-icon::before {
  content: "i"; background: none; mask: none; -webkit-mask: none;
  font: bold 14px/1 Georgia, serif;
}
.bk-description > .bk-icon::after { display: none; }
"""


def info_icon(name, content):
    """Use the same responsive, pinnable help card for source controls."""
    return pn.widgets.TooltipIcon(
        name=name,
        value=Tooltip(content=BokehHTML(content), position="right",
            attachment="horizontal", interactive=True),
        width=22, height=22, align="start", margin=(10, 4, 0, 0),
        stylesheets=[INFO_ICON_CSS],
    )


def number_slider(name, value, start, end, step, **kwargs):
    """Offer dragging and exact entry within the same parameter bounds."""
    return pn.widgets.EditableFloatSlider(name=name, value=value, start=start, end=end,
        fixed_start=start, fixed_end=end, step=step, format="0.[0000]", bar_color=TEAL, **kwargs)


def styled_plot(title, height, **kwargs):
    p = figure(title=title, height=height, sizing_mode="stretch_width",
               tools="pan,wheel_zoom,box_zoom,reset,save", toolbar_location="above", **kwargs)
    p.background_fill_color = "#fbfdfe"
    p.border_fill_color = "#ffffff"
    p.outline_line_color = "#d9e3ea"
    p.grid.grid_line_color = "#e5edf2"
    p.grid.grid_line_alpha = 0.8
    p.title.text_color = NAVY
    p.title.text_font_size = "16px"
    p.axis.axis_label_text_font_size = "14px"
    p.axis.major_label_text_font_size = "14px"
    p.axis.axis_label_text_font_style = "normal"
    p.axis.axis_line_color = "#9aafbd"
    return p


def format_value(value, unit="m"):
    if value is None or not np.isfinite(value):
        return "—"
    if 0 < abs(value) < 0.01:
        return f"{value:.3g} {unit}"
    return f"{value:.3g} J" if unit == "J" else f"{value:,.2f} {unit}"


def plot_pane(model):
    """Give responsive Bokeh plots a concrete height inside nested layouts."""
    height = model.height or 300
    return pn.pane.Bokeh(model, height=height, min_height=height,
                         min_width=200, sizing_mode="stretch_width")


def water_columns(x, bed, surface, length):
    """Draw each wet column independently so water fill cannot span dry land."""
    edges = np.empty(len(x) + 1)
    edges[0], edges[-1] = 0., length
    edges[1:-1] = (x[:-1] + x[1:]) / 2
    return dict(x=x / 1000, left=edges[:-1] / 1000, right=edges[1:] / 1000,
                bottom=bed, top=surface)


class TsunamiLab:
    def __init__(self):
        self.nodes = preset_nodes()
        self.result = None
        self.busy = self.syncing = False
        self.undo_stack = []
        self.future = self.executor = self.poller = None
        self.cancel_event = Event()
        self.updates = SimpleQueue()
        self._widgets()
        self.defaults = {key: widget.value for key, widget in self.w.items()}
        self.editor_defaults = {key: widget.value for key, widget in self.editor_limits.items()}
        self._plots()
        self._connect()
        self._set_nodes(self.nodes)
        self._refresh_setup(reset_view=True)
        pn.state.on_session_destroyed(lambda context: self._cleanup())

    def _widgets(self):
        stretch = dict(sizing_mode="stretch_width")
        self.w = {
            "solver": pn.widgets.Select(name="Computation method", options=SOLVERS, value="hybrid", **stretch),
            "ctcs_duration": number_slider(name="CTCS stage limit (min)", value=40., start=.01, end=60., step=.01, **stretch),
            "length": number_slider(name="Domain length (km)", value=60., start=1., end=1000., step=1., **stretch),
            "amplitude": number_slider(name="Source peak amplitude (m)", value=2., start=-100., end=100., step=.25, **stretch),
            "source_x": number_slider(name="Source position x (km)", value=16., start=0., end=60., step=.1, **stretch),
            "source_width": number_slider(name="Source width scale (km)", value=4., start=.01, end=20., step=.01, **stretch),
            "wavelet": pn.widgets.Select(name="Spatial wavelet shape", options=list(WAVELETS), value="Ricker wavelet", **stretch),
            "direction": pn.widgets.Select(name="Initial propagation", options=list(DIRECTIONS), value=DIRECTIONS[0], **stretch),
            "dx": number_slider(name="Requested Δx (m)", value=75., start=1., end=200., step=1., **stretch),
            "dt": number_slider(name="Maximum Δt (s)", value=.5, start=.0001, end=5., step=.0001, **stretch),
            "duration": number_slider(name="Simulation duration (min)", value=25., start=.1, end=60., step=.1, **stretch),
            "adaptive": pn.widgets.Select(name="Time stepping", options={"CFL-limited": True, "Fixed Δt (stop if unstable)": False}, value=True, **stretch),
            "width": number_slider(name="Cross-section width (m)", value=1000., start=1., end=1e6, step=1., **stretch),
            "density": pn.widgets.Select(name="Water density (kg/m³)", options={"Seawater · 1025": 1025., "Fresh water · 1000": 1000.}, value=1025., **stretch),
            "manning": number_slider(name="Manning n (s/m^(1/3))", value=0., start=0., end=.2, step=.005, **stretch),
            "left_boundary": pn.widgets.Select(name="Left / offshore boundary", options=list(BOUNDARIES), value="Open", **stretch),
            "right_boundary": pn.widgets.Select(name="Right / landward boundary", options=list(BOUNDARIES), value="Reflecting", **stretch),
            "gauge_offset": number_slider(name="Coastal gauge offshore distance (m)", value=300., start=1., end=10000., step=1., **stretch),
            "front_depth": number_slider(name="Reported wet-front depth (m)", value=.01, start=.0001, end=1., step=.0001, **stretch),
        }
        self.amplitude_info = info_icon("Amplitude scale references", AMPLITUDE_HELP)
        self.source_width_info = info_icon("Source width scale explained", SOURCE_WIDTH_HELP)
        self._set_source_position(self.w["source_x"].value)
        # These are view settings, separate from the solver's physical inputs.
        self.editor_limits = {
            "depth": number_slider(name="Maximum depth (m)", value=1600., start=1., end=10000., step=1., **stretch),
            "land": number_slider(name="Maximum land elevation (m)", value=250., start=1., end=8000., step=1., **stretch),
        }
        self.mode = pn.widgets.RadioBoxGroup(name="Editor action", options=MODES, value=MODES[0])
        self.preset = pn.widgets.Select(name="Bathymetry preset", options=list(PRESETS), value="Continental shelf", **stretch)
        self.load_preset = pn.widgets.Button(name="Load bathymetry", **stretch)
        self.undo = pn.widgets.Button(name="Undo geometry", disabled=True, **stretch)
        self.reset = pn.widgets.Button(name="Reset all", **stretch)
        self.run = pn.widgets.Button(name="Run simulation", button_type="primary", height=44, **stretch)
        self.cancel = pn.widgets.Button(name="Cancel calculation", disabled=True, **stretch)
        self.progress = pn.indicators.Progress(value=0, max=100, visible=False, **stretch)
        self.progress_text = pn.pane.Markdown("", visible=False, **stretch)
        self.status = pn.pane.Alert("", alert_type="info", **stretch)
        self.grid_details = pn.pane.Markdown("", **stretch)
        self.solver_info = pn.pane.Markdown("", **stretch)
        self.timestamp = pn.pane.Markdown("Run a simulation to enable synchronized playback.", **stretch)
        self.metrics = pn.pane.HTML("", min_height=120, stylesheets=[LAB_CSS], **stretch)
        self.summary = pn.pane.Markdown("", **stretch)
        self.energy_caption = pn.pane.Markdown("", **stretch)
        self.shore_caption = pn.pane.Markdown("", styles={"color": "#4c6475", "font-size": "14px"}, **stretch)
        self.player = pn.widgets.Player(name="Simulation playback", start=0, end=1, value=0,
            interval=60, loop_policy="once", disabled=True, height=120, min_height=120,
            margin=(5, 10, 12, 0), **stretch)
        self.speed = pn.widgets.Select(name="Playback speed", options={"Slow": 120, "Normal": 60, "Fast": 25}, value=60, width=170)
        self.energy_view = pn.widgets.Select(name="Color water columns by", options=["Total energy", "Kinetic energy", "Potential energy"], value="Total energy", width=220)
        self.save_scenario = pn.widgets.FileDownload(name="Save scenario", callback=self._scenario_file,
            filename="tsunami-scenario.json", button_type="default", **stretch)
        self.open_scenario = pn.widgets.FileInput(name="Open scenario", accept=".json", **stretch)
        self.save_results = pn.widgets.FileDownload(name="Download result history (CSV)", callback=self._results_file,
            filename="tsunami-history.csv", disabled=True, **stretch)
        # Use ordinary widgets so node editing does not depend on Bokeh's
        # DataTable/SlickGrid view being initialized inside a closed accordion.
        self.node_select = pn.widgets.Select(name="Seafloor node", options={"Node 1": 0}, value=0, **stretch)
        self.node_x = pn.widgets.FloatInput(name="Node x (km)", value=0., start=0., end=60., step=.01, **stretch)
        self.node_z = pn.widgets.FloatInput(name="Node z (m)", value=0., step=1., **stretch)
        self.apply_node = pn.widgets.Button(name="Apply node coordinates", **stretch)

    def _plots(self):
        self.node_data = ColumnDataSource(dict(x=[], z=[]))
        self.bed_data = ColumnDataSource(dict(x=[], z=[], floor=[]))
        self.setup_water = ColumnDataSource(dict(x=[], left=[], right=[], bottom=[], top=[]))
        self.source_data = ColumnDataSource(dict(x=[], z=[]))
        self.gauge_data = ColumnDataSource(dict(x=[], z=[]))
        self.current_water = ColumnDataSource(dict(x=[], left=[], right=[], bottom=[], top=[]))
        self.envelope_data = ColumnDataSource(dict(x=[], z=[]))
        self.front_data = ColumnDataSource(dict(x=[], z=[]))
        self.columns = ColumnDataSource(dict(left=[], right=[], bottom=[], top=[], energy=[], velocity=[], x=[]))
        self.wave_data = ColumnDataSource(dict(x=[], eta=[]))
        self.trace_data = ColumnDataSource(dict(time=[], eta=[]))
        self.budget_data = ColumnDataSource(dict(time=[], remaining=[], escaped=[], friction=[], residual=[]))

        self.editor = styled_plot("Build your seafloor", 410, x_range=Range1d(0, 60), y_range=Range1d(-1600, 250),
            x_axis_label="Distance x (km)", y_axis_label="Elevation z (m)")
        self.editor.quad(left="left", right="right", bottom="bottom", top="top", source=self.setup_water,
            fill_color="#bce2f0", fill_alpha=.75, line_color=None)
        # Opaque ground covers the portion of a water cell below the bed slope.
        self.editor.varea(x="x", y1="z", y2="floor", source=self.bed_data, fill_color=GROUND)
        self.editor.line("x", "top", source=self.setup_water, color=TEAL, line_width=2, legend_label="Initial surface")
        self.editor.line("x", "z", source=self.node_data, color=BED, line_width=2.5)
        node_renderer = self.editor.scatter("x", "z", source=self.node_data, size=10,
            fill_color="white", line_color=NAVY, line_width=2, legend_label="Seafloor nodes")
        star = self.editor.scatter("x", "z", source=self.source_data, marker="star", size=24,
            fill_color=GOLD, line_color="#9c6714", line_width=1.3, legend_label="Surface source")
        self.editor.scatter("x", "z", source=self.gauge_data, marker="diamond", size=10,
            fill_color="#9b65b0", line_color="white", legend_label="Coastal gauge")
        self.editor.add_tools(HoverTool(renderers=[node_renderer], tooltips=[("Node x", "@x{0.000} km"), ("Elevation", "@z{0.00} m")]))
        self.editor.add_tools(HoverTool(renderers=[star], tooltips=[("Source x", "@x{0.000} km"), ("Model", "Depth averaged; no source depth")]))
        self.draw_tool = PointDrawTool(renderers=[node_renderer], add=False, drag=True)
        self.editor.add_tools(self.draw_tool)
        self.editor.legend.location = "bottom_left"
        self.editor.legend.label_text_font_size = "13px"
        self.editor.legend.background_fill_alpha = .9
        self.footprint = BoxAnnotation(left=8, right=24, fill_color=GOLD, fill_alpha=.05, line_alpha=0)
        self.editor.add_layout(self.footprint)

        self.wave_plot = styled_plot("Initial surface disturbance", 155, x_axis_label="Offset from source (km)", y_axis_label="η (m)")
        self.wave_plot.toolbar_location = None
        self.wave_plot.line("x", "eta", source=self.wave_data, line_width=2.5, color=TEAL)
        self.wave_plot.add_layout(Span(location=0, dimension="width", line_color="#acbcc7", line_dash="dotted"))

        self.shore_plot = styled_plot("Shoreline run-up", 330,
            x_range=Range1d(48, 60), y_range=Range1d(-15, 30),
            x_axis_label="Distance x (km)", y_axis_label="Elevation z (m)")
        self.shore_plot.quad(left="left", right="right", bottom="bottom", top="top", source=self.current_water,
            fill_color="#98d3e7", fill_alpha=.8, line_color=None)
        self.shore_plot.varea(x="x", y1="z", y2="floor", source=self.bed_data, fill_color=GROUND)
        self.shore_plot.line("x", "z", source=self.bed_data, color=BED, line_width=2)
        self.shore_plot.line("x", "top", source=self.current_water, line_width=2.7, color=TEAL, legend_label="Water surface")
        self.shore_plot.line("x", "z", source=self.envelope_data, color="#778e9e", line_dash="dotted", line_width=1.6, legend_label="Maximum over full run")
        self.shore_plot.scatter("x", "z", source=self.front_data, size=9, color=GOLD, line_color="white", legend_label="Reported wet front")
        self.shore_plot.legend.location = "top_left"
        self.shore_plot.legend.label_text_font_size = "13px"
        self.shore_plot.legend.click_policy = "hide"

        self.energy_plot = styled_plot("Wave energy across the full profile", 330,
            x_range=self.editor.x_range, y_range=Range1d(-1600, 250),
            x_axis_label="Distance x (km)", y_axis_label="Elevation z (m)")
        self.mapper = LinearColorMapper(palette=Viridis256, low=0, high=1)
        columns = self.energy_plot.quad(left="left", right="right", bottom="bottom", top="top", source=self.columns,
            fill_color=transform("energy", self.mapper), line_color=None)
        self.energy_plot.varea(x="x", y1="z", y2="floor", source=self.bed_data, fill_color=GROUND)
        self.energy_plot.line("x", "z", source=self.bed_data, line_color=BED, line_width=2)
        self.energy_plot.line("x", "top", source=self.current_water, line_color=TEAL, line_width=1.8)
        self.colorbar = ColorBar(color_mapper=self.mapper, title="J / cell", formatter=NumeralTickFormatter(format="0.0a"),
            major_label_text_font_size="13px", title_text_font_size="14px")
        self.energy_plot.add_layout(self.colorbar, "right")
        self.energy_plot.add_tools(HoverTool(renderers=[columns], tooltips=[
            ("Distance", "@x{0.000} km"), ("Cell energy", "@energy{0,0.00} J"), ("Horizontal velocity", "@velocity{0.000} m/s")]))

        self.coast_spans = []
        for p in (self.editor, self.shore_plot, self.energy_plot):
            p.add_layout(Span(location=0, dimension="width", line_color="#a0b4c2", line_dash="dashed", line_alpha=.7))
            coast_span = Span(location=50, dimension="height", line_color=NAVY, line_dash="dashed", line_alpha=.5)
            p.add_layout(coast_span)
            self.coast_spans.append(coast_span)

        self.gauge_plot = styled_plot("Coastal gauge record", 230,
            x_range=Range1d(0, 25), y_range=Range1d(-2.5, 2.5),
            x_axis_label="Elapsed time (min)", y_axis_label="Surface η (m)")
        self.gauge_plot.line("time", "eta", source=self.trace_data, line_width=2.2, color=TEAL)
        self.gauge_cursor = Span(location=0, dimension="height", line_color=GOLD, line_width=2)
        self.gauge_plot.add_layout(self.gauge_cursor)
        self.transport_data = ColumnDataSource(dict(time=[], volume=[]))
        self.transport_plot = styled_plot("Cumulative shoreward water transport at the gauge", 230,
            x_range=Range1d(0, 25), y_range=Range1d(0, 1),
            x_axis_label="Elapsed time (min)", y_axis_label="Water passing toward shore (m³)")
        self.transport_plot.line("time", "volume", source=self.transport_data, line_width=2.2, color=NAVY)
        self.transport_plot.yaxis.formatter = NumeralTickFormatter(format="0.0a")
        self.transport_cursor = Span(location=0, dimension="height", line_color=GOLD, line_width=2)
        self.transport_plot.add_layout(self.transport_cursor)
        self.budget_plot = styled_plot("Energy accounting", 260,
            x_range=Range1d(0, 25), y_range=Range1d(0, 1),
            x_axis_label="Elapsed time (min)", y_axis_label="Energy (J)")
        for field, label, color in (
            ("remaining", "In domain", TEAL), ("escaped", "Net boundary transport", "#b0773c"),
            ("friction", "Manning friction loss", "#8c64a2"), ("residual", "Unresolved / numerical loss", "#ce6961"),
        ):
            self.budget_plot.line("time", field, source=self.budget_data, line_width=2,
                                  color=color, legend_label=label, name=label)
        self.budget_plot.yaxis.formatter = NumeralTickFormatter(format="0.0a")
        self.budget_plot.legend.location = "top_right"
        self.budget_plot.legend.label_text_font_size = "13px"
        self.budget_plot.legend.click_policy = "hide"
        self.budget_plot.add_tools(HoverTool(tooltips=[("Term", "$name"), ("Time", "$x{0.00} min"), ("Energy", "$y{0,0.00} J")], mode="mouse"))
        self.budget_cursor = Span(location=0, dimension="height", line_color=GOLD, line_width=2)
        self.budget_plot.add_layout(self.budget_cursor)
        self.handover_spans = []
        for plot in (self.gauge_plot, self.budget_plot):
            span = Span(location=0., dimension="height", line_color="#8c64a2",
                        line_dash="dashed", line_width=2, visible=False)
            plot.add_layout(span)
            self.handover_spans.append(span)

    def _model(self):
        values = {key: widget.value for key, widget in self.w.items()}
        for key in ("length", "source_x", "source_width"):
            values[key] *= 1000
        for key in ("duration", "ctcs_duration"):
            values[key] *= 60
        return Model(**values)

    def _set_nodes(self, nodes):
        self.syncing = True
        try:
            self.nodes = np.asarray(nodes, dtype=float).copy()
            self.node_data.data = dict(x=list(self.nodes[:, 0] / 1000), z=list(self.nodes[:, 1]))
            selected = min(self.node_select.value or 0, len(self.nodes) - 1)
            self.node_select.options = {f"Node {i + 1}": i for i in range(len(self.nodes))}
            self.node_select.value = selected
            self._fill_node_editor()
        finally:
            self.syncing = False

    def _fill_node_editor(self, event=None):
        i = self.node_select.value
        if i is None:
            return
        self.node_x.end = self.w["length"].value
        self.node_x.value = float(self.nodes[i, 0] / 1000)
        self.node_z.value = float(self.nodes[i, 1])
        self.node_x.disabled = self.busy or i in (0, len(self.nodes) - 1)

    def _select_node(self, event):
        if not self.syncing:
            self._fill_node_editor()

    def _apply_node(self, event):
        if self.busy or self.node_select.value is None:
            return
        i = self.node_select.value
        nodes = self.nodes.copy()
        try:
            x = nodes[i, 0] if i in (0, len(nodes) - 1) else float(self.node_x.value) * 1000
            nodes[i] = (x, float(self.node_z.value))
            nodes = normalize_nodes(nodes, self.w["length"].value * 1000)
        except (ValueError, TypeError) as exc:
            self.status.object, self.status.alert_type = str(exc), "warning"
            return
        if not np.array_equal(nodes, self.nodes):
            self._remember()
            self._set_nodes(nodes)
            # Follow the edited node if changing x changes its sorted position.
            self.node_select.value = int(np.argmin(abs(nodes[:, 0] - x)))
            self._fill_node_editor()
            self._refresh_setup()

    def _remember(self):
        self.undo_stack.append((self.nodes.copy(), self.w["source_x"].value))
        self.undo_stack = self.undo_stack[-30:]
        self.undo.disabled = False

    def _clear_result(self):
        self.player.direction = 0
        self.player.disabled = True
        self.player.value = 0
        self.result = None
        self.save_results.disabled = True
        self.summary.object = ""
        self.timestamp.object = "Configuration ready · run to calculate and animate both panels."
        self.trace_data.data = dict(time=[], eta=[])
        self.transport_data.data = dict(time=[], volume=[])
        self.budget_data.data = dict(time=[], remaining=[], escaped=[], friction=[], residual=[])
        self._history_ranges()
        self.envelope_data.data = dict(x=[], z=[])
        self.front_data.data = dict(x=[], z=[])
        for span in self.handover_spans:
            span.visible = False
        self._metrics()

    def _history_ranges(self):
        """Keep empty histories drawable, then fit the completed histories."""
        end = self.result.summary["completed_duration_s"] / 60 if self.result is not None else self.w["duration"].value
        for plot in (self.gauge_plot, self.budget_plot, self.transport_plot):
            plot.x_range.start, plot.x_range.end = 0., max(end, 1e-6)
        amplitude = max(abs(self.w["amplitude"].value), .1)
        gauge_values = np.asarray(self.trace_data.data["eta"], dtype=float)
        budget_values = np.concatenate([
            np.asarray(self.budget_data.data[field], dtype=float)
            for field in ("remaining", "escaped", "friction", "residual")
        ])
        for plot, values, fallback in (
            (self.gauge_plot, gauge_values, (-amplitude, amplitude)),
            (self.budget_plot, budget_values, (0., 1.)),
            (self.transport_plot, np.asarray(self.transport_data.data["volume"], dtype=float), (0., 1.)),
        ):
            finite = values[np.isfinite(values)]
            low, high = (min(0., float(finite.min())), max(0., float(finite.max()))) if finite.size else fallback
            pad = .1 * max(high - low, .01)
            plot.y_range.start, plot.y_range.end = low - pad, high + pad
            plot.x_range.reset_start, plot.x_range.reset_end = plot.x_range.start, plot.x_range.end
            plot.y_range.reset_start, plot.y_range.reset_end = low - pad, high + pad

    def _metrics(self):
        s = self.result.summary if self.result is not None else {}
        ctcs_only = (self.result.model.solver if self.result is not None else self.w["solver"].value) == "ctcs"
        entries = [
            ("Peak coastal crest", format_value(s.get("max_coastal_crest_m")), "At the offshore gauge"),
            ("Maximum run-up", "Not calculated" if ctcs_only else format_value(s.get("max_runup_m")),
                "Fixed coastline in CTCS-only mode" if ctcs_only else "Wetted land elevation above sea level"),
            ("Maximum inundation", "Not calculated" if ctcs_only else format_value(s.get("max_inundation_m")),
                "Land stays dry in CTCS-only mode" if ctcs_only else "Landward distance from the initial shore"),
            ("Initial wave energy", format_value(s.get("initial_energy_j"), "J"), "For the selected cross-section width"),
        ]
        if ctcs_only:
            entries += [
                ("Nearshore wave height", format_value(s.get("coastal_wave_height_m")), "Recorded crest-to-trough range at the gauge"),
                ("Local wave speed", format_value(s.get("coastal_wave_speed_m_s"), "m/s"), "√(gH) at the gauge; not flood-front speed"),
                ("Peak nearshore current", format_value(s.get("max_coastal_current_m_s"), "m/s"), "Largest |q/H| at the gauge"),
                ("Shoreward water transport", format_value(s.get("shoreward_volume_m3"), "m³"), "Water passing the gauge; not flooded volume"),
            ]
        self.metrics.object = '<div class="lab-kpis">' + "".join(
            f'<div class="lab-kpi"><span>{label}</span><strong>{value}</strong><small>{detail}</small></div>'
            for label, value, detail in entries) + "</div>"

    def _update_editor_range(self, event=None):
        if self.syncing:
            return
        if event is not None and (event.new is None or not np.isfinite(event.new)
                or not event.obj.start <= event.new <= event.obj.end):
            self.syncing = True
            try:
                event.obj.value = event.old
            finally:
                self.syncing = False
            return
        low = -self.editor_limits["depth"].value
        high = self.editor_limits["land"].value
        self.editor.y_range.start, self.editor.y_range.end = low, high
        self.editor.y_range.reset_start, self.editor.y_range.reset_end = low, high
        # Extend the bed shading to the bottom of the selected editing view.
        data = dict(self.bed_data.data)
        if len(data["z"]):
            floor = min(low, float(np.min(data["z"])) - 80., -40.)
            if np.any(np.asarray(data["floor"]) != floor):
                data["floor"] = np.full(len(data["z"]), floor)
                self.bed_data.data = data

    def _refresh_setup(self, reset_view=False):
        if self.busy or self.syncing:
            return
        hybrid = self.w["solver"].value == "hybrid"
        ctcs_only = self.w["solver"].value == "ctcs"
        self.w["ctcs_duration"].disabled = not hybrid
        self.w["front_depth"].disabled = ctcs_only
        self.w["gauge_offset"].visible = not ctcs_only
        if ctcs_only:
            self.solver_info.object = (
                "Class Module 06 CTCS throughout, with a fixed reflecting coastline and no nonlinear handover. "
                "Reports offshore wave height, speed, current, and water transport; run-up and inundation are not calculated. "
                "The observation point is 1.5 km offshore, snapped to the nearest initially wet cell. "
                "The 5% linearity guideline is flagged; drying stops the run and retains earlier results. Requires Manning n = 0.")
        elif hybrid:
            self.solver_info.object = (
                "CTCS first, then a single handover of the complete water level and flow to the nonlinear solver. "
                "The stage limit is a maximum; coastal or linearity checks can switch earlier.")
        else:
            self.solver_info.object = "The nonlinear shallow-water solver calculates propagation, run-up, and flooding throughout."
        self.shore_plot.title.text = "Nearshore waves · fixed coastline" if ctcs_only else "Shoreline run-up"
        self.shore_caption.object = (
            "CTCS-only: the initial coastline stays fixed and land stays dry. Run-up and inundation are not calculated. "
            "The offshore gauge measures the incoming and reflected wave; its water transport is not a flooded-land volume. "
            if ctcs_only else "Gold dot: reported wet front. Inland dips start dry, including below sea level. "
        ) + ("The view includes the offshore approach and the full profile to the right domain boundary. "
            "Dashed vertical line: initial shore. Dotted envelope: maximum surface over the recorded interval.")
        self._clear_result()
        self.progress.visible = self.progress_text.visible = False
        self.grid_details.object = ""
        length = self.w["length"].value * 1000
        dense_x = np.linspace(0, length, 1201)
        b = np.interp(dense_x, self.nodes[:, 0], self.nodes[:, 1])
        floor = min(float(b.min()) - 80, -40)
        self.bed_data.data = dict(x=dense_x / 1000, z=b, floor=np.full_like(b, floor))
        resting_depth = still_water_depth(self.nodes, dense_x, b)
        sea = np.where(resting_depth > 1e-6, resting_depth + b, np.nan)
        self.setup_water.data = water_columns(dense_x, b, sea, length)
        self.current_water.data = water_columns(dense_x, b, sea, length)
        self.columns.data = dict(left=[], right=[], bottom=[], top=[], energy=[], velocity=[], x=[])
        self.source_data.data = dict(x=[self.w["source_x"].value], z=[0.0])
        self.gauge_data.data = dict(x=[], z=[])
        height = max(float(b.max()), 10.0, abs(self.w["amplitude"].value) * 3)
        if reset_view:
            self.editor.x_range.start, self.editor.x_range.end = 0, length / 1000
        low, high = floor, height + max(40., (height - floor) * .08)
        self._update_editor_range()
        self.energy_plot.y_range.start, self.energy_plot.y_range.end = low, high
        coast = shoreline_to_right(self.nodes, self.w["source_x"].value * 1000)
        for span in self.coast_spans:
            span.visible = coast is not None
            if coast is not None:
                span.location = coast / 1000
        self.footprint.left = self.w["source_x"].value - 2 * self.w["source_width"].value
        self.footprint.right = self.w["source_x"].value + 2 * self.w["source_width"].value
        r = np.linspace(-4.5, 4.5, 301)
        self.wave_data.data = dict(x=r * self.w["source_width"].value,
            eta=self.w["amplitude"].value * wavelet_shape(r, self.w["wavelet"].value))
        self.energy_caption.object = (f"Columns will show **joules per computational cell** for a **{self.w['width'].value:,.0f} m** "
            "cross-section width. Color is uniform through each column because the model is depth averaged.")
        self._shore_view(coast, length)
        try:
            m = self._model()
            x, bed = grid(m, self.nodes)
            h, q = initial_state(m, self.nodes, x, bed)
            self.setup_water.data = water_columns(x, bed, np.where(h > m.dry_depth, h + bed, np.nan), m.length)
            speed = np.max(abs(np.divide(q, h, out=np.zeros_like(q), where=h > m.dry_depth)) + np.sqrt(m.gravity * h))
            dt_limit = m.cfl * m.actual_dx / max(float(speed), 1e-12)
            actual_dt = min(m.dt, dt_limit) if m.adaptive else m.dt
            start_reason = None
            timing = "Nonlinear CFL uses |u| + √(gh); the limit changes during the run."
            if hybrid or ctcs_only:
                reference = still_water_depth(self.nodes, x, bed, m.dry_depth)
                ocean_shore = shoreline_to_right(self.nodes, float(self.nodes[0, 0])) is not None
                if ctcs_only:
                    setup_reason = ctcs_only_setup_reason(m, h, q, reference)
                    if setup_reason is not None:
                        raise ValueError(setup_reason)
                start_reason = ctcs_handover_reason(m, h, q, reference, ocean_shore and not ctcs_only)
                if ctcs_only or start_reason is None:
                    actual_dt, _, dt_limit = ctcs_time_step(m, reference)
                    if ctcs_only:
                        timing = (f"CTCS uses constant Δt and √(gH) for the requested **{m.duration / 60:g} min**, "
                            "unless a wet cell would dry. The CTCS stage-limit control is unused. "
                            "The 5% linearity guideline triggers a warning, not a solver change.")
                        if start_reason is not None:
                            timing += f" **Outside the linearity guideline at t = 0:** {start_reason}"
                    else:
                        timing = (f"CTCS uses constant Δt and √(gH), for at most **{min(m.ctcs_duration, m.duration) / 60:g} min**. "
                            "After handover, nonlinear CFL uses |u| + √(gh).")
                else:
                    timing = f"**CTCS will be skipped:** {start_reason} The nonlinear solver starts at t = 0."
            self.grid_details.object = (f"**{m.cells:,} cells** · actual Δx **{m.actual_dx:.3g} m**\n\n"
                f"Initial CFL limit **{dt_limit:.4g} s** · initial Δt **{actual_dt:.4g} s**\n\n"
                f"{timing}")
            if not m.adaptive and m.dt > dt_limit:
                raise ValueError(f"Fixed Δt exceeds the initial CFL limit of {dt_limit:.4g} s.")
            reference = still_water_depth(self.nodes, x, bed, m.dry_depth)
            gauge = observation_index(m, x, reference, coast)
            if gauge is not None:
                self.gauge_data.data = dict(x=[x[gauge] / 1000], z=[0.])
                if x[gauge] >= m.source_x:
                    route = (x >= m.source_x) & (x <= x[gauge]) & (reference > m.dry_depth)
                    travel = np.sum(m.actual_dx / np.sqrt(m.gravity * reference[route]))
                    self.grid_details.object += f"\n\nLong-wave travel estimate to gauge: **{travel / 60:.1f} min**."
            message = "Ready. Edit the profile or source, then run the simulation."
            if ctcs_only:
                message = "Ready for CTCS-only propagation. Nearshore measurements do not predict flooding."
                if start_reason is not None:
                    message += " The initial wave exceeds the linearity guideline; results will be flagged."
            elif coast is None:
                message = "Ready for propagation. Add a beach crossing z = 0 to calculate right-hand shoreline run-up."
            if hybrid and start_reason is not None:
                message += f" CTCS is skipped for this setup: {start_reason}"
            self.status.object, self.status.alert_type = message, "info"
            self.run.disabled = False
            self.save_scenario.disabled = False
        except (ValueError, TypeError, OverflowError) as exc:
            self.run.disabled = True
            self.save_scenario.disabled = True
            self.status.object, self.status.alert_type = str(exc), "warning"

    def _shore_view(self, coast, length):
        right = length
        if coast is None:
            left = .7 * length
        else:
            spread = max(1000, min(5000, .05 * length))
            left = max(0, coast - spread)
        if right <= left:
            right = left + 1
        self.shore_plot.x_range.start, self.shore_plot.x_range.end = left / 1000, right / 1000
        self.shore_plot.x_range.reset_start, self.shore_plot.x_range.reset_end = left / 1000, right / 1000
        # Piecewise linear bed extrema occur at nodes; include every land node
        # so a narrow hill is fully visible along with the offshore approach.
        visible_nodes = self.nodes[(self.nodes[:, 0] >= left) & (self.nodes[:, 0] <= right), 0]
        xs = np.unique(np.r_[left, visible_nodes, right])
        zs = np.interp(xs, self.nodes[:, 0], self.nodes[:, 1])
        low, high = float(zs.min()), float(zs.max())
        if self.result is not None:
            r = self.result
            near = (r.x >= left) & (r.x <= right)
            if near.any():
                high = max(high, float(np.max((r.maximum_depth + r.bed)[near])))
        pad = max(2, .12 * max(high - low, 5))
        self.shore_plot.y_range.start, self.shore_plot.y_range.end = low - pad, high + pad
        self.shore_plot.y_range.reset_start, self.shore_plot.y_range.reset_end = low - pad, high + pad

    def _set_source_position(self, position):
        """Keep both the source slider and exact-entry limit inside the domain."""
        slider = self.w["source_x"]
        length = self.w["length"].value
        syncing = self.syncing
        self.syncing = True
        try:
            # Expand bounds before moving right; move left before shrinking them.
            if length > slider.fixed_end:
                slider.param.update(end=length, fixed_end=length)
            slider.value = float(np.clip(position, 0., length))
            slider.param.update(end=length, fixed_end=length)
        finally:
            self.syncing = syncing

    def _on_control(self, event):
        if self.syncing or self.busy:
            return
        if event.obj is self.w["length"]:
            self._remember()
            ratio = event.new / event.old
            nodes = self.nodes.copy()
            nodes[:, 0] *= ratio
            self.syncing = True
            try:
                self._set_source_position(self.w["source_x"].value * ratio)
            finally:
                self.syncing = False
            self._set_nodes(nodes)
            self.undo_stack.clear()  # Undo records belong to the previous coordinate domain.
            self.undo.disabled = True
        self._refresh_setup(reset_view=event.obj is self.w["length"])

    def _on_node_data(self, attr, old, new):
        if self.syncing:
            return
        if self.busy:
            self._set_nodes(self.nodes)
            return
        try:
            nodes = np.column_stack((np.asarray(new["x"], dtype=float) * 1000, np.asarray(new["z"], dtype=float)))
            # Dragging an endpoint changes its elevation, while its x stays fixed.
            if len(nodes) == len(self.nodes):
                nodes[0, 0], nodes[-1, 0] = 0., self.w["length"].value * 1000
            nodes = normalize_nodes(nodes, self.w["length"].value * 1000)
        except (ValueError, TypeError) as exc:
            self._set_nodes(self.nodes)
            self.status.object, self.status.alert_type = str(exc), "warning"
            return
        if not np.array_equal(nodes, self.nodes):
            self._remember()
            self._set_nodes(nodes)
            self._refresh_setup()

    def _tap(self, event):
        if self.busy or event.x is None or event.y is None:
            return
        length = self.w["length"].value * 1000
        x = event.x * 1000
        if not 0 <= x <= length or not np.isfinite(event.y):
            return
        if self.mode.value == "Place source":
            bed = np.array([np.interp(x, self.nodes[:, 0], self.nodes[:, 1])])
            if still_water_depth(self.nodes, np.array([x]), bed)[0] <= 1e-6:
                self.status.object, self.status.alert_type = "Place the source in the offshore water. Inland depressions start dry.", "warning"
                return
            self._remember()
            self.w["source_x"].value = event.x
        elif self.mode.value == "Add nodes":
            if len(self.nodes) >= 64:
                self.status.object, self.status.alert_type = "The editor supports up to 64 nodes.", "warning"
                return
            if x < 1 or length - x < 1 or np.min(abs(self.nodes[:, 0] - x)) < max(1, length * 1e-6):
                self.status.object, self.status.alert_type = "Choose a distinct x coordinate away from the endpoints.", "warning"
                return
            try:
                nodes = normalize_nodes(np.vstack((self.nodes, (x, event.y))), length)
            except ValueError as exc:
                self.status.object, self.status.alert_type = str(exc), "warning"
                return
            self._remember()
            self._set_nodes(nodes)
            self._refresh_setup()
        elif self.mode.value == "Delete nodes" and len(self.nodes) > 2:
            xspan = max(.001, self.editor.x_range.end - self.editor.x_range.start)
            zspan = max(1, self.editor.y_range.end - self.editor.y_range.start)
            distance = np.hypot((self.nodes[:, 0] / 1000 - event.x) / xspan, (self.nodes[:, 1] - event.y) / zspan)
            i = int(np.argmin(distance))
            if distance[i] < .045 and 0 < i < len(self.nodes) - 1:
                self._remember()
                self._set_nodes(np.delete(self.nodes, i, axis=0))
                self._refresh_setup()

    def _on_mode(self, event=None):
        self.editor.toolbar.active_drag = self.draw_tool if self.mode.value == "Move nodes" and not self.busy else "auto"

    def _load_preset(self, event):
        self._remember()
        self._set_nodes(preset_nodes(self.preset.value, self.w["length"].value * 1000))
        self._refresh_setup(reset_view=True)

    def _undo(self, event):
        if not self.undo_stack:
            return
        nodes, source_x = self.undo_stack.pop()
        self.syncing = True
        try:
            self.w["source_x"].value = source_x
        finally:
            self.syncing = False
        self._set_nodes(nodes)
        self.undo.disabled = not self.undo_stack
        self._refresh_setup()

    def _reset(self, event):
        self.syncing = True
        try:
            self.w["length"].value = self.defaults["length"]
            self._set_source_position(self.defaults["source_x"])
            for key, value in self.defaults.items():
                if key not in ("length", "source_x"):
                    self.w[key].value = value
            for key, value in self.editor_defaults.items():
                self.editor_limits[key].value = value
            self.preset.value = "Continental shelf"
            self.mode.value = MODES[0]
            self.energy_view.value = "Total energy"
        finally:
            self.syncing = False
        self.undo_stack.clear()
        self.undo.disabled = True
        self._set_nodes(preset_nodes())
        self._on_mode()
        self._refresh_setup(reset_view=True)

    def _set_busy(self, busy):
        self.busy = busy
        for widget in list(self.w.values()) + [self.mode, self.preset, self.load_preset, self.reset, self.save_scenario, self.open_scenario]:
            widget.disabled = busy
        self.w["ctcs_duration"].disabled = busy or self.w["solver"].value != "hybrid"
        self.w["front_depth"].disabled = busy or self.w["solver"].value == "ctcs"
        self.undo.disabled = busy or not self.undo_stack
        self.node_select.disabled = self.node_z.disabled = self.apply_node.disabled = busy
        self._fill_node_editor()
        self.run.disabled = busy
        self.cancel.disabled = not busy
        self.player.disabled = busy or self.result is None or len(self.result.times) < 2
        if busy:
            self.editor.toolbar.active_drag = None
        else:
            self._on_mode()

    def _run(self, event):
        if self.busy:
            return
        try:
            model = self._model()
            nodes = normalize_nodes(self.nodes.copy(), model.length)
        except (ValueError, TypeError) as exc:
            self.status.object, self.status.alert_type = str(exc), "warning"
            return
        self._clear_result()
        self._set_busy(True)
        self.cancel_event = Event()
        self.updates = SimpleQueue()
        self.started_at = perf_counter()
        self.progress.value = 0
        self.progress.visible = self.progress_text.visible = True
        self.progress_text.object = "**Preparing calculation · 0%**"
        self.status.object = ("Calculating CTCS wave propagation, offshore measurements, and energy…"
            if model.solver == "ctcs" else "Calculating wave propagation, shoreline motion, and energy…")
        self.status.alert_type = "info"
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.future = self.executor.submit(simulate, model, nodes,
            lambda percent, phase: self.updates.put((percent, phase)), self.cancel_event.is_set)
        self.poller = pn.state.add_periodic_callback(self._poll, period=100)

    def _poll(self):
        while True:
            try:
                percent, phase = self.updates.get_nowait()
            except Empty:
                break
            self.progress.value = percent
            self.progress_text.object = f"**{phase} · {percent}%**"
        if not self.future.done():
            return
        self.poller.stop()
        try:
            self.result = self.future.result()
            r = self.result
            self.player.end, self.player.value = max(1, len(r.times) - 1), 0
            hist = r.history
            self.trace_data.data = dict(time=hist["time_s"] / 60, eta=hist["coastal_eta_m"])
            self.transport_data.data = dict(time=hist["time_s"] / 60, volume=hist["shoreward_volume_m3"])
            self.budget_data.data = dict(time=hist["time_s"] / 60, remaining=hist["remaining_j"], escaped=hist["boundary_out_j"],
                friction=hist["friction_loss_j"], residual=hist["residual_j"])
            self._history_ranges()
            if r.summary["handover_time_s"] is not None:
                for span in self.handover_spans:
                    span.location = r.summary["handover_time_s"] / 60
                    span.visible = True
            visible_water = (r.maximum_depth > r.model.dry_depth if r.model.solver == "ctcs" else
                r.maximum_depth >= r.model.front_depth)
            self.envelope_data.data = dict(x=r.x / 1000,
                z=np.where(visible_water, r.maximum_depth + r.bed, np.nan))
            self._metrics()
            self._shore_view(r.shoreline, r.model.length)
            self._set_energy_scale()
            self._render()
            self.save_results.disabled = False
            elapsed = perf_counter() - self.started_at
            stopped = r.summary["stopped_early"]
            self.progress.value = min(100, int(100 * r.summary["completed_duration_s"] / r.model.duration))
            self.progress_text.object = (f"**Partial result · {elapsed:.2f} s calculation time**" if stopped else
                f"**Complete · {elapsed:.2f} s calculation time**")
            message = "Calculation complete. Use the player to animate the shoreline and energy together."
            if r.model.solver == "ctcs":
                message = "CTCS calculation complete. The coastline stayed fixed; run-up and inundation were not calculated."
                if stopped:
                    message = (f"CTCS stopped at {r.summary['completed_duration_s'] / 60:.3g} of "
                        f"{r.model.duration / 60:g} min. {r.summary['stop_reason']} Earlier results remain available.")
                if r.summary["linearity_warning"] is not None:
                    message += (f" The linearity guideline was exceeded at {r.summary['linearity_warning_time_s'] / 60:.3g} min; "
                        "later values are linear-model extrapolations.")
            elif r.model.solver == "hybrid":
                if r.summary["ctcs_steps"] == 0:
                    message += " CTCS was skipped; nonlinear evolution was used from the start."
                elif r.summary["handover_time_s"] is not None:
                    message += f" CTCS handed over at {r.summary['handover_time_s'] / 60:.3g} min."
                else:
                    message += " The interval ended during CTCS; the handover triggers were not reached."
            if r.gauge_index is not None and r.summary["arrival_time_s"] is None:
                message += " No threshold arrival was recorded at the gauge in the accepted interval."
            warned = stopped or r.summary["linearity_warning"] is not None
            self.status.object, self.status.alert_type = message, "warning" if warned else "success"
            self._result_summary()
        except SimulationCancelled:
            self.status.object, self.status.alert_type = "Calculation cancelled. Adjust the setup or run again.", "info"
            self.progress_text.object = "**Cancelled**"
        except Exception as exc:
            self.result = None
            self.status.object, self.status.alert_type = f"Calculation stopped: {exc}", "danger"
            self.progress_text.object = "**Calculation stopped**"
        finally:
            self.executor.shutdown(wait=False)
            self._set_busy(False)

    def _set_energy_scale(self):
        if self.result is None:
            return
        r = self.result
        k, p = energy_components(r.depth, r.discharge, r.bed, r.model.density,
            r.model.gravity, r.model.width, r.model.actual_dx, r.model.dry_depth,
            reference_depth=r.reference_depth, linear=r.model.solver == "ctcs")
        values = k if self.energy_view.value == "Kinetic energy" else p if self.energy_view.value == "Potential energy" else k + p
        self.mapper.low = min(0., float(np.min(values)))
        self.mapper.high = max(float(np.max(values)), 1e-12)
        self.colorbar.title = "J / cell"

    def _render(self, event=None):
        if self.result is None:
            return
        r = self.result
        ctcs_only = r.model.solver == "ctcs"
        i = min(self.player.value, len(r.times) - 1)
        h, q = r.depth[i], r.discharge[i]
        visible_water = h > r.model.dry_depth if ctcs_only else h >= r.model.front_depth
        surface = np.where(visible_water, h + r.bed, np.nan)
        self.current_water.data = water_columns(r.x, r.bed, surface, r.model.length)
        k, p = energy_components(h, q, r.bed, r.model.density, r.model.gravity,
            r.model.width, r.model.actual_dx, r.model.dry_depth,
            reference_depth=r.reference_depth, linear=ctcs_only)
        energy = k if self.energy_view.value == "Kinetic energy" else p if self.energy_view.value == "Potential energy" else k + p
        velocity_depth = r.reference_depth if ctcs_only else h
        velocity = np.divide(q, velocity_depth, out=np.zeros_like(q), where=velocity_depth > r.model.dry_depth)
        self.columns.data = dict(left=(r.x - r.model.actual_dx / 2) / 1000,
            right=(r.x + r.model.actual_dx / 2) / 1000, x=r.x / 1000,
            bottom=r.bed, top=np.where(h > r.model.dry_depth, h + r.bed, r.bed), energy=energy, velocity=velocity)
        j = min(int(np.searchsorted(r.history["time_s"], r.times[i])), len(r.history["time_s"]) - 1)
        front = r.history["front_x_m"][j]
        if np.isfinite(front):
            self.front_data.data = dict(x=[front / 1000], z=[float(np.interp(front, r.nodes[:, 0], r.nodes[:, 1]))])
        else:
            self.front_data.data = dict(x=[], z=[])
        self.gauge_cursor.location = self.budget_cursor.location = self.transport_cursor.location = r.times[i] / 60
        gauge_eta = r.history["coastal_eta_m"][j]
        self.timestamp.object = (f"**Elapsed {r.times[i] / 60:.2f} min** · frame {i + 1} / {len(r.times)} · "
            f"gauge surface {format_value(gauge_eta)} · ")
        if ctcs_only:
            self.timestamp.object += (f"gauge current {format_value(r.history['coastal_velocity_m_s'][j], 'm/s')} · "
                "run-up and inundation: not calculated")
        else:
            self.timestamp.object += f"instantaneous run-up {format_value(r.history['runup_m'][j])}"
        phase = "CTCS propagation (fixed wet cells)" if r.history["solver_phase"][j] == 0 else "Nonlinear propagation and run-up"
        self.timestamp.object += f" · **{phase}**"
        self.energy_caption.object = (f"**{self.energy_view.value}** · total in domain **{np.sum(energy):,.3g} J** · "
            f"Δx = **{r.model.actual_dx:.3g} m**, cross-section width = **{r.model.width:,.0f} m**. "
            "The color scale stays fixed through playback. Each column represents depth-integrated energy, with no resolved vertical variation.")
        if np.any((r.reference_depth == 0) & (r.bed < 0)):
            self.energy_caption.object += (" Potential and total cell energies can be negative in flooded lowland "
                "because water descending below sea level loses gravitational potential energy.")
        if r.model.solver == "hybrid":
            self.energy_caption.object += (" The same mechanical-energy diagnostic is used before and after handover; "
                "the CTCS stage is a linear approximation, so its energy residual includes that approximation.")
        elif ctcs_only:
            self.energy_caption.object += (" CTCS-only energy uses the linear expression ρWΔx(q²/H + gη²)/2 "
                "on initially wet cells. H is the fixed initial depth. No nonlinear stage or modeled friction is used.")

    def _result_summary(self):
        r, s = self.result, self.result.summary
        gauge = "No right-hand shoreline or coastal gauge in this profile."
        if r.gauge_index is not None:
            i = r.gauge_index
            gauge = f"Offshore gauge: **x = {r.x[i] / 1000:.3f} km**, initial depth **{r.reference_depth[i]:.2f} m**. "
            if r.shoreline is not None:
                gauge += f"**{r.shoreline - r.x[i]:.1f} m** seaward of the initial shore. "
            else:
                gauge += "There is no shoreline; gauge distance is measured from the right domain boundary. "
            gauge += f"Threshold arrival: **{s['arrival_time_s'] / 60:.2f} min**." if s["arrival_time_s"] is not None else "No threshold arrival."
            gauge += f" Arrival threshold: |η| ≥ **{s['arrival_threshold_m']:.3g} m**."
        initial = s["initial_energy_j"]
        residual = f"{s['residual_j']:,.3g} J"
        if initial > 1e-12:
            residual += f" ({100 * s['residual_j'] / initial:.2f}% of initial energy)"
        method = "**Computation:** nonlinear shallow-water throughout."
        nearshore = ""
        if r.model.solver == "ctcs":
            method = (f"**Computation:** CTCS propagation only · **{s['ctcs_steps']:,} CTCS steps**, "
                f"**{s['nonlinear_steps']} nonlinear steps** · constant Δt **{s['ctcs_dt_s']:.4g} s**. "
                "Any coastline stays fixed and reflects waves; land stays dry. "
                "Run-up and inundation: **not calculated by this method**.")
            if s["stopped_early"]:
                method += (f"\n\n**Partial result:** {s['completed_duration_s'] / 60:.4g} of "
                    f"{r.model.duration / 60:g} requested minutes. {s['stop_reason']}")
            if s["linearity_warning"] is not None:
                method += (f"\n\n**Linearity warning at {s['linearity_warning_time_s'] / 60:.4g} min:** "
                    f"{s['linearity_warning']} Later values are linear-model extrapolations, not reliable nonlinear predictions.")
            if r.gauge_index is not None:
                nearshore = (
                    "**Offshore measurements over the accepted interval:**\n\n"
                    "| Quantity | Value |\n| --- | --- |\n"
                    f"| Maximum crest elevation | {format_value(s['max_coastal_crest_m'])} |\n"
                    f"| Minimum surface elevation | {format_value(s['coastal_trough_m'])} |\n"
                    f"| Recorded crest-to-trough wave height | {format_value(s['coastal_wave_height_m'])} |\n"
                    f"| Local long-wave speed √(gH) | {format_value(s['coastal_wave_speed_m_s'], 'm/s')} |\n"
                    f"| Peak current magnitude | {format_value(s['max_coastal_current_m_s'], 'm/s')} |\n"
                    f"| Cumulative shoreward water transport | {format_value(s['shoreward_volume_m3'], 'm³')} |\n\n"
                    "Water transport uses Module 08 trapezoidal integration of W max(q, 0) at the gauge over all accepted steps. "
                    "It is water crossing this offshore section, not water retained on land. Repeated crossings after reflection count again. "
                    "Wave height is the full record's maximum minus minimum, which can span different waves. "
                    "Wave speed describes propagation; current describes water motion. Neither is a flood-front speed.\n\n")
        elif r.model.solver == "hybrid":
            method = (f"**Computation:** CTCS propagation + nonlinear run-up · **{s['ctcs_steps']:,} CTCS steps** "
                f"and **{s['nonlinear_steps']:,} nonlinear steps**. ")
            if s["handover_time_s"] is None:
                method += "The simulation ended during CTCS, before any handover trigger."
            else:
                method += (f"Handover at **{s['handover_time_s'] / 60:.4g} min**: {s['handover_reason']} "
                    "Water depth and discharge were retained on the same grid. The purple dashed history line marks this time.")
            if s["ctcs_dt_s"] is not None:
                method += f" CTCS Δt was constant at **{s['ctcs_dt_s']:.4g} s**."
        reporting = ("Run-up and inundation are not calculated. Nearshore measurements use every accepted time step, not just movie frames."
            if r.model.solver == "ctcs" else
            f"Run-up and inundation are cell-resolved estimates, with horizontal resolution about **{r.model.actual_dx:.3g} m** "
            f"and a **{r.model.front_depth:.3g} m** wet-front reporting threshold. Peaks use every time step, not just movie frames.")
        residual_note = ("The residual measures drift in the linear energy diagnostic and boundary accounting; it is not modeled physical dissipation. "
            if r.model.solver == "ctcs" else
            "The residual includes numerical smoothing and unresolved bore dissipation; it is not a measurement of physical heating. ")
        self.summary.object = (
            f"{gauge}\n\n{method}\n\n{nearshore}**Numerics:** {s['steps']:,} explicit steps · Δx = {s['actual_dx_m']:.4g} m · "
            f"actual Δt range {s['dt_min_s']:.4g}–{s['dt_max_s']:.4g} s.\n\n"
            f"**Energy accounting at the final step:** net outward boundary transport **{s['boundary_out_j']:,.3g} J** · "
            f"Manning friction loss **{s['friction_loss_j']:,.3g} J** · unresolved/numerical residual **{residual}**. "
            f"{residual_note}"
            f"Volume-balance residual: **{s['mass_balance_m3']:.3g} m³**.\n\n"
            f"{reporting}"
        )

    def _energy_changed(self, event):
        self._set_energy_scale()
        self._render()

    def _scenario_file(self):
        payload = dict(schema_version=1, parameters=asdict(self._model()), nodes=self.nodes.tolist())
        return io.BytesIO(json.dumps(payload, indent=2).encode("utf-8"))

    def _load_scenario(self, event):
        if not event.new or self.busy:
            return
        try:
            if len(event.new) > 128000:
                raise ValueError("Use a scenario JSON file smaller than 128 kB.")
            payload = json.loads(event.new)
            if payload.get("schema_version") != 1:
                raise ValueError("Unknown scenario schema version.")
            parameters = dict(payload["parameters"])
            # Older saved scenarios describe the original nonlinear-only model.
            parameters.setdefault("solver", "nonlinear")
            defaults = Model()
            parameters["max_frames"] = defaults.max_frames
            model = Model(**parameters)
            nodes = normalize_nodes(payload["nodes"], model.length)
            # Check source placement before replacing the current editor setup.
            x, bed = grid(model, nodes)
            initial_state(model, nodes, x, bed)
            editable = set(self.w)
            for key, value in asdict(model).items():
                if key not in editable and value != getattr(defaults, key):
                    raise ValueError(f"This interface keeps {key} at its documented default.")
            values = {key: getattr(model, key) for key in self.w}
            for key in ("length", "source_x", "source_width"):
                values[key] /= 1000
            for key in ("duration", "ctcs_duration"):
                values[key] /= 60
            for key, value in values.items():
                widget = self.w[key]
                if isinstance(widget, (pn.widgets.FloatSlider, pn.widgets.EditableFloatSlider)):
                    upper = values["length"] if key == "source_x" else widget.end
                    if not widget.start <= value <= upper:
                        raise ValueError(f"Scenario {key} is outside the interface range.")
                if key == "density" and value not in (1000., 1025.):
                    raise ValueError("Choose a supported water density.")
            self.syncing = True
            try:
                self.w["length"].value = values["length"]
                self._set_source_position(values["source_x"])
                for key, value in values.items():
                    if key not in ("length", "source_x"):
                        self.w[key].value = value
            finally:
                self.syncing = False
            self.undo_stack.clear()
            self.undo.disabled = True
            self._set_nodes(nodes)
            self._refresh_setup(reset_view=True)
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            self.status.object, self.status.alert_type = f"Could not open scenario: {exc}", "warning"

    def _results_file(self):
        if self.result is None:
            return io.BytesIO(b"")
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        names = list(self.result.history)
        writer.writerow(names)
        writer.writerows(zip(*(self.result.history[name] for name in names)))
        return io.BytesIO(stream.getvalue().encode("utf-8"))

    def _cleanup(self):
        self.cancel_event.set()
        if self.poller is not None:
            self.poller.stop()
        if self.executor is not None:
            self.executor.shutdown(wait=False)

    def _connect(self):
        for widget in self.w.values():
            widget.param.watch(self._on_control, "value")
        for widget in self.editor_limits.values():
            widget.param.watch(self._update_editor_range, "value")
        self.editor.on_event(Tap, self._tap)
        self.node_data.on_change("data", self._on_node_data)
        self.node_select.param.watch(self._select_node, "value")
        self.apply_node.on_click(self._apply_node)
        self.mode.param.watch(self._on_mode, "value")
        self.load_preset.on_click(self._load_preset)
        self.undo.on_click(self._undo)
        self.reset.on_click(self._reset)
        self.run.on_click(self._run)
        self.cancel.on_click(lambda event: self.cancel_event.set())
        self.player.param.watch(self._render, "value")
        self.energy_view.param.watch(self._energy_changed, "value")
        self.speed.param.watch(lambda event: setattr(self.player, "interval", event.new), "value")
        self.open_scenario.param.watch(self._load_scenario, "value")
        self._on_mode()

    def view(self):
        w = self.w
        physics = pn.pane.Markdown("""### What the model resolves
Long surface waves along one cross-section; depth-averaged horizontal flow,
shoaling, reflection, and inundation of initially dry land.

The default staged solver uses linear CTCS offshore, then hands the complete
state to nonlinear shallow-water evolution. Handover is global and happens once;
CTCS does not continue offshore after the switch. Nonlinear-only mode is also available.
**CTCS propagation only** uses the class wave update throughout, with a fixed
coastline and dry land. It reports offshore wave measurements and water transport,
but does not calculate run-up or inundation.

Only water connected to the left offshore edge is filled initially. Land behind
the first shoreline starts dry, including dips below sea level, and can flood
when waves overtop the coastal barrier in a mode with nonlinear evolution.

The star sets **source x**, not depth. Wavelet choices are spatial initial
surface profiles, with amplitude in metres. Short waves, vertical flow,
frequency dispersion, and alongshore spreading are outside this model.
""")
        numerics = pn.pane.Markdown("""### Connection to GPGN 436
**Module 06:** explicit hyperbolic evolution, wave sources, boundary conditions,
and the CFL stability condition. In the small-amplitude limit,
ηₜₜ = g ∂ₓ(h₀ ∂ₓη), with c = √(gh₀).

**Module 07:** piecewise linear interpolation between your seafloor nodes.

**Module 08:** rectangular integration of water volume and mechanical energy,
and trapezoidal integration of shoreward flow through the offshore gauge.

**Default computation:** the Module 06 three-level CTCS update evolves
ηₜₜ = g ∂ₓ(H ∂ₓη), with fixed initial ocean depth H and a Taylor first step.
It uses a constant CFL-limited Δt. At the stage time limit, the coastal guard,
or a 5% local displacement/flow threshold, the full h and q state passes to
nonlinear evolution without restarting the wave or resetting energy/volume budgets.
Manning friction or an initially unsuitable linear state starts nonlinear evolution immediately.

**CTCS-only option:** the same centered class stencil runs for the requested
simulation duration, with no stage limit or nonlinear handover. The 5% guideline
is flagged rather than triggering a method change. A trial that would dry an
initially wet cell is rejected and earlier results are retained as a partial run.
Manning friction is unsupported in this option and must be zero.

To let the shoreline move, the nonlinear stage evolves **h** and **q = hu**.
Limited MUSCL reconstruction, a local Lax-Friedrichs flux, hydrostatic bed
corrections, and two-stage SSP-RK2 extend the class ideas to wet/dry cells. These additions are
explained in `README.md`; they are not the CTCS acoustic solver from class.

**Energy:** initial = remaining + net outward boundary transport + modeled
friction loss + unresolved/numerical residual. The residual is calculated
explicitly and may have either sign. It is not independently measured heat.

**Coastal crest** is η at the labeled offshore gauge. **Run-up** is the highest
initially dry bed elevation wetted above the reporting threshold. **Inundation**
is the connected landward wet-front distance. All refer to the first right-hand
coast downstream of the source. Plot axes use different horizontal/vertical
scales; the water surface uses its physical elevation without exaggeration.

**CTCS-only measurements:** wave height is the recorded maximum minus minimum
surface at the offshore gauge. Wave speed is √(gH); current is q/H. Shoreward
water transport is W ∫ max(q, 0) dt over the accepted interval. Repeated crossings
count again, so this is not the volume flooding land. With no shoreline, the
gauge is placed 1.5 km from the right domain boundary. CTCS-only always targets
1.5 km offshore; the other methods retain the adjustable gauge distance.
""")
        sidebar = [
            pn.pane.Markdown("## Experiment\nBuild a cross-section, choose a surface disturbance, and follow it to shore."),
            w["solver"], w["ctcs_duration"], self.solver_info,
            pn.pane.Markdown("### Geometry"), self.mode,
            pn.pane.Markdown("Click to add/delete or place the source. In **Move nodes**, drag a dot. Endpoint x positions stay fixed."),
            self.preset, pn.Row(self.load_preset, self.undo), w["length"],
            self.editor_limits["depth"], self.editor_limits["land"],
            pn.pane.Markdown("These two limits set the editor's visible vertical range. Depth is measured below sea level; land elevation is above it."),
            pn.pane.Markdown("### Source"), w["wavelet"],
            pn.Row(w["amplitude"], self.amplitude_info, margin=0, sizing_mode="stretch_width"),
            pn.Row(w["source_width"], self.source_width_info, margin=0, sizing_mode="stretch_width"),
            w["source_x"], w["direction"],
            plot_pane(self.wave_plot),
            pn.pane.Markdown("### Space & time"), w["dx"], w["dt"], w["adaptive"], w["duration"], self.grid_details,
            pn.Accordion(("Water, boundaries & shoreline", pn.Column(w["width"], w["density"], w["manning"],
                w["left_boundary"], w["right_boundary"], w["gauge_offset"], w["front_depth"],
                sizing_mode="stretch_width")), active=[], sizing_mode="stretch_width"),
            self.run, self.cancel, self.progress_text, self.progress,
            pn.layout.Divider(), self.save_scenario, pn.pane.Markdown("**Open a saved scenario (.json)**"), self.open_scenario, self.reset,
            pn.Accordion(("Model assumptions", physics), active=[], sizing_mode="stretch_width"),
        ]
        editor_card = pn.Card(plot_pane(self.editor), pn.Accordion(("Edit exact node coordinates", pn.Column(
            pn.pane.Markdown("Choose a node, edit x in **km** and z in **m**, then apply. Endpoint x positions are fixed at the domain boundaries."),
            self.node_select, pn.Row(self.node_x, self.node_z, sizing_mode="stretch_width"),
            self.apply_node, sizing_mode="stretch_width")), active=[], sizing_mode="stretch_width"),
            title="Seafloor & source", collapsible=False, min_height=490, sizing_mode="stretch_width")
        shoreline_card = pn.Card(plot_pane(self.shore_plot), self.shore_caption,
            title="Shoreline animation", collapsible=False, min_height=410, sizing_mode="stretch_width")
        energy_card = pn.Card(self.energy_view, plot_pane(self.energy_plot), self.energy_caption,
            title="Energy transport", collapsible=False, min_height=460, sizing_mode="stretch_width")
        main = [
            pn.pane.HTML('<div class="lab-intro"><h1>Tsunami Lab</h1><p>Shape the seafloor. Set a wave in motion. Explore what reaches the coast.</p></div>',
                         stylesheets=[LAB_CSS], min_height=95, sizing_mode="stretch_width"),
            self.status, editor_card, self.metrics,
            pn.Card(self.timestamp, pn.Row(self.player, self.speed, min_height=140,
                    margin=(0, 0, 12, 0), sizing_mode="stretch_width"),
                    title="Synchronized playback", collapsible=False, min_height=240, sizing_mode="stretch_width"),
            shoreline_card, energy_card, self.summary,
            pn.Accordion(("Coastal gauge & energy accounting", pn.Column(plot_pane(self.gauge_plot),
                          plot_pane(self.transport_plot),
                          pn.pane.Markdown("Shoreward transport counts water passing the offshore gauge, including repeated crossings after reflection. It is not flooded-land volume."),
                          plot_pane(self.budget_plot),
                          sizing_mode="stretch_width")),
                ("Physics, definitions & course connections", numerics), active=[], sizing_mode="stretch_width"),
            self.save_results,
        ]
        # Keep all linked plots in one layout root; the template should
        # not add another card around each of the app's existing cards.
        sidebar_column = pn.Column(*sidebar, margin=0, min_width=280, sizing_mode="stretch_width")
        main_column = pn.Column(*main, margin=0, min_width=320, sizing_mode="stretch_width")
        return pn.template.FastListTemplate(title="Tsunami Lab · GPGN 436",
            sidebar=[sidebar_column], main=[main_column], main_layout=None,
            sidebar_width=420, header_background="#102f44", accent_base_color=TEAL,
            main_max_width="1400px")


def make_app():
    return TsunamiLab().view()


make_app().servable()

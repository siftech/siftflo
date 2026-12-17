"""The Flow component as Python sees it: generated from the JavaScript's props
by the build (``poetry run poe build``), so these skip without one."""

import importlib.util
import json

import pytest

dash = pytest.importorskip("dash")

import siftflo

if importlib.util.find_spec("siftflo._imports_") is None:
    pytest.skip(
        "siftflo isn't built here: npm ci, then poetry run poe build",
        allow_module_level=True,
    )

from siftflo import Flow, ProvenanceGraph

# The props the canvas reports, which callbacks read as Inputs.
EVENTS = {
    "clickedNode",
    "doubleClickedNode",
    "clickedEdge",
    "clickedPort",
    "clickedPane",
    "selectedNodes",
    "selectedEdges",
    "problems",
    "changedLevel",
    "clickedCallout",
    "movedCallout",
}


def test_flow_is_served_from_siftflo_s_bundle():
    assert Flow()._namespace == "siftflo"
    assert Flow._js_dist[0]["relative_package_path"] == "siftflo.min.js"
    assert siftflo._js_dist is Flow._js_dist


def test_flow_takes_the_graph_first():
    graph = ProvenanceGraph()
    graph.add_glyph("a", kind="value", at=(0, 0))
    graph.add_edge("a", "a")
    flow = Flow(
        graph,
        id="flow",
        measures={"ring": 1.5, "edge": 2.0},
        colorMode="dark",
        labels={"compact": "Kompakt"},
    )
    shown = flow.to_plotly_json()
    assert shown["namespace"] == "siftflo"
    assert shown["type"] == "Flow"
    assert shown["props"]["graph"] == graph.to_plotly_json()
    assert shown["props"]["labels"] == {"compact": "Kompakt"}


def test_a_flowgraph_encodes_as_dash_encodes_a_callback_s_value():
    """A callback may return a FlowGraph itself: Dash's encoder (plotly's)
    calls its to_plotly_json."""
    from plotly.io.json import to_json_plotly

    graph = ProvenanceGraph()
    graph.add_glyph("a", kind="value")
    assert json.loads(to_json_plotly(graph)) == graph.to_plotly_json()


def test_every_event_is_a_prop_callbacks_can_read():
    assert EVENTS <= set(Flow()._prop_names)


def test_the_graph_is_one_prop_now():
    names = set(Flow()._prop_names)
    assert {"graph", "labels"} <= names
    assert not {"nodes", "edges", "callouts", "preset", "vocabulary"} & names


def test_an_unknown_prop_is_refused():
    with pytest.raises(TypeError):
        Flow(nodez=[])

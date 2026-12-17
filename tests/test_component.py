"""The Flow component as Python sees it: generated from the JavaScript's props
by the build (``poetry run poe build``), so these skip without one."""

import importlib.util

import pytest

dash = pytest.importorskip("dash")

import siftflo

if importlib.util.find_spec("siftflo._imports_") is None:
    pytest.skip(
        "siftflo isn't built here: npm ci, then poetry run poe build",
        allow_module_level=True,
    )

from siftflo import Flow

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


def test_flow_takes_the_graph_and_its_vocabulary():
    flow = Flow(
        id="flow",
        preset="provenance",
        nodes=[{"id": "a", "kind": "value", "position": {"x": 0, "y": 0}}],
        edges=[{"source": "a", "target": "a"}],
        vocabulary={"ports": {"weighs": {"shape": "diamond"}}},
        measures={"ring": 1.5, "edge": 2.0},
        colorMode="dark",
    )
    shown = flow.to_plotly_json()
    assert shown["namespace"] == "siftflo"
    assert shown["type"] == "Flow"
    assert shown["props"]["preset"] == "provenance"
    assert shown["props"]["nodes"][0]["kind"] == "value"


def test_every_event_is_a_prop_callbacks_can_read():
    assert EVENTS <= set(Flow()._prop_names)


def test_an_unknown_prop_is_refused():
    with pytest.raises(TypeError):
        Flow(nodez=[])

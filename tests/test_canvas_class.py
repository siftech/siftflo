"""The public Flow class, made over the generated one: here over a stand-in,
so it's tested without a build (test_component.py tests the real one)."""

import pytest

from siftflo import ProvenanceGraph
from siftflo.canvas import graph_prop, public_flow


class Generated:
    """A stand-in for Dash's generated class: it keeps the props it's given."""

    _children_props = []

    def __init__(self, **props):
        self.props = props


def test_flow_takes_the_graph_first_and_sends_the_prop():
    Flow = public_flow(Generated)
    graph = ProvenanceGraph()
    graph.add_glyph("rate", kind="value")
    flow = Flow(graph, id="flow", colorMode="dark")
    assert flow.props["id"] == "flow"
    assert flow.props["colorMode"] == "dark"
    assert flow.props["graph"] == graph.to_plotly_json()


def test_flow_takes_a_dict_or_no_graph_at_all():
    Flow = public_flow(Generated)
    assert Flow({"nodes": []}, id="flow").props["graph"] == {"nodes": []}
    assert "graph" not in Flow(id="flow").props
    assert Flow(graph={"nodes": []}).props["graph"] == {"nodes": []}


def test_anything_else_as_the_graph_says_what_a_graph_is():
    with pytest.raises(TypeError, match="FlowGraph"):
        graph_prop(["not", "a", "graph"])


def test_the_class_is_siftflo_s_and_has_no_children_props():
    Flow = public_flow(Generated)
    assert Flow.__module__ == "siftflo"
    assert Flow._children_props == []
    assert issubclass(Flow, Generated)

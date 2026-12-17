"""Graphs built in Python: the classes' vocabularies, the builders' output
(the canvas's names), and check(), which reports what the canvas would."""

import json

import pytest

from siftflo import (
    PROVENANCE,
    WORKFLOW,
    FlowGraph,
    ProvenanceGraph,
    WorkflowGraph,
    badge,
    check_graph,
    edge_id,
    extend,
    row,
)


class RatesGraph(ProvenanceGraph):
    """An app's kinds over the provenance preset."""

    vocabulary = {
        "ports": {"weighs": {"shape": "diamond", "fill": "muted"}},
        "edges": {"cites": {"dash": "dotted", "takesColor": False}},
    }


class AuditGraph(RatesGraph):
    """A second level down: its kinds over RatesGraph's."""

    vocabulary = {"edges": {"cites": {"dash": "dashed"}, "alternative": None}}


# ------------------------------------------------------------------ classes


def test_the_preset_classes_carry_their_presets():
    assert WorkflowGraph.vocabulary == extend({}, WORKFLOW)
    assert ProvenanceGraph.vocabulary == extend({}, PROVENANCE)
    # The base knows the default kinds alone.
    assert set(FlowGraph.vocabulary) == {
        "nodes",
        "ports",
        "edges",
        "callouts",
        "statuses",
        "marks",
    }
    assert all(kinds == {"default": {}} for kinds in FlowGraph.vocabulary.values())


def test_a_subclass_s_kinds_merge_over_its_parent_s_down_the_chain():
    assert RatesGraph.vocabulary["ports"]["weighs"] == {
        "shape": "diamond",
        "fill": "muted",
    }
    assert RatesGraph.vocabulary["nodes"] == ProvenanceGraph.vocabulary["nodes"]
    # A field changed, the rest kept; a kind set to None removed.
    assert AuditGraph.vocabulary["edges"]["cites"] == {
        "dash": "dashed",
        "takesColor": False,
    }
    assert "alternative" not in AuditGraph.vocabulary["edges"]
    assert "alternative" in RatesGraph.vocabulary["edges"]


def test_an_instance_s_vocabulary_merges_over_its_class_s_and_changes_no_other():
    graph = ProvenanceGraph(vocabulary={"ports": {"hints": {"shape": "square"}}})
    assert graph.vocabulary["ports"]["hints"] == {"shape": "square"}
    assert "hints" not in ProvenanceGraph.vocabulary["ports"]
    assert "hints" not in ProvenanceGraph().vocabulary["ports"]


# ------------------------------------------------------------------ builders


def test_builders_write_the_canvas_s_names_and_return_ids():
    graph = ProvenanceGraph()
    rate = graph.add_glyph(
        "rate",
        kind="value",
        title="energy rate",
        at=(60, 80),
        value="0.142 USD/kWh",
        label_position="right",
        data={"record": 7},
    )
    card = graph.add_card(
        "payback",
        kind="claim",
        title="Payback ≤ 10 yr",
        at={"x": 240, "y": 50},
        inputs=[row("supports", "the rate", kind="supports")],
        badge=badge(3, title="three appraisals"),
    )
    edge = graph.add_edge(
        rate,
        card,
        target_port="supports",
        color=("#4bb294", "#7e7eff"),
    )
    assert (rate, card) == ("rate", "payback")
    assert edge == "rate:out->payback:supports"
    assert graph.nodes[0] == {
        "id": "rate",
        "kind": "value",
        "position": {"x": 60, "y": 80},
        "title": "energy rate",
        "data": {"record": 7},
        "value": "0.142 USD/kWh",
        "labelPosition": "right",
    }
    assert graph.nodes[1]["inputs"] == [
        {"id": "supports", "value": "the rate", "kind": "supports"},
    ]
    assert graph.nodes[1]["badge"] == {"text": 3, "title": "three appraisals"}
    assert graph.edges[0] == {
        "id": "rate:out->payback:supports",
        "source": "rate",
        "target": "payback",
        "targetPort": "supports",
        "color": ["#4bb294", "#7e7eff"],
    }
    assert graph.check() == []


def test_a_kind_of_another_shape_is_refused_by_the_wrong_builder():
    graph = ProvenanceGraph()
    with pytest.raises(ValueError, match="kind 'value' is a glyph"):
        graph.add_card("rate", kind="value")
    # ...unless the shape is overridden on purpose.
    graph.add_card("rate", kind="value", shape="card")
    assert graph.nodes[0]["shape"] == "card"


def test_without_a_kind_the_builder_s_shape_is_written_down():
    graph = FlowGraph()
    graph.add_glyph("dot")
    graph.add_card("box")
    graph.add_container("group", width=400, height=200)
    shapes = [node.get("shape") for node in graph.nodes]
    assert shapes == ["glyph", None, "container"]  # a card is the default


def test_callouts_anchor_to_nodes_ports_and_edges():
    graph = ProvenanceGraph()
    graph.add_glyph("rate", kind="value")
    graph.add_card("claim", kind="claim", inputs=[row("supports", kind="supports")])
    link = graph.add_edge("rate", "claim", target_port="supports")
    graph.add_callout("a", "on a node", on="rate")
    graph.add_callout("b", "on a port", on=("claim", "supports"), kind="agent")
    graph.add_callout("c", "on an edge", on=link, offset=(-20, 30))
    anchors = [callout["anchor"] for callout in graph.callouts]
    assert anchors == [
        {"node": "rate"},
        {"node": "claim", "port": "supports"},
        {"edge": link},
    ]
    assert graph.callouts[2]["offset"] == {"x": -20, "y": 30}
    assert graph.check() == []


def test_extra_fields_pass_through_as_the_canvas_names_them():
    graph = WorkflowGraph()
    graph.add_card("task", kind="task", icon="spark", border="dashed")
    assert graph.nodes[0]["icon"] == "spark"
    assert graph.nodes[0]["border"] == "dashed"


def test_edge_ids_match_the_canvas_s():
    assert edge_id("a", "b") == "a:out->b:in"
    assert edge_id("a", "b", "x", "y") == "a:x->b:y"


# ------------------------------------------------------------- the prop


def test_the_graph_prop_is_json_and_a_copy():
    graph = ProvenanceGraph()
    graph.add_glyph("rate", kind="value", data={"record": 7})
    value = graph.to_plotly_json()
    assert set(value) == {"nodes", "edges", "callouts", "vocabulary"}
    json.dumps(value)  # all plain data
    value["nodes"][0]["data"]["record"] = 8
    assert graph.nodes[0]["data"] == {"record": 7}


def test_from_dict_reads_the_prop_back():
    graph = RatesGraph()
    graph.add_glyph("rate", kind="value")
    again = RatesGraph.from_dict(graph.to_plotly_json())
    assert again.to_plotly_json() == graph.to_plotly_json()
    again.add_glyph("rate2", kind="value")
    assert len(graph.nodes) == 1
    # A hand-written dict may name a preset instead of carrying its kinds.
    named = FlowGraph.from_dict({"preset": "provenance", "nodes": []})
    assert named.vocabulary == ProvenanceGraph.vocabulary


# ------------------------------------------------------------------ check


def test_check_reports_what_the_canvas_would_in_its_words():
    graph = ProvenanceGraph()
    graph.add_glyph("rate", kind="value")
    graph.add_card("claim", kind="claim", inputs=[row("supports", kind="nonesuch")])
    graph.add_glyph("rate", kind="value")  # a duplicate
    graph.add_glyph("odd", kind="wobbly")
    graph.add_glyph("child", kind="value", parent="rate")  # not a container
    graph.add_edge("rate", "claim", target_port="nowhere")
    graph.add_edge("ghost", "claim")
    graph.add_edge("rate", "claim", kind="wiggly")
    graph.add_edge("rate", "claim", kind="supports", id="rate:out->claim:in")
    graph.add_callout("note", "about nothing", on="nobody")
    graph.add_callout("tip", "about the rate", on="rate", kind="gossip")
    assert graph.check() == [
        {
            "problem": "unknown kind",
            "section": "ports",
            "kind": "nonesuch",
            "node": "claim",
            "port": "supports",
            "detail": 'no ports kind named "nonesuch"; drew the default',
        },
        {
            "problem": "duplicate node",
            "node": "rate",
            "detail": "a second node with this id was left out",
        },
        {
            "problem": "unknown kind",
            "section": "nodes",
            "kind": "wobbly",
            "node": "odd",
            "detail": 'no nodes kind named "wobbly"; drew the default',
        },
        {
            "problem": "missing parent",
            "node": "child",
            "parent": "rate",
            "detail": 'no container "rate"; drawn on its own',
        },
        {
            "problem": "missing port",
            "edge": "rate:out->claim:nowhere",
            "end": "target",
            "node": "claim",
            "port": "nowhere",
            "detail": (
                'node "claim" has no port "nowhere" as an input; '
                "the edge was left out"
            ),
        },
        {
            "problem": "missing port",
            "edge": "ghost:out->claim:in",
            "end": "source",
            "node": "ghost",
            "port": "out",
            "detail": 'no node "ghost"; the edge was left out',
        },
        {
            "problem": "unknown kind",
            "section": "edges",
            "kind": "wiggly",
            "edge": "rate:out->claim:in",
            "detail": 'no edges kind named "wiggly"; drew the default',
        },
        {
            "problem": "duplicate edge",
            "edge": "rate:out->claim:in",
            "detail": "a second edge with this id was left out",
        },
        {
            "problem": "callout without an anchor",
            "callout": "note",
            "detail": "its anchor names no node or edge drawn; left out",
        },
        {
            "problem": "unknown kind",
            "section": "callouts",
            "kind": "gossip",
            "callout": "tip",
            "detail": 'no callouts kind named "gossip"; drew the default',
        },
    ]


def test_check_graph_reads_a_hand_written_prop_and_an_unknown_preset():
    problems = check_graph({"preset": "nonesuch", "nodes": [{"title": "no id"}]})
    assert [problem["problem"] for problem in problems] == [
        "unknown preset",
        "node without an id",
    ]


def test_a_container_s_border_ports_face_both_ways():
    graph = WorkflowGraph()
    graph.add_container("group", inputs=[row("question")], outputs=[row("answer")])
    graph.add_card("inside", kind="task", parent="group", at=(20, 40))
    graph.add_glyph("outside", kind="value")
    graph.add_edge("outside", "group", target_port="question")  # in from outside
    graph.add_edge("group", "inside", source_port="question")  # on from inside
    graph.add_edge("inside", "group", target_port="answer")  # out from inside
    graph.add_edge("group", "outside", source_port="answer")  # on to outside
    assert graph.check() == []


def test_muted_and_class_names_are_written_as_the_canvas_names_them():
    graph = ProvenanceGraph()
    graph.add_glyph("rate", kind="value", muted=True, class_name="app-rate")
    graph.add_card("claim", kind="claim", muted=False)
    graph.add_container("group", kind="group", muted=True)
    link = graph.add_edge("rate", "claim", muted=True, class_name="app-link")
    assert graph.nodes[0]["muted"] is True
    assert graph.nodes[0]["className"] == "app-rate"
    assert graph.nodes[1]["muted"] is False
    assert graph.nodes[2]["muted"] is True
    edge = graph.edges[0]
    assert (edge["id"], edge["muted"], edge["className"]) == (link, True, "app-link")
    assert graph.check() == []

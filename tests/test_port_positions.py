"""0.14.0, in Python: where edges meet every kind of node (proposal 21),
so an app can lay its nodes out level with what they're tied to. The
browser test holds the canvas to the same
(tests/browser/test_callouts_and_ports_in_browser.py); these pin down the
rules each shape follows."""

import pytest

from siftflo import WorkflowGraph, row
from siftflo.geometry import GEOMETRY, stack_layers

ROW = GEOMETRY["card"]["row"]


def card_graph(**options):
    graph = WorkflowGraph()
    graph.add_card(
        "card",
        kind="task",
        title="Find hotels",
        at=(0, 0),
        inputs=[row("query", "Lisbon"), row("limit", "10")],
        outputs=[row("result")],
        **options,
    )
    return graph


def test_every_node_has_in_and_out():
    graph = card_graph()
    graph.add_glyph("dot", kind="value", title="value", at=(300, 0))
    graph.add_container("box", kind="group", title="A group", at=(0, 300))
    for node in ("card", "dot", "box"):
        ports = graph.port_positions(node)
        assert {"in", "out"} <= set(ports), node


def test_a_full_card_meets_its_rows_level_with_each_row():
    graph = card_graph()
    width, _ = graph.node_size("card")
    ports = graph.port_positions("card")
    # Inputs down the left side, outputs down the right.
    assert ports["query"][0] == ports["limit"][0] == ports["in"][0]
    assert ports["result"][0] == ports["out"][0]
    assert ports["query"][0] < 5 and ports["result"][0] > width - 5
    # One row apart, below the title, the outputs below the inputs.
    assert ports["limit"][1] - ports["query"][1] == ROW
    assert ports["in"][1] < ports["query"][1] < ports["limit"][1]
    assert ports["result"][1] > ports["limit"][1] + ROW / 2
    # "in" and "out" at the title's middle, level with each other.
    assert ports["in"][1] == ports["out"][1]


def test_a_description_moves_the_rows_down_and_not_the_title_ports():
    plain = card_graph().port_positions("card")
    described = card_graph(
        description="What it's for, at some length.",
    ).port_positions("card")
    assert described["in"] == plain["in"]
    assert described["query"][1] > plain["query"][1]


def test_a_compact_card_meets_everything_at_its_title():
    graph = card_graph(level="compact")
    width, height = graph.node_size("card")
    ports = graph.port_positions("card")
    lefts = {ports[port] for port in ("in", "query", "limit")}
    rights = {ports[port] for port in ("out", "result")}
    assert len(lefts) == 1 and len(rights) == 1
    (left,), (right,) = lefts, rights
    assert left[1] == right[1] == pytest.approx(height / 2, abs=1)
    assert right[0] > width - 5


def test_level_asks_how_it_would_be_drawn():
    graph = card_graph()
    assert graph.port_positions("card", level="compact") == (
        card_graph(level="compact").port_positions("card")
    )
    assert graph.port_positions("card") == graph.port_positions(
        "card",
        level="full",
    )


@pytest.mark.parametrize("stack", [None, 3])
def test_a_glyph_meets_everything_at_its_sides_middle(stack):
    graph = WorkflowGraph()
    options = {"stack": stack} if stack else {}
    graph.add_glyph("docs", kind="document", title="docs", at=(0, 0), **options)
    ports = graph.port_positions("docs")
    assert ports["in"][1] == ports["out"][1]
    assert ports["out"][0] > ports["in"][0]
    # A stack's layers lie behind it, to the left: edges meet its front.
    reach = stack_layers(stack) * GEOMETRY["glyph"]["stackStep"]
    assert ports["in"][0] == reach


def test_a_card_drawn_as_a_glyph_meets_everything_at_its_middle():
    ports = card_graph().port_positions("card", level="glyph")
    assert len({ports[port] for port in ("in", "query", "limit")}) == 1
    assert len({ports[port] for port in ("out", "result")}) == 1


def test_a_containers_in_and_out_are_at_its_header():
    graph = WorkflowGraph()
    graph.add_container(
        "box",
        kind="group",
        title="A group",
        at=(0, 0),
        width=300,
        height=200,
        inputs=[row("first")],
    )
    ports = graph.port_positions("box")
    assert ports["in"][1] == ports["out"][1]
    assert ports["in"][1] < ports["first"][1]
    assert ports["out"][0] > 290


def test_a_collapsed_container_meets_everything_at_its_title():
    graph = WorkflowGraph()
    graph.add_container(
        "box",
        kind="group",
        title="A group",
        at=(0, 0),
        inputs=[row("first")],
        outputs=[row("last")],
        level="compact",
    )
    ports = graph.port_positions("box")
    assert ports["in"] == ports["first"]
    assert ports["out"] == ports["last"]

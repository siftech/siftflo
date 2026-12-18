"""0.12.0, in Python: a container's border ports where the canvas draws
them (port_positions), run down from the header (the default) or spread
evenly along each side. A browser test holds the canvas to the same
(tests/browser/test_port_spacing_in_browser.py)."""

import pytest

from siftflo import WorkflowGraph, row
from siftflo.geometry import GEOMETRY

CONTAINER = GEOMETRY["container"]


class Tasks(WorkflowGraph):
    vocabulary = {
        "nodes": {
            "task": {"shape": "container", "family": "doing", "portSpacing": "even"},
        },
    }


def border_ports(graph, node):
    """A container's border ports alone: port_positions also gives its
    hidden "in" and "out" (since 0.14.0), unless a row is named so."""
    found = graph.node(node)
    rows = {
        port["id"]
        for port in (found.get("inputs") or []) + (found.get("outputs") or [])
    }
    return {
        port: point
        for port, point in graph.port_positions(node).items()
        if port in rows
    }


def test_top_runs_down_from_the_header_portstep_apart():
    graph = WorkflowGraph()
    graph.add_container(
        "box",
        kind="group",
        width=300,
        height=400,
        inputs=[row("a"), row("b")],
        outputs=[row("c")],
    )
    top = graph.header_height("box") + CONTAINER["portsBelow"]
    assert border_ports(graph, "box") == {
        "a": (1, top),
        "b": (1, top + CONTAINER["portStep"]),
        "c": (299, top),  # outputs on the right border
    }


def test_even_spreads_each_side_along_the_body():
    graph = Tasks()
    graph.add_container(
        "task",
        kind="task",
        width=420,
        height=420,
        inputs=[row(f"in{index}") for index in range(5)],
        outputs=[row("out")],
    )
    header = graph.header_height("task")
    body = 420 - 1 - header  # the bottom border isn't body
    positions = border_ports(graph, "task")
    for index in range(5):
        assert positions[f"in{index}"] == (
            1,
            pytest.approx(header + (index + 0.5) / 5 * body),
        )
    # One port alone sits at the middle of its side.
    assert positions["out"] == (419, pytest.approx(header + body / 2))


def test_even_ports_are_never_closer_than_portstep():
    graph = Tasks()
    graph.add_container(
        "short",
        kind="task",
        height=60,
        inputs=[row(f"in{index}") for index in range(4)],
    )
    ys = [y for _, y in border_ports(graph, "short").values()]
    gaps = [later - earlier for earlier, later in zip(ys, ys[1:], strict=False)]
    assert min(gaps) >= CONTAINER["portStep"]
    assert graph.node_size("short")[1] == graph.container_min_height("short")


def test_a_node_s_own_spacing_wins_over_its_kind_s():
    graph = Tasks()
    graph.add_container("task", kind="task", port_spacing="top", inputs=[row("a")])
    top = graph.header_height("task") + CONTAINER["portsBelow"]
    assert graph.port_positions("task")["a"][1] == top
    assert graph.node("task")["portSpacing"] == "top"


def test_check_reports_an_unknown_spacing():
    graph = WorkflowGraph()
    graph.add_container("odd", kind="group", port_spacing="sideways")
    assert graph.check() == [
        {
            "problem": "unknown choice",
            "node": "odd",
            "field": "portSpacing",
            "value": "sideways",
            "detail": 'portSpacing is one of top, even, not "sideways"; drawn as if unset',
        },
    ]
    # Drawn as if unset: from the top.
    assert border_ports(graph, "odd") == {}


def test_a_kind_s_unknown_spacing_is_reported_for_the_kind():
    class Odd(WorkflowGraph):
        vocabulary = {"nodes": {"box": {"shape": "container", "portSpacing": "wavy"}}}

    graph = Odd()
    graph.add_container("one", kind="box")
    problems = graph.check()
    assert [(problem["kind"], problem["field"]) for problem in problems] == [
        ("box", "portSpacing"),
    ]

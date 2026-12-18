"""0.11.0, in Python: a rule under a description followed by rows (or a
container's border ports), and a container never shorter than its header
and ports need (container_min_height), as the canvas draws them. A browser
test holds the canvas to the same (tests/browser/test_rules_and_headers_in_browser.py).
"""

from siftflo import WorkflowGraph, row
from siftflo.geometry import GEOMETRY

CARD = GEOMETRY["card"]
CONTAINER = GEOMETRY["container"]
RULE = CARD["dividerAbove"] + CARD["dividerLine"] + CARD["dividerBelow"]
LINE = CARD["description"]["line"]


def test_a_description_over_rows_gets_a_rule_not_a_gap():
    graph = WorkflowGraph()
    graph.add_card("rows", kind="task", inputs=[row("q")])
    graph.add_card("ruled", kind="task", inputs=[row("q")], description="Finds it.")
    graph.add_card("bare", kind="task")
    graph.add_card("alone", kind="task", description="Finds it.")
    assert graph.node_size("ruled")[1] == graph.node_size("rows")[1] + LINE + RULE
    # No rows below: a gap, no rule.
    assert graph.node_size("alone")[1] == (
        graph.node_size("bare")[1] + LINE + CARD["description"]["below"]
    )


def test_a_container_s_header_is_ruled_when_border_ports_follow():
    graph = WorkflowGraph()
    graph.add_container(
        "ports", kind="group", description="Weighs it.", inputs=[row("a")]
    )
    graph.add_container("none", kind="group", description="Weighs it.")
    assert graph.header_height("ports") - graph.header_height("none") == (
        RULE - CARD["description"]["below"]
    )


def test_a_container_is_at_least_as_tall_as_its_ports_need():
    graph = WorkflowGraph()
    inputs = [row(f"in{index}") for index in range(5)]
    graph.add_container("short", kind="group", height=120, inputs=inputs)
    graph.add_container("roomy", kind="group", height=400, inputs=inputs)
    graph.add_container("bare", kind="group", height=60)
    need = (
        graph.header_height("short")
        + CONTAINER["portsBelow"]
        + 4 * CONTAINER["portStep"]
        + CONTAINER["portsEnd"]
    )
    assert graph.container_min_height("short") == need
    assert graph.node_size("short")[1] == need  # given less, drawn this tall
    assert graph.node_size("roomy")[1] == 400  # given more, as given
    # No ports: the header alone.
    assert graph.container_min_height("bare") == graph.header_height("bare")


def test_the_busier_side_decides():
    graph = WorkflowGraph()
    graph.add_container(
        "lopsided",
        kind="group",
        height=10,
        inputs=[row("a")],
        outputs=[row(name) for name in "bcd"],
    )
    assert graph.container_min_height("lopsided") == (
        graph.header_height("lopsided")
        + CONTAINER["portsBelow"]
        + 2 * CONTAINER["portStep"]
        + CONTAINER["portsEnd"]
    )


def test_reflow_counts_the_height_a_container_is_drawn():
    graph = WorkflowGraph()
    inputs = [row(f"in{index}") for index in range(6)]
    graph.add_container("short", kind="group", at=(0, 0), height=80, inputs=inputs)
    graph.add_card("below", kind="task", at=(0, 300))
    # Laid out as drawn: the container reaches its ports' room, past 80.
    assert graph.node_size("short")[1] > 80

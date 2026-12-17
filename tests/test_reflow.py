"""Reflow in Python (siftflo.reflow): a collapsed container's space closed
along the flow, everything beyond moving together, never into a node that
stayed; positions depending only on the levels in force. A browser test
holds the canvas to the same positions (tests/browser/test_reflow.py)."""

import random

import pytest

from siftflo import WorkflowGraph
from siftflo.reflow import FALLBACK_GAP, default_gap, node_room, top_level


def layered():
    """Two Tasks in a left-to-right flow, a wide card below the first."""
    graph = WorkflowGraph()
    graph.add_glyph("ask", kind="value", title="question", at=(60, 150))
    graph.add_container(
        "t1", kind="group", title="Task 1", at=(160, 40), width=380, height=230
    )
    graph.add_card("s1", kind="task", title="Search", at=(30, 60), parent="t1")
    graph.add_card("wide", kind="task", title="Wide", at=(160, 340), width=300)
    graph.add_container(
        "t2", kind="group", title="Task 2", at=(620, 40), width=360, height=200
    )
    graph.add_card("mid", kind="task", title="Beside, below", at=(620, 330))
    graph.add_glyph("answer", kind="value", title="answer", at=(1100, 140))
    return graph


def test_nothing_moves_with_every_container_expanded():
    graph = layered()
    assert graph.reflowed() == {}
    assert graph.reflowed({"t1": "full", "t2": "full"}) == {}
    assert graph.reflowed({"t1": "compact"}, flow="none") == {}


def test_what_lies_beyond_moves_together_as_far_as_it_can():
    graph = layered()
    gap = default_gap(graph.nodes, graph.vocabulary)
    # The question's label (to 125: it's wider than its glyph) to t1 (160).
    assert gap == 35
    moved = graph.reflowed({"t1": "compact"})
    # Everything beyond t1's far edge moves, by one amount; the wide card
    # below (to 460) stops it short of the room t1 gave up (160).
    assert set(moved) == {"t2", "mid", "answer"}
    shift = moved["t2"]["x"] - 620
    assert shift == pytest.approx(460 + gap - 620)
    assert moved["mid"]["x"] - 620 == pytest.approx(shift)
    assert moved["answer"]["x"] - 1100 == pytest.approx(shift)
    assert all(
        moved[key]["y"] == node["position"]["y"]
        for key in moved
        for node in graph.nodes
        if node["id"] == key
    )
    # Children stay where their container put them (they move with it).
    assert "s1" not in moved


def test_a_smaller_gap_closes_more_and_never_more_than_was_freed():
    graph = layered()
    tight = graph.reflowed({"t1": "compact"}, gap=10)
    assert tight["t2"]["x"] == pytest.approx(470)  # the wide card's end, plus 10
    graph = WorkflowGraph()
    graph.add_container("t", kind="group", at=(0, 0), width=400, height=100)
    graph.add_card("next", kind="task", at=(440, 0))
    # Nothing else in the way: it closes exactly the room freed (400 - 220).
    assert graph.reflowed({"t": "compact"}, gap=0)["next"]["x"] == pytest.approx(260)


def test_positions_depend_only_on_the_levels_in_force():
    graph = layered()
    both = graph.reflowed({"t1": "compact", "t2": "compact"})
    assert graph.reflowed({"t2": "compact", "t1": "compact"}) == both
    # The app's own level counts as collapsed, as a person's does.
    graph = layered()
    for node in graph._nodes:
        if node["id"] == "t1":
            node["level"] = "compact"
    assert graph.reflowed() == layered().reflowed({"t1": "compact"})
    # ...and a person's choice wins over it.
    assert graph.reflowed({"t1": "full"}) == {}


def test_down_flows_move_what_lies_below():
    graph = WorkflowGraph()
    graph.add_container("t", kind="group", at=(0, 0), width=300, height=300)
    graph.add_card("under", kind="task", at=(0, 360))
    graph.add_card("beside", kind="task", at=(400, 60))
    moved = graph.reflowed({"t": "compact"}, flow="down")
    assert set(moved) == {"under"}
    assert moved["under"]["y"] == pytest.approx(36 + 60)  # its own gap kept
    with pytest.raises(ValueError, match="a flow is one of"):
        graph.reflowed({"t": "compact"}, flow="sideways")


def test_a_glyph_s_label_is_part_of_its_room():
    graph = WorkflowGraph()
    graph.add_glyph("g", kind="value", title="a label", value="1", at=(100, 100))
    left, top, width, height = node_room(graph.node("g"), graph.vocabulary)
    assert width == 130  # the label is wider than the glyph
    assert top + height > 100 + 13 + 2 + 2 * 14 - 1  # and below it


def test_the_gap_falls_back_when_nothing_neighbors_anything():
    graph = WorkflowGraph()
    graph.add_card("alone", kind="task")
    assert default_gap(graph.nodes, graph.vocabulary) == FALLBACK_GAP


def test_a_child_of_something_not_a_container_is_on_its_own():
    graph = WorkflowGraph()
    graph.add_card("card", kind="task")
    graph.add_card("child", kind="task", parent="card")
    assert [node["id"] for node in top_level(graph.nodes, graph.vocabulary)] == [
        "card",
        "child",
    ]


def overlaps(first, second):
    return (
        first[0] < second[0] + second[2] - 0.5
        and second[0] < first[0] + first[2] - 0.5
        and first[1] < second[1] + second[3] - 0.5
        and second[1] < first[1] + first[3] - 0.5
    )


@pytest.mark.parametrize("seed", range(40))
def test_reflow_never_lands_a_node_on_another(seed):
    """Random column layouts, random containers collapsed: no two rooms
    overlap afterward, whatever the order of collapsing."""
    chance = random.Random(seed)
    graph = WorkflowGraph()
    x = 0
    containers = []
    for column in range(chance.randint(3, 6)):
        width = chance.choice([220, 260, 300, 380, 420])
        y = 0
        for place in range(chance.randint(1, 3)):
            name = f"n{column}-{place}"
            if chance.random() < 0.45:
                height = chance.choice([140, 200, 260])
                graph.add_container(
                    name, kind="group", at=(x, y), width=width, height=height
                )
                containers.append(name)
            else:
                height = 46
                graph.add_card(
                    name, kind="task", at=(x, y), width=chance.choice([220, width])
                )
            y += height + chance.choice([30, 60, 90])
        x += width + chance.choice([40, 60, 100])
    collapsed = [name for name in containers if chance.random() < 0.6]
    levels = {name: chance.choice(["compact", "glyph"]) for name in collapsed}
    moved = graph.reflowed(levels)
    shuffled = dict(chance.sample(sorted(levels.items()), len(levels)))
    assert graph.reflowed(shuffled) == moved
    rooms = []
    for node in graph.nodes:
        placed = dict(node, position=moved.get(node["id"], node["position"]))
        level = levels.get(node["id"])
        rooms.append(node_room(placed, graph.vocabulary, level=level))
    for index, first in enumerate(rooms):
        for second in rooms[index + 1 :]:
            assert not overlaps(first, second), (seed, first, second)

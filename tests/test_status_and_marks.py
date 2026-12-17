"""A node's status and marks, in Python: the vocabulary's sections, the
builders' fields, check() reporting what the canvas would, and the chips'
room in a reflow. A browser test holds the canvas to the same
(tests/browser/test_status_and_marks_in_browser.py)."""

from siftflo import ProvenanceGraph, WorkflowGraph, row
from siftflo.geometry import GEOMETRY
from siftflo.reflow import node_room


class AuditGraph(WorkflowGraph):
    """An app's marks, and a status given a color of its own."""

    vocabulary = {
        "marks": {
            "new": {"label": "new"},
            "proposed": {"label": "proposed", "outline": "#7a5cc7", "dash": "dashed"},
            "removed": {"label": "removed", "strike": True},
        },
        "statuses": {"failed": {"accent": "#c3362b"}},
    }


def test_the_workflow_preset_has_six_statuses_in_ink():
    statuses = WorkflowGraph.vocabulary["statuses"]
    assert set(statuses) == {
        "default",
        "pending",
        "running",
        "done",
        "failed",
        "blocked",
        "skipped",
    }
    # Ink: no status is given a color, since a card's border may be one.
    assert not any("accent" in spec for spec in statuses.values())
    assert ProvenanceGraph.vocabulary["statuses"] == {"default": {}}
    assert WorkflowGraph.vocabulary["marks"] == {"default": {}}


def test_an_app_s_accent_merges_over_the_preset_s_status():
    assert AuditGraph.vocabulary["statuses"]["failed"] == {
        "label": "failed",
        "accent": "#c3362b",
    }


def test_builders_write_status_progress_and_marks():
    graph = AuditGraph()
    graph.add_card(
        "search",
        kind="task",
        inputs=[row("query")],
        status="running",
        progress=0.4,
        marks=["proposed", "new"],
    )
    graph.add_glyph("value", kind="value", status="done", marks=["new"])
    graph.add_container("task", kind="group", status="pending", progress=0.0)
    graph.add_edge("value", "search", marks=["removed"])
    search = graph.node("search")
    assert (search["status"], search["progress"], search["marks"]) == (
        "running",
        0.4,
        ["proposed", "new"],
    )
    assert graph.node("value")["marks"] == ["new"]
    assert graph.node("task")["progress"] == 0.0  # zero is a progress, kept
    assert graph.edges[0]["marks"] == ["removed"]
    assert "marks" not in graph.node("task")  # none given, none written
    assert graph.check() == []


def test_check_reports_unknown_statuses_and_marks_as_the_canvas_does():
    graph = AuditGraph()
    graph.add_card("odd", kind="task", status="sleeping", marks=["shiny", "new"])
    graph.add_card("next", kind="task")
    graph.add_edge("odd", "next", marks=["glowing"])
    assert graph.check() == [
        {
            "problem": "unknown kind",
            "section": "statuses",
            "kind": "sleeping",
            "node": "odd",
            "detail": 'no statuses kind named "sleeping"; drew the default',
        },
        {
            "problem": "unknown kind",
            "section": "marks",
            "kind": "shiny",
            "node": "odd",
            "detail": 'no marks kind named "shiny"; left out',
        },
        {
            "problem": "unknown kind",
            "section": "marks",
            "kind": "glowing",
            "edge": "odd:out->next:in",
            "detail": 'no marks kind named "glowing"; left out',
        },
    ]


def test_a_marked_node_s_room_includes_its_chips_above_it():
    graph = AuditGraph()
    graph.add_card("plain", kind="task", at=(0, 100))
    graph.add_card("marked", kind="task", at=(0, 100), marks=["new"])
    graph.add_card("unknown", kind="task", at=(0, 100), marks=["shiny"])
    plain = node_room(graph.node("plain"), graph.vocabulary)
    marked = node_room(graph.node("marked"), graph.vocabulary)
    above = GEOMETRY["chips"]["height"] + GEOMETRY["chips"]["gap"]
    assert marked == (plain[0], plain[1] - above, plain[2], plain[3] + above)
    # An unknown mark draws no chip, so it takes no room.
    assert node_room(graph.node("unknown"), graph.vocabulary) == plain

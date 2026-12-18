"""0.13.0: toggle marks (a mark whose spec says `toggle`, such as
"pinned"), a person's to set on the canvas: offered on every node, in title
row slots kept whether on or off, so pinning never changes a card's size;
drawn in the legend as their icon."""

from siftflo import WorkflowGraph, row
from siftflo.geometry import GEOMETRY, toggle_marks

PINNED = {"label": "Pinned", "offer": "Pin", "icon": "pin", "toggle": True}
LONG = "Weigh each independent report against the official account of the shelling"


def pinning(**more):
    return WorkflowGraph(
        vocabulary={"marks": {"new": {"label": "new"}, "pinned": PINNED, **more}},
    )


def test_the_toggle_marks_are_the_vocabulary_s_in_order():
    graph = pinning(starred={"label": "Starred", "toggle": True})
    assert toggle_marks(graph.vocabulary) == ["pinned", "starred"]
    assert toggle_marks(WorkflowGraph().vocabulary) == []


def test_a_wrapped_title_gives_each_toggle_its_slot():
    plain, pinned = WorkflowGraph(), pinning()
    title = "Weigh each independent report against the official account"
    for graph in (plain, pinned):
        graph.add_card("claim", kind="task", title=title, title_lines=4)
    before = plain.node_text("claim")["title"]
    after = pinned.node_text("claim")["title"]
    # The same words, on lines narrower by the slot (14 px and a gap):
    # here, the slot moves a word down.
    assert " ".join(before) == " ".join(after) == title
    assert before == [
        "Weigh each independent",
        "report against the official",
        "account",
    ]
    assert after == [
        "Weigh each",
        "independent report",
        "against the official",
        "account",
    ]
    assert GEOMETRY["card"]["titleRow"]["toggle"] == 14


def test_pinning_never_changes_a_size():
    graph = pinning()
    graph.add_card("off", kind="task", title=LONG, title_lines=4, inputs=[row("a")])
    graph.add_card(
        "on",
        kind="task",
        title=LONG,
        title_lines=4,
        inputs=[row("a")],
        marks=["pinned"],
    )
    graph.add_container("box", kind="group", title=LONG, title_lines=3, width=300)
    graph.add_container(
        "pinned box",
        kind="group",
        title=LONG,
        title_lines=3,
        width=300,
        marks=["pinned"],
    )
    assert graph.node_size("on") == graph.node_size("off")
    assert graph.node_text("on") == graph.node_text("off")
    assert graph.header_height("pinned box") == graph.header_height("box")


def test_a_toggle_mark_is_a_known_mark():
    graph = pinning()
    graph.add_card("a", kind="task", marks=["pinned", "new"])
    graph.add_glyph("b", kind="value", marks=["pinned"])
    assert graph.check() == []


def test_the_legend_draws_a_toggle_mark_as_its_icon_filled():
    graph = pinning()
    graph.add_card("a", kind="task", marks=["pinned", "new"])
    entries = {entry["name"]: entry for entry in graph.legend(color="#123")}
    assert entries["pinned"]["word"] == "Pinned"
    assert 'fill="#123"' in entries["pinned"]["svg"]
    assert "<text" not in entries["pinned"]["svg"]  # an icon, not a chip
    assert "<text" in entries["new"]["svg"]

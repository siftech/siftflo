"""Nodes' sizes in Python (siftflo.geometry): the measures the canvas reads,
worked out for every shape and level. A browser test holds them to what's
drawn (tests/browser/test_sizes_and_labels.py)."""

import json
import re
from pathlib import Path

import pytest

from siftflo import FlowGraph, ProvenanceGraph, WorkflowGraph, label_box, node_size, row
from siftflo.geometry import GEOMETRY, glyph_extent, stack_layers

ROOT = Path(__file__).resolve().parents[1]
CARD = GEOMETRY["card"]
TITLE_ROW = CARD["title"] + CARD["titleGap"]  # the title row and the gap below it
DIVIDER = CARD["dividerAbove"] + CARD["dividerLine"] + CARD["dividerBelow"]
# A one-line note: notes take the lines they wrap to (0.8.0), not their most.
NOTE_LINE = CARD["notePad"] + CARD["noteLine"]


def test_a_card_is_its_title_rows_divider_note_and_borders():
    graph = ProvenanceGraph()
    graph.add_card("plain", kind="claim")
    graph.add_card(
        "full",
        kind="claim",
        inputs=[row("a"), row("b")],
        outputs=[row("c")],
        note="One line.",
        color="#43a062",
    )
    graph.add_card("outputs", kind="activity", outputs=[row("x")], border="dashed")
    graph.add_card("wide", kind="claim", width=300)
    solid, dashed, colored = (
        CARD["border"][name] for name in ("solid", "dashed", "colored")
    )
    assert graph.node_size("plain") == (220, 2 * solid + TITLE_ROW + CARD["bottom"])
    assert graph.node_size("full") == (
        220,
        2 * colored
        + TITLE_ROW
        + 3 * CARD["row"]
        + DIVIDER
        + NOTE_LINE
        + CARD["bottom"],
    )
    # No divider without both inputs and outputs.
    assert graph.node_size("outputs")[1] == (
        2 * dashed + TITLE_ROW + CARD["row"] + CARD["bottom"]
    )
    assert graph.node_size("wide")[0] == 300


def test_levels_shrink_a_card_to_its_title_row_or_its_glyph():
    graph = ProvenanceGraph()
    graph.add_card("claim", kind="claim", inputs=[row("a")])
    graph.add_card("fixed", kind="claim", level="compact")
    assert graph.node_size("claim", level="compact") == (220, CARD["title"] + 2)
    assert graph.node_size("fixed") == (220, CARD["title"] + 2)  # its own level
    # As a glyph: its family's shape (judged: a diamond), uncolored here.
    half = GEOMETRY["glyph"]["half"]["judged"]
    assert graph.node_size("claim", level="glyph") == (half["x"] * 2, half["y"] * 2)
    with pytest.raises(ValueError, match="a level is one of"):
        graph.node_size("claim", level="tiny")


def test_a_container_is_its_area_and_collapsed_a_card():
    graph = WorkflowGraph()
    graph.add_container("task", kind="group", width=380, height=200, inputs=[row("q")])
    graph.add_container("default", kind="group")
    assert graph.node_size("task") == (380, 200)
    assert graph.node_size("default") == (
        GEOMETRY["container"]["width"],
        GEOMETRY["container"]["height"],
    )
    # Collapsed: a card of the collapsed width, its border ports as rows.
    assert graph.node_size("task", level="compact") == (
        GEOMETRY["container"]["collapsedWidth"],
        CARD["title"] + 2,
    )


def test_a_glyph_reaches_its_ring_and_its_stack():
    graph = ProvenanceGraph()
    graph.add_glyph("plain", kind="value")
    graph.add_glyph("ringed", kind="value", color="#e8b923")
    graph.add_glyph("stacked", kind="document", color="#43a062", stack=5)
    graph.add_glyph("picture", kind="person", image="https://example.org/a.png")
    known = GEOMETRY["glyph"]["half"]["known"]
    assert graph.node_size("plain") == (known["x"] * 2, known["y"] * 2)
    x, y = glyph_extent("known", picture=False, colored=True, ring=1.5)
    assert graph.node_size("ringed") == pytest.approx((x * 2, y * 2))
    assert x > known["x"]  # the ring is outside the shape
    step = GEOMETRY["glyph"]["stackStep"]
    assert stack_layers(5) == 2  # two layers at most behind the front
    assert graph.node_size("stacked") == pytest.approx(
        ((x + 2 * step) * 2, (y + 2 * step) * 2)
    )
    plate = GEOMETRY["glyph"]["plate"]
    assert graph.node_size("picture") == (plate * 2, plate * 2)
    # A wider ring measure, a wider ring.
    assert graph.node_size("ringed", ring=2.0)[0] > graph.node_size("ringed")[0]


def test_a_glyph_s_label_is_beside_or_below_it():
    graph = ProvenanceGraph()
    graph.add_glyph("below", kind="value", title="rate", value="0.14")
    graph.add_glyph("right", kind="value", title="rate", label_position="right")
    graph.add_glyph("bare", kind="value")
    graph.add_glyph("stack", kind="document", stack=3)
    graph.add_card("card", kind="claim", title="A card")
    width, height = graph.node_size("below")
    line = GEOMETRY["label"]["line"]
    below = GEOMETRY["label"]["below"]
    assert graph.label_box("below") == {
        "x": -below["width"] / 2,
        "y": height / 2 + below["gap"],
        "width": below["width"],
        "height": 2 * line,
    }
    right = graph.label_box("right")
    assert (
        right["x"]
        == graph.node_size("right")[0] / 2 + GEOMETRY["label"]["right"]["gap"]
    )
    assert right["y"] == -line / 2
    assert graph.label_box("bare") is None  # no title, no value
    assert graph.label_box("stack")["height"] == line  # its count is its title
    assert graph.label_box("card") is None  # drawn as a card: its title inside
    assert graph.label_box("card", level="glyph")["height"] == line


def test_dicts_are_sized_too_with_their_vocabulary():
    graph = FlowGraph()
    graph.add_card("box", inputs=[row("a")])
    node = graph.node("box")
    assert node_size(node, graph.vocabulary) == graph.node_size("box")
    assert label_box(node, graph.vocabulary) is None
    with pytest.raises(KeyError, match="no node 'nowhere'"):
        graph.node("nowhere")


def test_the_canvas_reads_its_measures_from_the_same_file():
    # The CSS sizes cards from variables the frame sets from geometry.json,
    # never from numbers of its own, so the two can't drift apart.
    css = (ROOT / "src" / "flow" / "siftflo.css").read_text("utf-8")
    for selector, rule in (
        (".sf-card-title", "height"),
        (".sf-row", "height"),
        (".sf-label", "width"),
    ):
        block = re.search(re.escape(selector) + r" \{(.*?)\}", css, re.S).group(1)
        value = re.search(rf"\b{rule}: ([^;]+);", block).group(1)
        assert value.startswith("var(--sf-"), (selector, rule, value)
    geometry_js = (ROOT / "src" / "flow" / "geometry.js").read_text("utf-8")
    assert 'from "../../siftflo/geometry.json"' in geometry_js
    shipped = json.loads((ROOT / "siftflo" / "geometry.json").read_text("utf-8"))
    assert shipped == GEOMETRY

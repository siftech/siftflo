"""0.9.0, in Python: FlowGraph.legend() gives each kind in use as the
canvas draws it, from icons.json (which the canvas reads too). A browser
test holds the drawings to the canvas's own
(tests/browser/test_legend_in_browser.py)."""

import re
from urllib.parse import unquote
from xml.etree import ElementTree

from siftflo import ProvenanceGraph, WorkflowGraph, row
from siftflo.legend import ICONS

SVG = "{http://www.w3.org/2000/svg}"


class Audit(WorkflowGraph):
    vocabulary = {
        "nodes": {
            "waypoint": {
                "shape": "glyph",
                "family": "known",
                "icon": "place",
                "size": "small",
                "label": "waypoint",
            },
        },
        "edges": {"quote": {"end": "arrow", "dash": "dashed", "label": "quotes"}},
        "marks": {
            "new": {"label": "new"},
            "proposed": {"label": "proposed", "outline": "#7a5cc7", "dash": "dashed"},
        },
    }


def sample():
    graph = Audit()
    graph.add_card("plan", kind="task", status="done", marks=["new"])
    graph.add_card("search", kind="task", status="running", inputs=[row("q")])
    graph.add_glyph("stop", kind="waypoint", marks=["proposed", "new"])
    graph.add_card("odd", kind="nonesuch")  # unknown: left out
    graph.add_edge("plan", "search", kind="quote")
    graph.add_edge("search", "stop")  # no kind: the default, not an entry
    return graph


def paths(svg):
    return [
        element.get("d") for element in ElementTree.fromstring(svg).iter(f"{SVG}path")
    ]


def test_the_kinds_in_use_in_order_each_once():
    entries = sample().legend()
    assert [(entry["section"], entry["name"]) for entry in entries] == [
        ("nodes", "task"),
        ("nodes", "waypoint"),
        ("edges", "quote"),
        ("statuses", "done"),
        ("statuses", "running"),
        ("marks", "new"),
        ("marks", "proposed"),
    ]


def test_a_kind_s_word_is_its_label_else_its_name():
    words = {entry["name"]: entry["word"] for entry in sample().legend()}
    assert words["task"] == "task"
    assert words["waypoint"] == "waypoint"
    assert words["quote"] == "quotes"


def test_every_kind_with_in_use_false():
    graph = ProvenanceGraph()
    entries = graph.legend(in_use=False)
    named = {(entry["section"], entry["name"]) for entry in entries}
    for section in ("nodes", "edges", "statuses", "marks"):
        for name in graph.vocabulary[section]:
            if name != "default":
                assert (section, name) in named
    assert not any(entry["name"] == "default" for entry in entries)


def test_a_node_kind_is_its_family_s_shape_with_its_icon_cut_out():
    entry = sample().legend()[0]
    svg = ElementTree.fromstring(entry["svg"])
    assert svg.get("viewBox") == "0 0 40 28"
    assert svg.get("height") == "16"
    drawn = paths(entry["svg"])
    assert ICONS["shapes"]["doing"] in drawn  # task: the doing family
    assert ICONS["icons"]["work"] in drawn
    assert 'mask="url(#sf-legend-0)"' in entry["svg"]


def test_a_small_glyph_kind_is_drawn_small():
    waypoint = sample().legend()[1]
    assert "scale(0.667)" in waypoint["svg"]


def test_an_edge_kind_is_a_line_dashed_and_ended_as_drawn():
    quote = sample().legend()[2]
    dashes = ICONS["edges"]["dashes"]["dashed"]
    assert f'stroke-dasharray="{dashes}"' in quote["svg"]
    assert any(path.endswith("Z") for path in paths(quote["svg"]))  # the arrow
    # The line's width: neutral, times the canvas's edge measure (2x).
    width = ICONS["edges"]["neutralWidth"] * 2
    assert f'stroke-width="{width:g}"' in quote["svg"]
    wider = sample().legend(edge_measure=3)[2]
    assert f'stroke-width="{ICONS["edges"]["neutralWidth"] * 3:g}"' in wider["svg"]


def test_a_status_is_its_icon_and_a_mark_its_chip():
    entries = {entry["name"]: entry for entry in sample().legend()}
    assert paths(entries["done"]["svg"]) == [ICONS["statuses"]["done"]]
    proposed = entries["proposed"]["svg"]
    assert 'stroke="#7a5cc7"' in proposed
    assert "stroke-dasharray" in proposed
    assert ">proposed</text>" in proposed


def test_drawings_are_in_one_color_and_come_as_markup_and_as_a_uri():
    entries = sample().legend(color="#123436", size=24)
    for entry in entries:
        assert "currentColor" not in entry["svg"]
        assert entry["src"].startswith("data:image/svg+xml,")
        assert unquote(entry["src"].split(",", 1)[1]) == entry["svg"]
        assert ElementTree.fromstring(entry["svg"]).get("height") == "24"
    default = sample().legend()
    assert all("currentColor" in entry["svg"] for entry in default)


def test_mask_ids_keep_apart_by_prefix():
    first = sample().legend(id_prefix="left")[0]["svg"]
    second = sample().legend(id_prefix="right")[0]["svg"]
    assert re.search(r'id="left-\d+"', first)
    assert re.search(r'id="right-\d+"', second)

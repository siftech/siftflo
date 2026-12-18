"""0.15.0, in Python: an edge kind drawn as an outline (proposal 23, round
17): the provenance preset's generation and alternatives, check()'s word
on a wrong value, and the legend's drawing. The browser test holds the
canvas to the same (tests/browser/test_outlined_edges_in_browser.py)."""

import re

from siftflo import FlowGraph, ProvenanceGraph
from siftflo.legend import ICONS
from siftflo.presets import preset

OUTLINE = ICONS["edges"]["outline"]


def test_the_provenance_preset_outlines_what_activities_make():
    edges = preset("provenance")["edges"]
    assert edges["generation"] == {"outline": True}
    assert edges["alternative"] == {"outline": True, "join": "any"}
    # What's used stays a line.
    assert "outline" not in edges["usage"]


def test_the_measures_are_round_17_s_at_the_default_edge_measure():
    # A band 8 px wide, rims 2.4, a head 15.8 px across (its rims
    # included) and 11 long, at the edge measure of 2.
    measure = 2
    assert OUTLINE["band"] * measure == 8
    assert OUTLINE["rim"] * measure == 2.4
    assert 2 * (OUTLINE["headHalf"] + OUTLINE["rim"]) * measure == 15.8
    assert OUTLINE["headLength"] * measure == 11


class Outlined(FlowGraph):
    vocabulary = {"edges": {"made": {"outline": True}, "odd": {"outline": "yes"}}}


def test_check_reports_an_outline_that_isn_t_true_or_false():
    graph = Outlined()
    graph.add_card("a", at=(0, 0))
    graph.add_card("b", at=(300, 0))
    graph.add_edge("a", "b", kind="made")
    graph.add_edge("a", "b", kind="odd", id="odd-edge")
    problems = [
        problem for problem in graph.check() if problem["problem"] == "unknown choice"
    ]
    assert problems == [
        {
            "problem": "unknown choice",
            "section": "edges",
            "kind": "odd",
            "field": "outline",
            "value": "yes",
            "detail": (
                'edges kind "odd": outline is one of true, false, not "yes"; '
                "drawn as if unset"
            ),
        },
    ]


def test_one_is_not_true():
    # As the canvas sees it: only true itself outlines an edge.
    class One(FlowGraph):
        vocabulary = {"edges": {"made": {"outline": 1}}}

    words = [problem["value"] for problem in One().check()]
    assert words == [1]


def test_the_legend_draws_an_outlined_kind_as_the_canvas_does():
    graph = ProvenanceGraph()
    graph.add_card("act", kind="activity", at=(0, 0))
    graph.add_glyph("value", kind="value", at=(300, 0))
    graph.add_edge("act", "value", kind="generation")
    graph.add_edge("value", "act", kind="usage")
    entries = {entry["name"]: entry for entry in graph.legend(in_use=True)}
    outlined = entries["generation"]["svg"]
    used = entries["usage"]["svg"]
    # A band and a hollow head (its inside cut out), no chevron.
    assert "<polygon" in outlined and "<mask" in outlined
    assert 'stroke-width="8"' in outlined and 'stroke-width="4.8"' in outlined
    assert "M-3.5 -5" not in outlined
    assert "<polygon" not in used
    # Mask ids stay apart from one another.
    ids = re.findall(
        r'<mask id="([^"]+)"', "".join(entries[name]["svg"] for name in entries)
    )
    assert len(ids) == len(set(ids))

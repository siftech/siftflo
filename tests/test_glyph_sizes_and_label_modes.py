"""0.7.0, in Python: small glyphs sized as the canvas draws them (and
reflowed so), edge kinds' label modes, and check() reporting a size or a
label mode outside its choices as the canvas does. A browser test holds
the canvas to the same (tests/browser/test_highlight_small_and_labels.py)."""

import pytest

from siftflo import WorkflowGraph
from siftflo.geometry import GEOMETRY, glyph_extent, glyph_scale
from siftflo.graph import CHOICES

SMALL = GEOMETRY["glyph"]["sizes"]["small"]
RING = GEOMETRY["glyph"]["ring"] * GEOMETRY["measures"]["ring"]


class Waypoints(WorkflowGraph):
    vocabulary = {
        "nodes": {
            "waypoint": {
                "shape": "glyph",
                "family": "known",
                "icon": "place",
                "size": "small",
            },
        },
        "edges": {"quote": {"labels": "always"}},
    }


def test_small_is_two_thirds():
    assert SMALL == pytest.approx(2 / 3, abs=0.001)
    assert glyph_scale({"size": "small"}) == SMALL
    assert glyph_scale({}) == 1.0
    assert glyph_scale({"size": "tiny"}) == 1.0  # reported, drawn as if unset
    assert glyph_scale({"size": "small"}, picture=True) == 1.0


def test_a_small_glyph_s_shape_scales_and_its_ring_keeps_its_width():
    half = GEOMETRY["glyph"]["half"]["known"]
    plain = glyph_extent("known", picture=False, colored=False, ring=1.5, scale=SMALL)
    assert plain == pytest.approx((half["x"] * SMALL, half["y"] * SMALL))
    ringed = glyph_extent("known", picture=False, colored=True, ring=1.5, scale=SMALL)
    shape = half["x"] * GEOMETRY["glyph"]["ringScale"] * SMALL
    assert ringed[0] == pytest.approx(shape + RING / 2)


def test_node_size_and_reflow_use_the_small_size():
    graph = Waypoints()
    graph.add_glyph("small", kind="waypoint", at=(0, 0))
    graph.add_glyph("stack", kind="waypoint", at=(0, 0), stack=3)
    graph.add_glyph("full", kind="value", at=(0, 0))
    half = GEOMETRY["glyph"]["half"]["known"]
    assert graph.node_size("small") == pytest.approx(
        (half["x"] * 2 * SMALL, half["y"] * 2 * SMALL),
    )
    # A stack's layers step at the small size too.
    step = GEOMETRY["glyph"]["stackStep"] * SMALL
    assert graph.node_size("stack")[0] == pytest.approx(
        (half["x"] * SMALL + 2 * step) * 2
    )
    assert graph.node_size("full") == pytest.approx((half["x"] * 2, half["y"] * 2))


def test_check_reports_choices_outside_their_names_once_per_kind():
    class Odd(WorkflowGraph):
        vocabulary = {
            "nodes": {"tiny": {"shape": "glyph", "size": "tiny"}},
            "edges": {"loud": {"labels": "shouting"}},
        }

    graph = Odd()
    graph.add_glyph("one", kind="tiny")
    graph.add_glyph("two", kind="tiny")
    assert graph.check() == [
        {
            "problem": "unknown choice",
            "section": "nodes",
            "kind": "tiny",
            "field": "size",
            "value": "tiny",
            "detail": (
                'nodes kind "tiny": size is one of small, not "tiny"; drawn as if unset'
            ),
        },
        {
            "problem": "unknown choice",
            "section": "edges",
            "kind": "loud",
            "field": "labels",
            "value": "shouting",
            "detail": (
                'edges kind "loud": labels is one of always, hover, off, not '
                '"shouting"; drawn as if unset'
            ),
        },
    ]


def test_known_choices_pass():
    graph = Waypoints()
    graph.add_glyph("small", kind="waypoint")
    graph.add_card("card", kind="task")
    graph.add_edge("card", "small", kind="quote", label="a quote")
    assert graph.check() == []
    assert CHOICES == {
        "nodes": {"size": ("small",), "portSpacing": ("top", "even")},
        "edges": {
            "labels": ("always", "hover", "off"),
            "outline": (True, False),
        },
    }

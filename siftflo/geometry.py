"""Nodes' sizes, in Python, as the canvas draws them: for laying a graph out
before the browser sees it (siftflo places nothing itself).

    graph = ProvenanceGraph()
    graph.add_card("claim", kind="claim", inputs=[row("supports")])
    width, height = graph.node_size("claim")  # (220, 66)

The measures come from ``geometry.json``, which the canvas reads too (its
cards', containers', and labels' sizes as CSS variables on its frame), so a
size worked out here is the size drawn; a browser test holds the two to
within a pixel.

What's exact, and what's a most:

- A card's width is its own (``width``), its kind's, or the default; its
  title and rows are one line each, cut short with an ellipsis, so its
  height is exact, but for a note.
- A note wraps, as its font has it, up to its line clamp: a card with one
  is given its note's most, so a layout made with these sizes never
  overlaps (a short note leaves a little room below it).
- A glyph's box reaches its ring (and a stack's layers); its label sits
  outside the box, its room given by :func:`label_box`.

Positions: a glyph's ``at`` is its center, a card's (and a container's) its
top-left corner.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from importlib import resources
from typing import Any

from siftflo.presets import Vocabulary

GEOMETRY: dict[str, Any] = json.loads(
    resources.files("siftflo").joinpath("geometry.json").read_text("utf-8"),
)

LEVELS = ("full", "compact", "glyph")


def _spec(node: Mapping[str, Any], vocabulary: Vocabulary) -> Mapping[str, Any]:
    """The node's kind's spec (the default's for none, or one unknown, as
    the canvas draws it)."""
    kinds = vocabulary["nodes"]
    kind = node.get("kind")
    if kind is None or kind not in kinds:
        return kinds.get("default", {})
    return kinds[kind]


def node_shape(node: Mapping[str, Any], vocabulary: Vocabulary) -> str:
    """A node's shape: its own, else its kind's ("card", "glyph", or
    "container")."""
    return node.get("shape") or _spec(node, vocabulary).get("shape") or "card"


def shown_level(
    node: Mapping[str, Any], vocabulary: Vocabulary, level: str | None
) -> str:
    """The level a node is drawn at: a glyph always as a glyph; a card or
    container at `level`, else its own `level`, else in full."""
    if node_shape(node, vocabulary) == "glyph":
        return "glyph"
    chosen = level or node.get("level") or "full"
    if chosen not in LEVELS:
        raise ValueError(f"a level is one of {', '.join(LEVELS)}; not {chosen!r}")
    return chosen


def stack_layers(count: Any) -> int:
    """How many layers a stack of `count` draws behind its front."""
    try:
        number = int(count or 0)
    except (TypeError, ValueError):
        number = 0
    return min(number - 1, GEOMETRY["glyph"]["stackLayersMax"]) if number > 1 else 0


def glyph_scale(spec: Mapping[str, Any], *, picture: bool = False) -> float:
    """How much of its family's size a glyph of this kind is drawn at: its
    spec's ``size`` (``"small"``: two thirds), else 1. Pictures keep their
    size."""
    if picture:
        return 1.0
    return GEOMETRY["glyph"]["sizes"].get(spec.get("size"), 1.0)


def glyph_extent(
    family: str,
    *,
    picture: bool,
    colored: bool,
    ring: float,
    scale: float = 1.0,
) -> tuple[float, float]:
    """Half a glyph's width and height from its center: out to its ring's
    outer edge when it has one (a data color), so edges end there. A small
    glyph's shape is scaled by ``scale``; its ring's stroke isn't."""
    glyph = GEOMETRY["glyph"]
    stroke = glyph["ring"] * ring
    if picture:
        outer = (
            glyph["plate"] + glyph["pictureGap"] + stroke if colored else glyph["plate"]
        )
        return outer, outer
    half = glyph["half"].get(family, glyph["half"]["known"])
    if not colored:
        return half["x"] * scale, half["y"] * scale
    return (
        half["x"] * glyph["ringScale"] * scale + stroke / 2,
        half["y"] * glyph["ringScale"] * scale + stroke / 2,
    )


def _card_border(node: Mapping[str, Any], spec: Mapping[str, Any]) -> float:
    border = GEOMETRY["card"]["border"]
    if node.get("color"):
        return border["colored"]
    if (node.get("border") or spec.get("border")) == "dashed":
        return border["dashed"]
    return border["solid"]


def node_size(
    node: Mapping[str, Any],
    vocabulary: Vocabulary,
    *,
    level: str | None = None,
    ring: float | None = None,
) -> tuple[float, float]:
    """A node's (width, height), in px, as the canvas draws it at `level`
    (its own, else full; a glyph is always a glyph). `ring` is the ring
    width the canvas is given (its `measures`' ring; 1.5 by default). With
    a note, the height is the note's most (see the module's notes)."""
    ring = GEOMETRY["measures"]["ring"] if ring is None else ring
    spec = _spec(node, vocabulary)
    shape = node_shape(node, vocabulary)
    shown = shown_level(node, vocabulary, level)
    card = GEOMETRY["card"]
    if shown == "glyph":
        if shape == "glyph":
            scale = glyph_scale(spec, picture=bool(node.get("image")))
            x, y = glyph_extent(
                spec.get("family") or "known",
                picture=bool(node.get("image")),
                colored=bool(node.get("color")),
                ring=ring,
                scale=scale,
            )
            step = GEOMETRY["glyph"]["stackStep"]
            reach = stack_layers(node.get("stack")) * step * scale
            return (x + reach) * 2, (y + reach) * 2
        # A card (or container) at glyph level: its family's shape, no stack.
        x, y = glyph_extent(
            spec.get("family") or "doing",
            picture=False,
            colored=bool(node.get("color")),
            ring=ring,
        )
        return x * 2, y * 2
    if shape == "container" and shown == "full":
        container = GEOMETRY["container"]
        return (
            node.get("width") or spec.get("width") or container["width"],
            node.get("height") or container["height"],
        )
    width = (
        GEOMETRY["container"]["collapsedWidth"]
        if shape == "container"
        else node.get("width") or spec.get("width") or card["width"]
    )
    border = _card_border(node, spec)
    if shown == "compact":
        return width, card["title"] + 2 * border
    inputs = len(node.get("inputs") or [])
    outputs = len(node.get("outputs") or [])
    height = 2 * border + card["title"] + card["titleGap"]
    height += (inputs + outputs) * card["row"]
    if inputs and outputs:
        height += card["dividerAbove"] + card["dividerLine"] + card["dividerBelow"]
    if node.get("note") and shape != "container":
        height += card["notePad"] + card["noteLines"] * card["noteLine"]
    height += card["bottom"]
    return width, height


def label_box(
    node: Mapping[str, Any],
    vocabulary: Vocabulary,
    *,
    level: str | None = None,
    ring: float | None = None,
) -> dict[str, float] | None:
    """The room a glyph's label takes, outside it, as {x, y, width, height}
    from the node's center (a glyph's `at`); None when it has no label, or
    isn't drawn as a glyph. Its lines are its title and its value; each is
    one line, cut short past the label's width."""
    if shown_level(node, vocabulary, level) != "glyph":
        return None
    glyph = node_shape(node, vocabulary) == "glyph"
    has_value = glyph and node.get("value") not in (None, "")
    # A stack's count is added to its title, so a stack always has one.
    has_title = bool(node.get("title")) or (glyph and stack_layers(node.get("stack")))
    lines = (1 if has_title else 0) + (1 if has_value else 0)
    if not lines:
        return None
    width, height = node_size(node, vocabulary, level=level, ring=ring)
    label = GEOMETRY["label"]
    tall = lines * label["line"]
    if glyph and node.get("labelPosition") == "right":
        right = label["right"]
        return {
            "x": width / 2 + right["gap"],
            "y": -tall / 2,
            "width": right["width"],
            "height": tall,
        }
    below = label["below"]
    return {
        "x": -below["width"] / 2,
        "y": height / 2 + below["gap"],
        "width": below["width"],
        "height": tall,
    }

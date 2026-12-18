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

- A card's width is its own (``width``), its kind's, or the default. Its
  rows are one line each, cut short with an ellipsis. Its title (up to its
  ``titleLines``), description, and note wrap into lines worked out the
  same way here and in the canvas (:mod:`siftflo.text`), which draws
  exactly those lines, so a card's height is exact.
- A container's header (its title row and description) is
  :func:`header_height` tall; the app places its children below it.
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
from siftflo.text import wrap_text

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


def toggle_marks(vocabulary: Vocabulary) -> list[str]:
    """The vocabulary's toggle marks (a mark whose spec says ``toggle``), in
    its order. Each is offered on every node: a button in a card's (or
    container's) title row, on a glyph a disc at its lower right, filled
    while it's on and outlined (shown on hover or selection) while it's off.
    Their slots are kept whether they're on or off, so pinning a card, say,
    never changes its height."""
    return [
        name
        for name, spec in vocabulary["marks"].items()
        if name != "default" and spec.get("toggle")
    ]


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


def _width(node: Mapping[str, Any], spec: Mapping[str, Any], shown: str) -> float:
    """A card's or container's width at the level it's shown."""
    if node_shape_of(node, spec) == "container":
        if shown == "full":
            return (
                node.get("width") or spec.get("width") or GEOMETRY["container"]["width"]
            )
        return GEOMETRY["container"]["collapsedWidth"]
    return node.get("width") or spec.get("width") or GEOMETRY["card"]["width"]


def node_shape_of(node: Mapping[str, Any], spec: Mapping[str, Any]) -> str:
    """A node's shape given its kind's spec."""
    return node.get("shape") or spec.get("shape") or "card"


def _border(node: Mapping[str, Any], spec: Mapping[str, Any], shown: str) -> float:
    """A card's border width, or an expanded container's (1 px, 2 colored)."""
    if node_shape_of(node, spec) == "container" and shown == "full":
        return 2 if node.get("color") else 1
    return _card_border(node, spec)


def node_text(
    node: Mapping[str, Any],
    vocabulary: Vocabulary,
    *,
    level: str | None = None,
) -> dict[str, Any]:
    """The lines a card's or container's text is drawn in at ``level``, as
    the canvas draws them: ``title`` (its lines, or None when its kind
    keeps one line, cut short by the browser), ``description`` and ``note``
    (their lines; only in full, and a note only on cards), and ``cut``
    (each one cut short, for its tooltip). Empty for a glyph."""
    shown = shown_level(node, vocabulary, level)
    if shown == "glyph":
        return {"title": None, "description": [], "note": [], "cut": {}}
    return _text_of(
        node,
        _spec(node, vocabulary),
        shown,
        toggles=len(toggle_marks(vocabulary)),
    )


def _text_of(
    node: Mapping[str, Any],
    spec: Mapping[str, Any],
    shown: str,
    *,
    toggles: int = 0,
) -> dict[str, Any]:
    card = GEOMETRY["card"]
    title_row = card["titleRow"]
    inner = _width(node, spec, shown) - 2 * _border(node, spec, shown)
    text_width = inner - 2 * card["textInset"]
    cut: dict[str, bool] = {}
    title = None
    title_lines = node.get("titleLines") or spec.get("titleLines") or 1
    if title_lines > 1:
        title_width = (
            inner
            - title_row["padLeft"]
            - title_row["badge"]
            - title_row["gap"]
            - title_row["padRight"]
        )
        # The status's slot is kept whether or not it's shown, so a card's
        # height never depends on statusStyle.
        if node.get("status") is not None:
            title_width -= title_row["gap"] + title_row["status"]
        # Each toggle mark's slot too, on or off (see toggle_marks).
        title_width -= toggles * (title_row["gap"] + title_row["toggle"])
        title, cut["title"] = wrap_text(
            node.get("title"),
            title_width,
            size=title_row["size"],
            weight="semibold",
            max_lines=title_lines,
        )
    description: list[str] = []
    note: list[str] = []
    if shown == "full":
        spec_description = card["description"]
        description, cut["description"] = wrap_text(
            node.get("description"),
            text_width,
            size=spec_description["size"],
            max_lines=spec_description["lines"],
        )
        if node_shape_of(node, spec) != "container":
            note, cut["note"] = wrap_text(
                node.get("note"),
                text_width,
                size=card["noteSize"],
                max_lines=card["noteLines"],
            )
    return {"title": title, "description": description, "note": note, "cut": cut}


def _title_row(text: Mapping[str, Any]) -> float:
    """The title row's height: one line's, and a line more for each more."""
    card = GEOMETRY["card"]
    lines = max(1, len(text["title"] or []))
    return card["title"] + (lines - 1) * card["titleRow"]["line"]


def _description_block(text: Mapping[str, Any], *, ruled: bool) -> float:
    """A description's lines, then a rule when rows (or a container's
    border ports) follow it, as between inputs and outputs; else a gap."""
    card = GEOMETRY["card"]
    if not text["description"]:
        return 0
    lines = len(text["description"]) * card["description"]["line"]
    if ruled:
        return lines + card["dividerAbove"] + card["dividerLine"] + card["dividerBelow"]
    return lines + card["description"]["below"]


def _has_ports(node: Mapping[str, Any]) -> bool:
    """Whether a card has rows, or a container border ports."""
    return bool(node.get("inputs") or node.get("outputs"))


def header_height(node: Mapping[str, Any], vocabulary: Vocabulary) -> float:
    """An expanded container's header, in px from its top: its border,
    title row, and description (and the rule under it, when border ports
    follow), at the container's width. Its children go below it (their
    positions are relative to the container)."""
    spec = _spec(node, vocabulary)
    text = _text_of(node, spec, "full", toggles=len(toggle_marks(vocabulary)))
    return (
        _border(node, spec, "full")
        + _title_row(text)
        + GEOMETRY["card"]["titleGap"]
        + _description_block(text, ruled=_has_ports(node))
    )


def container_height(node: Mapping[str, Any], vocabulary: Vocabulary) -> float:
    """An expanded container's height as drawn: the app's (or the
    default), but never less than :func:`container_min_height`."""
    return max(
        node.get("height") or GEOMETRY["container"]["height"],
        container_min_height(node, vocabulary),
    )


# A full card's (and expanded container's) title row ends in a 1 px rule
# (siftflo.css, .sf-card-title's border-bottom); a compact card's has none.
# Its hidden in and out ports are centered on the row above that rule.
TITLE_RULE = 1


def port_positions(
    node: Mapping[str, Any],
    vocabulary: Vocabulary,
    *,
    level: str | None = None,
    ring: float | None = None,
) -> dict[str, tuple[float, float]]:
    """Where each edge meets a node, as the canvas draws it at `level` (its
    own, else full): {port: (x, y)} from the node's top-left corner (a
    glyph's box: its `at`, its center, less half its size). Keys are the
    node's rows' ids, and "in" and "out", where an edge naming no port
    meets it.

    - A full card: its title row holds "in" (left) and "out" (right); each
      input row's port is on the left border, each output's on the right,
      level with its row.
    - An expanded container: "in" and "out" in its title row, its border
      ports down its sides (its ``portSpacing``, at the height it's drawn:
      inputs on the left border, outputs on the right).
    - A compact card, or a collapsed container: every port merged into its
      title row, inputs (and "in") on the left, outputs (and "out") on the
      right.
    - A glyph, or a card or container at glyph level: inputs and "in" at
      its left side's middle (past a stack's reach), outputs and "out" at
      its right side's.
    """
    spec = _spec(node, vocabulary)
    shape = node_shape(node, vocabulary)
    shown = shown_level(node, vocabulary, level)
    width, height = node_size(node, vocabulary, level=shown, ring=ring)
    inputs = [str(port["id"]) for port in node.get("inputs") or []]
    outputs = [str(port["id"]) for port in node.get("outputs") or []]

    def merged(left: tuple[float, float], right: tuple[float, float]) -> dict:
        positions = {"in": left, "out": right}
        positions.update({port: left for port in inputs})
        positions.update({port: right for port in outputs})
        return positions

    if shown == "glyph":
        reach = 0.0
        if shape == "glyph":
            scale = glyph_scale(spec, picture=bool(node.get("image")))
            reach = (
                stack_layers(node.get("stack")) * GEOMETRY["glyph"]["stackStep"] * scale
            )
        # A stack reaches up and right: its left port stays at the glyph's
        # own edge.
        return merged((reach, height / 2), (width, height / 2))
    if shape == "container" and shown == "full":
        border = _border(node, spec, "full")
        text = _text_of(node, spec, "full", toggles=len(toggle_marks(vocabulary)))
        middle = border + (_title_row(text) - TITLE_RULE) / 2
        positions = {"in": (border, middle), "out": (width - border, middle)}
        positions.update(_border_ports(node, vocabulary))
        return positions
    border = _card_border(node, spec)
    text = _text_of(node, spec, shown, toggles=len(toggle_marks(vocabulary)))
    if shown == "compact":
        middle = border + _title_row(text) / 2
        return merged((border, middle), (width - border, middle))
    card = GEOMETRY["card"]
    middle = border + (_title_row(text) - TITLE_RULE) / 2
    positions = {"in": (border, middle), "out": (width - border, middle)}
    top = border + _title_row(text) + card["titleGap"]
    top += _description_block(text, ruled=_has_ports(node))
    for index, port in enumerate(inputs):
        positions[port] = (border, top + (index + 0.5) * card["row"])
    top += len(inputs) * card["row"]
    if inputs and outputs:
        top += card["dividerAbove"] + card["dividerLine"] + card["dividerBelow"]
    for index, port in enumerate(outputs):
        positions[port] = (width - border, top + (index + 0.5) * card["row"])
    return positions


def _border_ports(
    node: Mapping[str, Any],
    vocabulary: Vocabulary,
) -> dict[str, tuple[float, float]]:
    """Each border port's center on an expanded container, from its
    top-left corner: inputs on the left border, outputs on the right. With
    its kind's (or its own) ``portSpacing`` ``"top"`` (the default), each
    side's ports run down from below the header, ``portStep`` apart; with
    ``"even"``, each side's are spread along the body below the header,
    port i of n at (i + 1/2)/n of it, each side on its own. The container
    is drawn tall enough that even ports are never closer than
    ``portStep``."""
    spec = _spec(node, vocabulary)
    container = GEOMETRY["container"]
    border = _border(node, spec, "full")
    width = node.get("width") or spec.get("width") or container["width"]
    top = header_height(node, vocabulary)
    body = container_height(node, vocabulary) - border - top
    even = (node.get("portSpacing") or spec.get("portSpacing")) == "even"
    positions: dict[str, tuple[float, float]] = {}
    for side, x in (("inputs", border), ("outputs", width - border)):
        rows = node.get(side) or []
        for index, port in enumerate(rows):
            if even:
                y = top + (index + 0.5) / len(rows) * body
            else:
                y = top + container["portsBelow"] + index * container["portStep"]
            positions[str(port["id"])] = (x, y)
    return positions


def container_min_height(node: Mapping[str, Any], vocabulary: Vocabulary) -> float:
    """The least an expanded container is drawn: its header, then its
    border ports down its busier side (inputs left, outputs right), and
    room below the last. A container given less is drawn this tall, by the
    canvas and by :func:`node_size` alike."""
    container = GEOMETRY["container"]
    ports = max(len(node.get("inputs") or []), len(node.get("outputs") or []))
    height = header_height(node, vocabulary)
    if ports:
        height += (
            container["portsBelow"]
            + (ports - 1) * container["portStep"]
            + container["portsEnd"]
        )
    return height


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
            container_height(node, vocabulary),
        )
    width = _width(node, spec, shown)
    border = _card_border(node, spec)
    text = _text_of(node, spec, shown, toggles=len(toggle_marks(vocabulary)))
    if shown == "compact":
        return width, _title_row(text) + 2 * border
    inputs = len(node.get("inputs") or [])
    outputs = len(node.get("outputs") or [])
    height = 2 * border + _title_row(text) + card["titleGap"]
    height += _description_block(text, ruled=_has_ports(node))
    height += (inputs + outputs) * card["row"]
    if inputs and outputs:
        height += card["dividerAbove"] + card["dividerLine"] + card["dividerBelow"]
    if text["note"]:
        height += card["notePad"] + len(text["note"]) * card["noteLine"]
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

"""A legend for a graph, drawn in Python from the drawings the canvas uses.

An app's legend sits beside the canvas, in its own panel: it holds what
siftflo shouldn't own (a confidence scale, clicks that hide a kind), so
siftflo draws no legend of its own. What it gives is each entry, drawn as
the canvas draws it, from the same data (``icons.json``, which the canvas
reads too), so a legend never drifts from the canvas:

    for entry in graph.legend(size=18):
        entry["section"], entry["name"], entry["word"]  # "nodes", "task", "task"
        entry["svg"]  # the drawing, as SVG markup, in currentColor
        entry["src"]  # the same, as a data: URI for html.Img

Entries are the kinds in use (node kinds, edge kinds, statuses, and marks,
in that order, each in order of first use), or every kind the vocabulary
has with ``in_use=False``. A kind's word is its spec's ``label``, else its
name. Drawings are in one ``color`` (``currentColor`` by default, so inline
SVG takes the text color around it; an ``<img>`` can't, so give a color for
``src``). Data colors aren't the legend's: the app draws its own scale.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from importlib import resources
from typing import Any
from urllib.parse import quote
from xml.sax.saxutils import escape, quoteattr

from siftflo.geometry import GEOMETRY
from siftflo.presets import Vocabulary
from siftflo.text import text_width

ICONS: dict[str, Any] = json.loads(
    resources.files("siftflo").joinpath("icons.json").read_text("utf-8"),
)

SECTIONS = ("nodes", "edges", "statuses", "marks")


def _icon_path(icon: Any) -> str | None:
    """An icon's path: a built-in's by name, or an app's own ``{"path"}``."""
    if isinstance(icon, Mapping):
        return icon.get("path")
    return ICONS["icons"].get(icon) if icon else None


def _svg(
    width: float,
    height: float,
    view: str,
    body: str,
    word: str,
) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" '
        f'height="{height:g}" viewBox="{view}" role="img" '
        f"aria-label={quoteattr(word)}>{body}</svg>"
    )


def _number(value: float) -> str:
    return f"{value:g}"


def node_mark(
    spec: Mapping[str, Any],
    *,
    size: float,
    color: str,
    mask_id: str,
    word: str,
) -> str:
    """A node kind's mark, as its badge and glyph draw it: its family's
    shape, filled, its icon cut out of it (so it shows the ground beneath,
    whatever the legend's background). A small glyph kind's shape is drawn
    at its small size, centered."""
    family = spec.get("family") or (
        "known" if spec.get("shape") == "glyph" else "doing"
    )
    shape = ICONS["shapes"].get(family, ICONS["shapes"]["doing"])
    scale = GEOMETRY["glyph"]["sizes"].get(spec.get("size"), 1.0)
    icon = _icon_path(spec.get("icon"))
    # The shape's box is 40 x 28, centered on (20, 14); scaled about it.
    place = (
        f"translate(20 14) scale({_number(scale)}) translate(-20 -14)"
        if scale != 1.0
        else ""
    )
    cutout = ""
    mask = ""
    if icon:
        cutout = (
            f'<mask id="{mask_id}"><rect width="40" height="28" fill="white"/>'
            f'<path d="{icon}" transform="translate(13 7)" fill="none" '
            'stroke="black" stroke-width="1.5" stroke-linecap="round" '
            'stroke-linejoin="round"/></mask>'
        )
        mask = f' mask="url(#{mask_id})"'
    group = f'<g transform="{place}">' if place else "<g>"
    body = (
        f"<defs>{cutout}</defs>{group}" f'<path d="{shape}" fill="{color}"{mask}/></g>'
    )
    return _svg(size * 40 / 28, size, "0 0 40 28", body, word)


def outlined_edge_sample(
    spec: Mapping[str, Any],
    *,
    size: float,
    color: str,
    edge_measure: float,
    word: str,
    mask_id: str,
) -> str:
    """An outlined edge kind (``outline: true``) as the canvas draws it: a
    band with rims and a hollow head, in a 40 x 20 box. Its inside is cut
    out (a mask, as a node kind's icon is), so the panel's ground shows
    through, as the card's color does on the canvas."""
    outline = ICONS["edges"]["outline"]
    scale = edge_measure * (spec.get("weight") or 1)
    band = outline["band"] * scale
    rim = outline["rim"] * edge_measure
    half = outline["headHalf"] * scale
    length = outline["headLength"] * scale
    middle, start, tip = 10, 2, 38
    band_end = tip - length + rim + 1
    dash = spec.get("dash")
    pattern = ICONS["edges"]["dashes"].get(dash, dash) if dash else None
    dashing = f' stroke-dasharray="{pattern}"' if pattern else ""
    line = f'd="M{start} {middle} L{_number(band_end)} {middle}" fill="none"'
    head = (
        f"{_number(tip - length)},{_number(middle - half)} {tip},{middle} "
        f"{_number(tip - length)},{_number(middle + half)}"
    )
    inside = (
        f'<mask id="{mask_id}"><rect width="40" height="20" fill="white"/>'
        f'<path {line} stroke="black" '
        f'stroke-width="{_number(max(band - 2 * rim, 0))}"{dashing}/>'
        f'<polygon points="{head}" fill="black"/></mask>'
    )
    body = (
        f"<defs>{inside}</defs>"
        + (
            f'<g opacity="{_number(spec["opacity"])}"'
            if spec.get("opacity") is not None
            else "<g"
        )
        + f' mask="url(#{mask_id})">'
        f'<path {line} stroke="{color}" stroke-width="{_number(band)}"{dashing}/>'
        f'<polygon points="{head}" fill="{color}" stroke="{color}" '
        f'stroke-width="{_number(2 * rim)}" stroke-linejoin="round"/></g>'
    )
    return _svg(size * 40 / 20, size, "0 0 40 20", body, word)


def edge_sample(
    spec: Mapping[str, Any],
    *,
    size: float,
    color: str,
    edge_measure: float,
    word: str,
) -> str:
    """An edge kind as a short line: its width (neutral, times the canvas's
    edge measure and its weight), dash, opacity, middle chevron, and end
    mark, as the canvas strokes it. (An outlined kind is drawn by
    outlined_edge_sample.)"""
    edges = ICONS["edges"]
    width = edges["neutralWidth"] * edge_measure * (spec.get("weight") or 1)
    length, middle = 40, 6
    start, end = 2, 38
    dash = spec.get("dash")
    pattern = edges["dashes"].get(dash, dash) if dash else None
    stroke = (
        f'<path d="M{start} {middle} L{end} {middle}" fill="none" '
        f'stroke="{color}" stroke-width="{_number(width)}" '
        f'stroke-linecap="round"'
        + (f' stroke-dasharray="{pattern}"' if pattern else "")
        + "/>"
    )
    marks = ""
    if spec.get("mid") == "chevron":
        marks += (
            f'<path d="{edges["chevron"]}" transform="translate(20 {middle})" '
            f'fill="none" stroke="{color}" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
        )
    # The end marks, as the canvas draws them at an edge's end (x, y).
    end_mark = spec.get("end")
    if end_mark == "arrow":
        marks += (
            f'<path d="M{end - 10} {middle - 5} L{end} {middle} '
            f'L{end - 10} {middle + 5} Z" fill="{color}"/>'
        )
    elif end_mark == "bar":
        marks += (
            f'<path d="M{end - 4} {middle - 6} V{middle + 6}" stroke="{color}" '
            f'stroke-width="{_number(max(width, 3))}" stroke-linecap="round"/>'
        )
    elif end_mark == "circle":
        marks += (
            f'<circle cx="{end - 6}" cy="{middle}" r="4" fill="none" '
            f'stroke="{color}" stroke-width="1.8"/>'
        )
    opacity = spec.get("opacity")
    body = (
        f'<g opacity="{_number(opacity)}">' if opacity is not None else "<g>"
    ) + f"{stroke}{marks}</g>"
    return _svg(size * length / 12, size, f"0 0 {length} 12", body, word)


def status_icon(
    name: str,
    spec: Mapping[str, Any],
    *,
    size: float,
    color: str,
    word: str,
) -> str:
    """A status's icon, stroked as the canvas strokes it (ink: the legend's
    color, not the status's accent)."""
    icon = spec.get("icon")
    if isinstance(icon, Mapping):
        path = icon.get("path")
    else:
        statuses = ICONS["statuses"]
        path = statuses.get(icon or name, statuses["dot"])
    body = (
        f'<path d="{path}" fill="none" stroke="{color}" stroke-width="1.6" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    return _svg(size, size, "0 0 14 14", body, word)


def mark_chip(
    spec: Mapping[str, Any],
    *,
    size: float,
    color: str,
    word: str,
) -> str:
    """A mark's chip, as the canvas draws it above a node: its word in a
    pill, bordered in its outline color (else the legend's), dashed if
    it's dashed, struck through if it strikes."""
    height = GEOMETRY["chips"]["height"]
    font = 9.5
    width = text_width(word, size=font, weight="semibold") + 14
    outline = spec.get("outline") or color
    dash = ' stroke-dasharray="3 2"' if spec.get("dash") == "dashed" else ""
    strike = ""
    if spec.get("strike"):
        strike = (
            f'<path d="M5 {height / 2:g} H{width - 5:g}" stroke="{color}" '
            'stroke-width="1"/>'
        )
    body = (
        f'<rect x="0.5" y="0.5" width="{width - 1:g}" height="{height - 1:g}" '
        f'rx="{(height - 1) / 2:g}" fill="none" stroke="{outline}"{dash}/>'
        f'<text x="{width / 2:g}" y="{height / 2:g}" text-anchor="middle" '
        f'dominant-baseline="central" font-size="{font:g}" font-weight="600" '
        'font-family="Inter, system-ui, sans-serif" '
        f'fill="{color}">{escape(word)}</text>{strike}'
    )
    return _svg(
        size * width / height,
        size,
        f"0 0 {width:g} {height:g}",
        body,
        word,
    )


def toggle_icon(
    spec: Mapping[str, Any],
    *,
    size: float,
    color: str,
    word: str,
) -> str:
    """A toggle mark's icon (a mark whose spec says ``toggle``, such as
    "pinned"), filled, as the canvas draws it while it's on."""
    icon = spec.get("icon")
    if isinstance(icon, Mapping):
        path = icon.get("path")
    else:
        icons = ICONS["icons"]
        path = icons.get(icon or "pin", icons["pin"])
    body = (
        f'<path d="{path}" fill="{color}" stroke="{color}" stroke-width="1.5" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    return _svg(size, size, "0 0 14 14", body, word)


def _in_use(graph: Mapping[str, Any]) -> dict[str, list[str]]:
    """The kinds a graph's nodes and edges name, each once, in order."""
    used: dict[str, list[str]] = {section: [] for section in SECTIONS}

    def note(section: str, name: Any) -> None:
        if name is not None and name != "default" and name not in used[section]:
            used[section].append(name)

    for node in graph.get("nodes") or []:
        note("nodes", node.get("kind"))
        note("statuses", node.get("status"))
        for mark in node.get("marks") or []:
            note("marks", mark)
    for edge in graph.get("edges") or []:
        note("edges", edge.get("kind"))
        for mark in edge.get("marks") or []:
            note("marks", mark)
    return used


def legend(
    graph: Mapping[str, Any],
    vocabulary: Vocabulary,
    *,
    size: float = 16,
    color: str = "currentColor",
    in_use: bool = True,
    edge_measure: float | None = None,
    id_prefix: str = "sf-legend",
) -> list[dict[str, str]]:
    """The legend's entries for ``graph`` (a graph prop's value) under
    ``vocabulary``: ``{section, name, word, svg, src}``, ``size`` px tall,
    drawn in ``color``. Kinds the vocabulary lacks are left out (``check()``
    reports them). ``edge_measure`` is the canvas's edge measure, if not its
    default; ``id_prefix`` keeps the drawings' mask ids apart from others on
    the page."""
    if edge_measure is None:
        edge_measure = GEOMETRY["measures"]["edge"]
    names: Mapping[str, Iterable[str]]
    if in_use:
        names = _in_use(graph)
    else:
        names = {
            section: [name for name in vocabulary[section] if name != "default"]
            for section in SECTIONS
        }
    entries: list[dict[str, str]] = []
    for section in SECTIONS:
        kinds = vocabulary[section]
        for name in names[section]:
            if name not in kinds:
                continue
            spec = kinds[name]
            word = str(spec.get("label") or name)
            if section == "nodes":
                svg = node_mark(
                    spec,
                    size=size,
                    color=color,
                    mask_id=f"{id_prefix}-{len(entries)}",
                    word=word,
                )
            elif section == "edges" and spec.get("outline") is True:
                svg = outlined_edge_sample(
                    spec,
                    size=size,
                    color=color,
                    edge_measure=edge_measure,
                    word=word,
                    mask_id=f"{id_prefix}-{len(entries)}",
                )
            elif section == "edges":
                svg = edge_sample(
                    spec,
                    size=size,
                    color=color,
                    edge_measure=edge_measure,
                    word=word,
                )
            elif section == "statuses":
                svg = status_icon(name, spec, size=size, color=color, word=word)
            elif spec.get("toggle"):
                svg = toggle_icon(spec, size=size, color=color, word=word)
            else:
                svg = mark_chip(spec, size=size, color=color, word=word)
            entries.append(
                {
                    "section": section,
                    "name": name,
                    "word": word,
                    "svg": svg,
                    "src": "data:image/svg+xml," + quote(svg),
                },
            )
    return entries

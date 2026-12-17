"""Reflow: closing a collapsed container's space along the flow, as the canvas
does (its ``reflow`` prop), worked out the same way in Python.

The app lays its graph out with every container expanded. A container shown
collapsed (by a person, or by the app's ``level``) gives up room along the
flow; everything beyond its far edge moves back toward it, together, as far
as it can: at most the room given up, and never closer to a node that
stayed than the reflow gap (``reflowGap``; by default the smallest gap
along the flow between neighbors in the app's own layout). Columns stay
columns, and nothing that moves can land on something that didn't.

Positions depend only on which containers are collapsed, never on the order
they were collapsed in: each is worked out from the app's positions, the
containers taken in flow order. Collapsing then expanding returns exactly.

Only top-level nodes move (a container's children move with it); levels
that zoom gives (cards compact when zoomed out) never reflow. A glyph's
label counts as part of its room.

    graph.reflowed({"task": "compact"})  # {"verify": {"x": 520, "y": 40}, ...}
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from siftflo import geometry
from siftflo.presets import Vocabulary

FLOWS = ("right", "down", "none")
# The reflow gap when the app's layout has no neighbors to learn it from.
FALLBACK_GAP = 24.0
# Coordinates closer than this are the same (they're floats, after shifts).
EPSILON = 0.5

Room = tuple[float, float, float, float]  # left, top, width, height


def node_room(
    node: Mapping[str, Any],
    vocabulary: Vocabulary,
    *,
    level: str | None = None,
    ring: float | None = None,
) -> Room:
    """The room a node takes where the app placed it: its box at `level`, a
    glyph's label outside it, and its marks' chips above it, as (left, top,
    width, height). Chips are counted at the node's width (their words'
    widths are the font's)."""
    left, top, width, height = _box_with_label(node, vocabulary, level, ring)
    known = vocabulary.get("marks", {})
    if any(name in known and name != "default" for name in node.get("marks") or []):
        above = geometry.GEOMETRY["chips"]["height"] + geometry.GEOMETRY["chips"]["gap"]
        return left, top - above, width, height + above
    return left, top, width, height


def _box_with_label(
    node: Mapping[str, Any],
    vocabulary: Vocabulary,
    level: str | None,
    ring: float | None,
) -> Room:
    width, height = geometry.node_size(node, vocabulary, level=level, ring=ring)
    position = node.get("position") or {"x": 0, "y": 0}
    x, y = position.get("x", 0), position.get("y", 0)
    if geometry.node_shape(node, vocabulary) == "glyph":
        left, top = x - width / 2, y - height / 2  # a glyph is placed by center
    else:
        left, top = x, y
    label = geometry.label_box(node, vocabulary, level=level, ring=ring)
    if label is None:
        return left, top, width, height
    center_x, center_y = left + width / 2, top + height / 2
    label_left = center_x + label["x"]
    label_top = center_y + label["y"]
    right = max(left + width, label_left + label["width"])
    bottom = max(top + height, label_top + label["height"])
    left, top = min(left, label_left), min(top, label_top)
    return left, top, right - left, bottom - top


def _along(room: Room, flow: str) -> tuple[float, float]:
    """A room's start and size along the flow."""
    return (room[0], room[2]) if flow == "right" else (room[1], room[3])


def _across(room: Room, flow: str) -> tuple[float, float]:
    """A room's start and size across the flow."""
    return (room[1], room[3]) if flow == "right" else (room[0], room[2])


def _overlap_across(first: Room, second: Room, flow: str) -> bool:
    start, size = _across(first, flow)
    other_start, other_size = _across(second, flow)
    return start < other_start + other_size - EPSILON and other_start < (
        start + size - EPSILON
    )


def top_level(
    nodes: Sequence[Mapping[str, Any]],
    vocabulary: Vocabulary,
) -> list[Mapping[str, Any]]:
    """The nodes reflow moves: those not inside a container (a parent that
    isn't a container is drawn on its own, so its child is top-level), the
    first of any sharing an id."""
    seen: set[str] = set()
    unique = []
    for node in nodes:
        key = node.get("id")
        if key is None or str(key) in seen:
            continue
        seen.add(str(key))
        unique.append(node)
    containers = {
        str(node["id"])
        for node in unique
        if geometry.node_shape(node, vocabulary) == "container"
    }
    return [
        node
        for node in unique
        if node.get("parent") is None or str(node["parent"]) not in containers
    ]


def default_gap(
    nodes: Sequence[Mapping[str, Any]],
    vocabulary: Vocabulary,
    *,
    flow: str = "right",
    ring: float | None = None,
) -> float:
    """The smallest gap along the flow between neighbors (nodes level with
    each other across it) in the app's layout, every container expanded."""
    rooms = [_laid_out(node, vocabulary, ring) for node in top_level(nodes, vocabulary)]
    smallest = None
    for first in rooms:
        start, size = _along(first, flow)
        for second in rooms:
            other_start, _ = _along(second, flow)
            gap = other_start - (start + size)
            if (
                first is second
                or gap <= EPSILON
                or not _overlap_across(first, second, flow)
            ):
                continue
            smallest = gap if smallest is None else min(smallest, gap)
    return FALLBACK_GAP if smallest is None else smallest


def _laid_out(
    node: Mapping[str, Any], vocabulary: Vocabulary, ring: float | None
) -> Room:
    """A node's room as the app laid it out: a container expanded."""
    container = geometry.node_shape(node, vocabulary) == "container"
    return node_room(node, vocabulary, level="full" if container else None, ring=ring)


def reflow(
    nodes: Sequence[Mapping[str, Any]],
    vocabulary: Vocabulary,
    levels: Mapping[str, str] | None = None,
    *,
    flow: str = "right",
    gap: float | None = None,
    ring: float | None = None,
) -> dict[str, dict[str, float]]:
    """The positions the canvas gives the nodes that move, {id: {x, y}} (a
    glyph's center, a card's top-left corner, as the app places them), for
    `levels` (a person's choices, {id: level}, over each node's own
    `level`). Nodes that stay are left out."""
    if flow not in FLOWS:
        raise ValueError(f"a flow is one of {', '.join(FLOWS)}; not {flow!r}")
    if flow == "none":
        return {}
    chosen = dict(levels or {})
    placed = top_level(nodes, vocabulary)

    def level_of(node: Mapping[str, Any]) -> str:
        return chosen.get(str(node["id"])) or node.get("level") or "full"

    gap = default_gap(placed, vocabulary, flow=flow, ring=ring) if gap is None else gap
    rooms = {
        str(node["id"]): node_room(node, vocabulary, level=level_of(node), ring=ring)
        for node in placed
    }
    full = {str(node["id"]): _laid_out(node, vocabulary, ring) for node in placed}
    collapsed = sorted(
        (
            node
            for node in placed
            if geometry.node_shape(node, vocabulary) == "container"
            and level_of(node) != "full"
        ),
        key=lambda node: (
            _along(full[str(node["id"])], flow)[0],
            _across(full[str(node["id"])], flow)[0],
            str(node["id"]),
        ),
    )
    shift = dict.fromkeys(rooms, 0.0)

    def moved_room(key: str) -> Room:
        left, top, width, height = rooms[key]
        if flow == "right":
            return left + shift[key], top, width, height
        return left, top + shift[key], width, height

    for container in collapsed:
        key = str(container["id"])
        start = _along(moved_room(key), flow)[0]
        far_edge = start + _along(full[key], flow)[1]  # where it ended, expanded
        freed = _along(full[key], flow)[1] - _along(rooms[key], flow)[1]
        if freed <= EPSILON:
            continue
        beyond = [
            other
            for other in rooms
            if other != key and _along(moved_room(other), flow)[0] >= far_edge - EPSILON
        ]
        stayed = [other for other in rooms if other not in beyond]
        limit = freed
        for mover in beyond:
            mover_room = moved_room(mover)
            mover_start = _along(mover_room, flow)[0]
            for still in stayed:
                still_room = moved_room(still)
                still_start, still_size = _along(still_room, flow)
                still_end = still_start + still_size
                if still_end > mover_start + EPSILON:
                    continue  # not before it along the flow
                if _overlap_across(mover_room, still_room, flow):
                    limit = min(limit, mover_start - still_end - gap)
        step = max(limit, 0.0)
        for mover in beyond:
            shift[mover] -= step

    moved = {}
    for node in placed:
        key = str(node["id"])
        if abs(shift[key]) <= 1e-9:
            continue
        position = node.get("position") or {"x": 0, "y": 0}
        x, y = position.get("x", 0), position.get("y", 0)
        if flow == "right":
            moved[key] = {"x": x + shift[key], "y": y}
        else:
            moved[key] = {"x": x, "y": y + shift[key]}
    return moved

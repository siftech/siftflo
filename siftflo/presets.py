"""siftflo's presets: vocabularies of node, port, and edge kinds to start from.

A vocabulary is six sections, ``nodes``, ``ports``, ``edges``,
``callouts``, ``statuses``, and ``marks``, each a dict from a kind's name to
its spec (how that kind looks). An app picks a
preset by name (``Flow(preset="provenance")``) and adds or changes kinds of
its own (``Flow(vocabulary={...})``), merged over the preset's as
:func:`extend` merges them. The browser merges the same way, from the same
file (``presets.json``), so what Python reads here is what the canvas draws.

Node kinds: ``shape`` ("card", "glyph", or "container"), ``family`` ("doing", "known", or
"judged": a glyph's outline and a card's badge), ``icon`` (a built-in name,
or ``{"path": "..."}`` in a 14 x 14 box), ``picture`` ("round" for agents,
"square" for records), ``border`` ("solid" or "dashed"), ``width`` (a card's,
in px), ``size`` ("small": a glyph's shape and icon at two thirds, for minor
nodes such as waypoints; pictures keep their size), ``titleLines`` (the most
lines its title wraps to; one by default), ``label`` (its word in a
legend; else its name), and ``portSpacing`` (a container's: "top", its
border ports run down from below its header, the default; or "even",
spread along each side).

Port kinds: ``shape`` ("dot", "square", "diamond", or "none"), ``fill`` and
``stroke`` (a color, a theme name such as "ink" or "muted", "data" for the
node's own color, or "none" for hollow), ``size`` (px).

Edge kinds: ``dash`` ("dashed", "dotted", or an SVG dash pattern),
``opacity``, ``mid`` ("chevron"), ``end`` ("arrow", "bar", or "circle"),
``outline`` (true: drawn as a band in the card's color, its rims and a
hollow head at its end in the edge's color; its ``mid`` and ``end`` not
drawn: the provenance preset's ``generation`` and ``alternative``),
``weight`` (a multiple of the edge width), ``takesColor`` (false for
edges that carry no confidence, which stay the theme's edge color), and
``join`` ("any": edges of the kind arriving at one port are alternatives,
an arc drawn across them), ``labels`` ("always", "hover", or "off": the
kind's labels shown so, over the canvas's ``edgeLabels``), and ``label`` (its
word in a legend; else its name).

A ``size``, ``labels``, or ``outline`` outside its choices is reported by
``check()`` (as
the canvas reports it: once, for its kind) and drawn as if unset.

Callout kinds: ``icon`` (as a node kind's) and ``accent`` (a color or a
theme name), who wrote a note; ``label``, a name for its byline when the
callout gives no ``author``.

Statuses (how a node is doing): ``icon`` (a built-in name: "pending",
"running", "done", "failed", "blocked", "skipped", or "dot"; or
``{"path": "..."}``), ``label`` (its word), and ``accent`` (a color, only
when the app wants one: a status is ink, its shape saying it, since a
card's border may already be a confidence).

Marks (set apart without changing what a node or edge means: new,
proposed, removed, ...): ``label`` (its word, on its chip), ``outline`` (a
color for its chip's border and its edge halo; else quiet), ``dash``
("dashed"), and ``strike`` (true: a line through a card's title, an x
across an edge). A mark with ``toggle`` (true) is a person's to set, such as
"pinned": offered on every node as a button (in a card's title row, at a
glyph's lower right) with its ``icon`` (a built-in name, "pin" by default,
or ``{"path": ...}``), filled while on, and its ``offer`` (the button's word
while off, "Pin"; else its label). See :func:`siftflo.geometry.toggle_marks`.
"""

from __future__ import annotations

import copy
import json
from importlib import resources
from typing import Any

SECTIONS = ("nodes", "ports", "edges", "callouts", "statuses", "marks")

Vocabulary = dict[str, dict[str, dict[str, Any]]]


def _load() -> dict[str, Vocabulary]:
    text = resources.files("siftflo").joinpath("presets.json").read_text("utf-8")
    return json.loads(text)


PRESETS: dict[str, Vocabulary] = _load()

# The two presets by name, for extending: each a fresh copy, so an app
# changing its own can't change siftflo's.
WORKFLOW: Vocabulary = copy.deepcopy(PRESETS["workflow"])
PROVENANCE: Vocabulary = copy.deepcopy(PRESETS["provenance"])


def preset(name: str) -> Vocabulary:
    """A copy of the preset named `name` ("workflow" or "provenance")."""
    if name not in PRESETS:
        known = ", ".join(sorted(PRESETS))
        raise KeyError(f"no preset named {name!r}; siftflo has: {known}")
    return copy.deepcopy(PRESETS[name])


def extend(base: Vocabulary, overrides: Vocabulary | None = None) -> Vocabulary:
    """`base` with `overrides` merged over it, two levels deep, as the canvas
    merges an app's vocabulary over its preset: each section keeps the base's
    kinds; each kind the overrides name is the base's spec with the
    override's fields over it; a kind set to None is removed. Every section
    keeps a "default" kind. Neither argument is changed.

    >>> mine = extend(PROVENANCE, {"ports": {"weighs": {"shape": "diamond"}}})
    >>> mine["ports"]["weighs"]
    {'shape': 'diamond'}
    """
    merged: Vocabulary = {}
    changes_by_section = overrides or {}
    unknown = set(changes_by_section) - set(SECTIONS)
    if unknown:
        raise KeyError(
            f"a vocabulary has sections {', '.join(SECTIONS)}; "
            f"not {', '.join(sorted(unknown))}",
        )
    for section in SECTIONS:
        kinds = copy.deepcopy(base.get(section, {}))
        for name, spec in (changes_by_section.get(section) or {}).items():
            if spec is None:
                kinds.pop(name, None)
            else:
                kinds[name] = {**kinds.get(name, {}), **copy.deepcopy(spec)}
        kinds.setdefault("default", {})
        merged[section] = kinds
    return merged

"""Wrapping a node's text into lines, the same way the canvas does.

A title, a description, or a note that wraps has to be measured, and how a
line wraps depends on the font, which Python can't see. So neither side
asks the font: both wrap with the same table of character widths
(``text.json``, the widest of the theme's fonts, with a margin), the same
word-by-word rule, and the same arithmetic, and the canvas draws exactly
the lines computed here. A card's height is then known in Python before the
browser draws it, and nothing moves when the page's font loads. A line the
real font runs wider than its estimate is cut off with "…" (the table
leans wide, so that's rare); the full text is the node's tooltip.

The canvas's own copy of this is ``src/flow/text.js``: change both, or a
browser test (``test_text_in_browser``) says they disagree.
"""

from __future__ import annotations

import json
import re
from importlib import resources
from typing import Any

WIDTHS: dict[str, Any] = json.loads(
    resources.files("siftflo").joinpath("text.json").read_text("utf-8"),
)

# Words are split at spaces, tabs, and line breaks only (a no-break space
# keeps its words together), the same characters text.js splits at.
_SPACES = re.compile(r"[ \t\n\r]+")
ELLIPSIS = "…"


def text_width(text: str, *, size: float, weight: str = "regular") -> float:
    """A line's width in px at font ``size``: its characters' advances, in
    order (the canvas adds them in the same order, so the sums agree)."""
    table = WIDTHS[weight]
    default = WIDTHS["default"]
    total = 0.0
    for character in text:
        total += table.get(character, default)
    return total * size


def wrap_text(
    text: str | None,
    width: float,
    *,
    size: float,
    weight: str = "regular",
    max_lines: int,
) -> tuple[list[str], bool]:
    """``text`` as at most ``max_lines`` lines of at most ``width`` px, and
    whether any was cut. Words go on a line while they fit; a word wider
    than a whole line is broken where it must be. Past the last line, the
    last one ends in "…"."""
    words = [word for word in _SPACES.split(text or "") if word]
    if not words or max_lines < 1:
        return [], False

    def fits(line: str) -> bool:
        return text_width(line, size=size, weight=weight) <= width

    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}" if current else word
        if fits(candidate):
            current = candidate
            continue
        if current:
            lines.append(current)
        # A word too wide for any line is broken where it must be, keeping
        # at least one character a line so it always ends.
        while not fits(word) and len(word) > 1:
            cut = 1
            while cut < len(word) - 1 and fits(word[: cut + 1]):
                cut += 1
            lines.append(word[:cut])
            word = word[cut:]
        current = word
    if current:
        lines.append(current)
    if len(lines) <= max_lines:
        return lines, False
    lines = lines[:max_lines]
    last = lines[-1]
    while last and not fits(last + ELLIPSIS):
        last = last[:-1]
    lines[-1] = last.rstrip(" ") + ELLIPSIS
    return lines, True

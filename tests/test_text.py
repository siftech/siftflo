"""0.8.0, in Python: text wrapped into lines the canvas draws as they are
(titles to their titleLines, descriptions, notes), cards and container
headers sized by those lines. A browser test holds the canvas to the same
lines and sizes (tests/browser/test_text_in_browser.py)."""

import pytest

from siftflo import WorkflowGraph, row
from siftflo.geometry import GEOMETRY
from siftflo.text import ELLIPSIS, WIDTHS, text_width, wrap_text

CARD = GEOMETRY["card"]
LINE = CARD["titleRow"]["line"]
DESCRIPTION = CARD["description"]


def test_widths_lean_wide_and_count_unknown_characters_as_an_em():
    # The table is the widest of its fonts with a margin: a W is wider
    # than an i, and nothing listed is narrower than a space would be.
    regular = WIDTHS["regular"]
    assert regular["W"] > regular["i"] > 0
    assert WIDTHS["semibold"]["W"] >= regular["W"]
    assert text_width("日", size=10) == 10 * WIDTHS["default"]
    # Widths add up in order, one character at a time.
    assert text_width("ab", size=12) == (regular["a"] + regular["b"]) * 12


def test_words_go_on_a_line_while_they_fit():
    one_word = text_width("word", size=10)
    lines, cut = wrap_text("word word word", one_word * 2.5, size=10, max_lines=5)
    assert lines == ["word word", "word"]
    assert not cut


def test_a_word_wider_than_a_line_is_broken_where_it_must_be():
    width = text_width("WWWW", size=10)
    lines, cut = wrap_text("WWWWWWWWWW", width, size=10, max_lines=5)
    assert lines == ["WWWW", "WWWW", "WW"]
    assert not cut


def test_past_its_last_line_text_ends_in_an_ellipsis():
    width = text_width("word word", size=10)
    lines, cut = wrap_text("word " * 10, width, size=10, max_lines=2)
    assert cut
    assert len(lines) == 2
    assert lines[-1].endswith(ELLIPSIS)
    assert text_width(lines[-1], size=10) <= width


def test_spaces_tabs_and_breaks_separate_words_but_a_no_break_space_doesnt():
    lines, _ = wrap_text("a\tb\nc  d", 1000, size=10, max_lines=1)
    assert lines == ["a b c d"]
    narrow = text_width("x", size=10) * 2
    lines, _ = wrap_text("x\u00a0y z", narrow * 1.6, size=10, max_lines=5)
    assert lines[0] == "x\u00a0y"


def test_nothing_to_wrap():
    assert wrap_text("", 100, size=10, max_lines=3) == ([], False)
    assert wrap_text(None, 100, size=10, max_lines=3) == ([], False)
    assert wrap_text("   ", 100, size=10, max_lines=3) == ([], False)


STATEMENT = (
    "Northland forces shelled the Easthaven grain depot on the night of the "
    "ceasefire announcement"
)


def test_a_title_in_lines_makes_its_row_taller_by_a_line_each():
    graph = WorkflowGraph()
    graph.add_card("one", kind="task", title=STATEMENT)
    graph.add_card("four", kind="task", title=STATEMENT, title_lines=4)
    assert graph.node_text("one")["title"] is None  # one line: cut by the browser
    lines = graph.node_text("four")["title"]
    assert 1 < len(lines) <= 4
    one_height = graph.node_size("one")[1]
    assert graph.node_size("four")[1] == one_height + (len(lines) - 1) * LINE


def test_a_kind_s_title_lines_and_width():
    class Claims(WorkflowGraph):
        vocabulary = {
            "nodes": {"statement": {"shape": "card", "titleLines": 4, "width": 300}},
        }

    graph = Claims()
    graph.add_card("wide", kind="statement", title=STATEMENT)
    graph.add_card("narrow", kind="statement", title=STATEMENT, width=200)
    assert len(graph.node_text("wide")["title"]) < len(
        graph.node_text("narrow")["title"]
    )


def test_the_status_slot_is_kept_whatever_its_style():
    graph = WorkflowGraph()
    title = "i " * 200  # fine-grained, so 20 px shows in the first line
    graph.add_card("plain", kind="task", title=title, title_lines=4)
    graph.add_card("status", kind="task", title=title, title_lines=4, status="done")
    plain = graph.node_text("plain")["title"]
    with_status = graph.node_text("status")["title"]
    assert len(plain[0]) > len(with_status[0])


def test_a_description_beneath_the_title_up_to_three_lines():
    graph = WorkflowGraph()
    graph.add_card("bare", kind="task", inputs=[row("q")])
    graph.add_card("short", kind="task", inputs=[row("q")], description="Finds it.")
    graph.add_card("long", kind="task", inputs=[row("q")], description="words " * 60)
    bare = graph.node_size("bare")[1]
    # Rows follow, so a rule does too (0.11.0), as between inputs and outputs.
    rule = CARD["dividerAbove"] + CARD["dividerLine"] + CARD["dividerBelow"]
    assert graph.node_size("short")[1] == bare + DESCRIPTION["line"] + rule
    text = graph.node_text("long")
    assert len(text["description"]) == DESCRIPTION["lines"]
    assert text["cut"]["description"]
    assert graph.node_size("long")[1] == (
        bare + DESCRIPTION["lines"] * DESCRIPTION["line"] + rule
    )


def test_compact_shows_the_title_alone():
    graph = WorkflowGraph()
    graph.add_card(
        "card",
        kind="task",
        title=STATEMENT,
        title_lines=3,
        description="hidden",
        note="hidden",
        level="compact",
    )
    text = graph.node_text("card")
    assert text["description"] == [] and text["note"] == []
    border = CARD["border"]["solid"]
    rows = len(text["title"])
    assert graph.node_size("card")[1] == CARD["title"] + (rows - 1) * LINE + 2 * border


def test_a_note_takes_the_lines_it_wraps_to():
    graph = WorkflowGraph()
    graph.add_card("bare", kind="task")
    graph.add_card("one", kind="task", note="short")
    graph.add_card("many", kind="task", note="words " * 80)
    bare = graph.node_size("bare")[1]
    assert graph.node_size("one")[1] == bare + CARD["notePad"] + CARD["noteLine"]
    assert graph.node_size("many")[1] == (
        bare + CARD["notePad"] + CARD["noteLines"] * CARD["noteLine"]
    )


def test_a_container_s_header_at_its_width():
    graph = WorkflowGraph()
    graph.add_container("plain", kind="group", title="Group", width=420)
    graph.add_container(
        "described",
        kind="group",
        title="Check sources against the official account of the night",
        title_lines=2,
        width=420,
        description="Finds independent reports and weighs them, source by source.",
    )
    graph.add_container(
        "narrow",
        kind="group",
        title="Group",
        width=260,
        description="Finds independent reports and weighs them, source by source.",
    )
    border = 1
    assert graph.header_height("plain") == border + CARD["title"] + CARD["titleGap"]
    described = graph.node_text("described")
    assert graph.header_height("described") == (
        border
        + CARD["title"]
        + (len(described["title"]) - 1) * LINE
        + CARD["titleGap"]
        + len(described["description"]) * DESCRIPTION["line"]
        + DESCRIPTION["below"]
    )
    # Narrower, the same description takes more lines.
    assert graph.header_height("narrow") > graph.header_height("plain")
    assert len(graph.node_text("narrow")["description"]) >= len(
        graph.node_text("described")["description"],
    )


@pytest.mark.parametrize("builder", ["add_card", "add_container"])
def test_builders_write_description_and_title_lines(builder):
    graph = WorkflowGraph()
    kind = "task" if builder == "add_card" else "group"
    getattr(graph, builder)("node", kind=kind, description="what", title_lines=2)
    assert graph.node("node")["description"] == "what"
    assert graph.node("node")["titleLines"] == 2


def test_a_glyph_s_description_is_its_tooltip_and_takes_no_room():
    graph = WorkflowGraph()
    graph.add_glyph("bare", kind="value")
    graph.add_glyph("described", kind="value", description="the depot's capacity")
    assert graph.node("described")["description"] == "the depot's capacity"
    assert graph.node_size("described") == graph.node_size("bare")

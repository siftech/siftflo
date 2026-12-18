"""0.10.0, in Python: attention() builds the groups the canvas's
`highlighted` takes (whose attention is on which nodes). A browser test
holds the canvas's rings and faces to them
(tests/browser/test_attention_in_browser.py)."""

import doctest

import siftflo.graph
from siftflo import attention


def test_a_group_carries_only_what_was_given():
    assert attention(["a", "b"]) == {"ids": ["a", "b"]}
    assert attention(
        ["a"],
        color="#2f8f8f",
        label="Assistant",
        icon="work",
    ) == {"ids": ["a"], "color": "#2f8f8f", "label": "Assistant", "icon": "work"}
    assert attention(["a"], label="Ben Ortiz", initials="BO")["initials"] == "BO"


def test_the_person_s_own_pointing_has_no_face():
    assert attention(["a"], color="#a000aa", face=False) == {
        "ids": ["a"],
        "color": "#a000aa",
        "face": False,
    }


def test_ids_are_strings_as_the_canvas_names_nodes():
    assert attention([1, "b"])["ids"] == ["1", "b"]


def test_the_docstring_s_example():
    failures, _ = doctest.testmod(siftflo.graph, verbose=False)
    assert failures == 0

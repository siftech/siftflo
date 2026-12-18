"""0.8.0 in a Dash app: titles, descriptions, and notes drawn as exactly
the lines Python works out (siftflo.text), cards and container headers at
Python's sizes, and no line running past its box in the stack's fonts."""

import random

import pytest
from dash import html

from siftflo import Flow, WorkflowGraph, row

STATEMENT = (
    "Northland forces shelled the Easthaven grain depot on the night of the "
    "ceasefire announcement"
)
PIECES = [
    "the",
    "ceasefire",
    "Easthaven",
    "WWWWWWWWWWWWWWWWWWWWWWWWWW",
    "naïve",
    "“quoted”",
    "x\u00a0y",
    "日本語のテキスト",
    "supercalifragilisticexpialidocious",
    "—",
]

DRAWN = """() => Object.fromEntries(
    [...document.querySelectorAll('#flow .react-flow__node')].map((node) => {
        const lines = (selector) => [
            ...node.querySelectorAll(`${selector} .sf-line`),
        ].map((line) => line.textContent);
        const box = node.firstElementChild.getBoundingClientRect();
        return [node.dataset.id, {
            title: lines('.sf-title-lines'),
            description: lines('.sf-description'),
            note: lines('.sf-note'),
            width: box.width,
            height: box.height,
        }];
    }),
)"""


def sample():
    class Claims(WorkflowGraph):
        vocabulary = {
            "nodes": {
                "statement": {
                    "shape": "card",
                    "family": "judged",
                    "titleLines": 4,
                    "width": 300,
                },
            },
        }

    graph = Claims()
    graph.add_card(
        "statement",
        kind="statement",
        title=STATEMENT,
        status="done",
        description="A statement under test, from sources that disagree.",
        inputs=[row("supports", "2")],
        note="Two of the three sources are state media.",
        at=(20, 20),
    )
    graph.add_card(
        "compact",
        kind="task",
        title="Search for independent reports",
        title_lines=2,
        description="not shown at compact",
        level="compact",
        at=(360, 20),
    )
    graph.add_container(
        "group",
        kind="group",
        title="Check sources against the official account of the night",
        title_lines=2,
        width=420,
        height=220,
        description="Finds independent reports and weighs them, source by source.",
        at=(20, 320),
    )
    # Random texts, as hard as the table's edges: long words, accents,
    # no-break spaces, characters outside it.
    rng = random.Random(7)
    for index in range(16):
        words = [rng.choice(PIECES) for _ in range(rng.randint(1, 20))]
        graph.add_card(
            f"random{index}",
            kind="task",
            title=" ".join(words[:10]),
            title_lines=rng.randint(1, 4),
            description=" ".join(words[2:]),
            note=" ".join(reversed(words)),
            width=rng.choice([180, 220, 333]),
            at=(500 + (index % 4) * 360, (index // 4) * 260),
        )
    return graph


@pytest.mark.parametrize("font", ["Inter", "Arial"])
def test_lines_and_sizes_are_python_s(serve, page, font):
    graph = sample()
    layout = html.Div(
        [
            Flow(
                graph,
                id="flow",
                fitView=False,
                style={"height": 1100, "--sf-font": font},
            ),
        ],
    )
    page.goto(serve(layout))
    page.wait_for_selector('#flow .react-flow__node[data-id="statement"] .sf-line')
    drawn = page.evaluate(DRAWN)
    for node, seen in drawn.items():
        if node == "group":
            continue  # a container's area is the app's; its header is below
        text = graph.node_text(node)
        assert seen["title"] == (text["title"] or []), node
        assert seen["description"] == text["description"], node
        assert seen["note"] == text["note"], node
        width, height = graph.node_size(node)
        assert abs(seen["width"] - width) <= 1, node
        assert abs(seen["height"] - height) <= 1, node
    # The container's header ends where Python says its children begin.
    header = page.evaluate(
        """() => {
            const box = document.querySelector('#flow .sf-container');
            const description = box.querySelector('.sf-description');
            const below = parseFloat(getComputedStyle(description).marginBottom);
            return description.getBoundingClientRect().bottom + below
                - box.getBoundingClientRect().top;
        }""",
    )
    assert abs(header - graph.header_height("group")) <= 1
    # No line runs past its box (the table leans wide for the stack).
    overflowing = page.evaluate(
        """() => [...document.querySelectorAll('#flow .sf-line')]
            .filter((line) => line.scrollWidth > line.clientWidth + 0.5)
            .map((line) => line.textContent)""",
    )
    assert overflowing == []
    assert page.errors == []

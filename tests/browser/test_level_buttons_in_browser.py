"""0.12.1 in a Dash app: a node's level buttons stay while the pointer
crosses the gap between the node and them, at a slow hand's pace (they
used to vanish the moment it left the node), and go once it has left both.
"""

from dash import html

from siftflo import Flow, WorkflowGraph, row


def sample():
    # A card with mark chips (its buttons 26 px above it) and one without
    # (6 px), side by side.
    graph = WorkflowGraph(vocabulary={"marks": {"new": {"label": "new"}}})
    graph.add_card(
        "plain",
        kind="task",
        title="Plain",
        at=(40, 120),
        inputs=[row("a", "1")],
    )
    graph.add_card(
        "marked",
        kind="task",
        title="Marked",
        at=(340, 120),
        inputs=[row("a", "1")],
        marks=["new"],
    )
    return graph


def walk(page, start, end, step=2, pause=12):
    """Move the pointer from start to end a couple of pixels at a time, with
    time between: a slow hand, which the gap used to defeat."""
    (start_x, start_y), (end_x, end_y) = start, end
    count = max(1, int(max(abs(end_x - start_x), abs(end_y - start_y)) / step))
    for index in range(1, count + 1):
        page.mouse.move(
            start_x + (end_x - start_x) * index / count,
            start_y + (end_y - start_y) * index / count,
        )
        page.wait_for_timeout(pause)


def test_the_level_buttons_outlast_the_gap(serve, page):
    layout = html.Div([Flow(sample(), id="flow", fitView=False)])
    page.goto(serve(layout))
    page.wait_for_selector('#flow .react-flow__node[data-id="marked"] .sf-card')
    for node in ("plain", "marked"):
        buttons = page.locator(f'.sf-levels[data-id="{node}"]')
        card = page.locator(f'#flow .react-flow__node[data-id="{node}"]')
        box = card.bounding_box()
        start = (box["x"] + box["width"] - 20, box["y"] + 20)
        page.mouse.move(*start)
        buttons.wait_for()
        bar = buttons.bounding_box()
        walk(page, start, (bar["x"] + bar["width"] / 2, bar["y"] + bar["height"] / 2))
        # Past the linger, the pointer on them: they're still there, and work.
        page.wait_for_timeout(400)
        assert buttons.count() == 1, node
        buttons.locator('button[aria-label="Compact detail"]').click()
        page.wait_for_selector(
            f'#flow .react-flow__node[data-id="{node}"] .sf-card.sf-compact',
        )
        # Off both, they go once the linger is up.
        page.mouse.move(5, 5)
        buttons.wait_for(state="detached")
    assert page.errors == []

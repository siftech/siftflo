"""0.6.0 in a Dash app: a node's status in ink (its word on hover, or shown,
or both, or none), marks as chips right-justified above it, check() and the
canvas reporting the same problems, and reflow counting the chips."""

import json

from dash import Input, Output, dcc, html

from siftflo import Flow, WorkflowGraph, row


class AuditGraph(WorkflowGraph):
    vocabulary = {
        "marks": {
            "new": {"label": "new"},
            "proposed": {"label": "proposed", "outline": "#7a5cc7", "dash": "dashed"},
            "removed": {"label": "removed", "strike": True},
        },
        "statuses": {"failed": {"accent": "#c3362b"}},
    }


def audited():
    graph = AuditGraph()
    rows = [row("query", "Lisbon")]
    graph.add_card(
        "plan",
        kind="task",
        title="Plan",
        at=(20, 60),
        inputs=rows,
        status="done",
        marks=["new"],
    )
    graph.add_card(
        "search",
        kind="task",
        title="Search",
        at=(280, 60),
        inputs=rows,
        status="running",
        progress=0.4,
        marks=["proposed", "new"],
    )
    graph.add_card("old", kind="task", title="Old", at=(540, 60), marks=["removed"])
    graph.add_card("rank", kind="task", title="Rank", at=(20, 220), status="failed")
    graph.add_glyph(
        "value", kind="value", title="a value", at=(340, 250), status="done"
    )
    graph.add_edge("plan", "search", marks=["proposed"])
    return graph


def test_statuses_and_marks_are_drawn(serve, page):
    page.goto(
        serve(
            html.Div([Flow(audited(), id="flow", fitView=False, style={"height": 600})])
        )
    )
    page.wait_for_selector('.react-flow__node[data-id="search"] .sf-mark-chip')
    status = page.locator('.react-flow__node[data-id="rank"] .sf-status')
    assert status.get_attribute("aria-label") == "Status: failed"
    assert status.get_attribute("data-word") == "failed"  # shown on hover
    chips = page.locator('.react-flow__node[data-id="search"] .sf-mark-chip')
    assert chips.all_text_contents() == ["proposed", "new"]
    # Right-justified, where the status sits.
    card = page.locator('.react-flow__node[data-id="search"]').bounding_box()
    row_of_chips = page.locator(
        '.react-flow__node[data-id="search"] .sf-mark-chips',
    ).bounding_box()
    assert card["x"] + card["width"] - (row_of_chips["x"] + row_of_chips["width"]) < 12
    assert row_of_chips["y"] + row_of_chips["height"] <= card["y"]
    assert page.locator('.react-flow__node[data-id="old"] .sf-struck').count() == 1
    assert page.locator(".sf-progress").count() == 1
    assert page.locator(".sf-glyph-status").count() == 1
    assert page.errors == []


def test_status_styles(serve, page):
    def register(app):
        @app.callback(Output("flow", "statusStyle"), Input("style", "value"))
        def choose(style):
            return style

    layout = html.Div(
        [
            dcc.RadioItems(["icon", "word", "both", "none"], "icon", id="style"),
            Flow(audited(), id="flow", fitView=False, style={"height": 600}),
        ],
    )
    page.goto(serve(layout, register))
    page.wait_for_selector(".sf-status-icon")
    cards = '.react-flow__node[data-id="plan"] '
    expected = {
        "icon": (1, 0),
        "word": (0, 1),
        "both": (1, 1),
        "none": (0, 0),
    }
    for style, (icons, words) in expected.items():
        page.get_by_role("radio", name=style, exact=True).check()
        page.wait_for_timeout(150)
        assert page.locator(cards + ".sf-status-icon").count() == icons, style
        assert page.locator(cards + "span.sf-status-word").count() == words, style


def test_check_gives_the_canvas_s_problems_for_statuses_and_marks(serve, page):
    graph = audited()
    graph.add_card(
        "odd", kind="task", at=(540, 220), status="sleeping", marks=["shiny"]
    )
    graph.add_edge("odd", "old", marks=["glowing"])

    def register(app):
        @app.callback(
            Output("report", "children"),
            Input("flow", "problems"),
            prevent_initial_call=True,
        )
        def show(problems):
            return json.dumps(problems)

    layout = html.Div(
        [
            Flow(graph, id="flow", fitView=False, style={"height": 600}),
            html.Pre(id="report"),
        ]
    )
    page.goto(serve(layout, register))
    page.wait_for_function("document.querySelector('#report').textContent !== ''")
    assert json.loads(page.locator("#report").text_content()) == graph.check()

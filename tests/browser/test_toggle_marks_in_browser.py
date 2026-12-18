"""0.13.0 in a Dash app: toggle marks (a mark whose spec says `toggle`,
such as "pinned"). Off, the button shows only while its node is hovered;
a click flips it at once, without selecting the node, and reports
toggledMark; a card's size is Python's, pinned or not; and the person's
choice holds until the app sends a different value for it."""

import json

from dash import Input, Output, html

from siftflo import Flow, WorkflowGraph, row

PINNED = {"label": "Pinned", "offer": "Pin", "icon": "pin", "toggle": True}
LONG = "Weigh each independent report against the official account"


def sample(pinned=("on",)):
    graph = WorkflowGraph(vocabulary={"marks": {"pinned": PINNED}})
    for node, at in (("on", (40, 60)), ("off", (320, 60))):
        graph.add_card(
            node,
            kind="task",
            title=LONG,
            title_lines=4,
            at=at,
            inputs=[row("a", "1")],
            status="done",
            marks=["pinned"] if node in pinned else [],
        )
    graph.add_glyph(
        "dot",
        kind="value",
        title="dot",
        at=(660, 120),
        marks=["pinned"] if "dot" in pinned else [],
    )
    return graph


def toggle(page, node):
    return page.locator(f'#flow .react-flow__node[data-id="{node}"] .sf-toggle')


def shown(page, node):
    return toggle(page, node).evaluate(
        "(button) => getComputedStyle(button).visibility === 'visible'",
    )


def test_a_toggle_mark_flips_and_is_reported(serve, page):
    graph = sample()

    def callbacks(app):
        @app.callback(
            Output("report", "children"),
            Input("flow", "toggledMark"),
            Input("flow", "selectedNodes"),
            prevent_initial_call=True,
        )
        def show(toggled, selected):
            return json.dumps({"toggled": toggled, "selected": selected})

    layout = html.Div(
        [
            Flow(graph, id="flow", fitView=False, style={"height": 600}),
            html.Pre(id="report"),
        ],
    )
    page.goto(serve(layout, callbacks))
    page.wait_for_selector('#flow .react-flow__node[data-id="dot"] .sf-glyph')
    page.mouse.move(5, 5)
    # Sizes are Python's, a slot kept in the title row pinned or not.
    for node in ("on", "off"):
        box = page.locator(f'#flow .react-flow__node[data-id="{node}"]').bounding_box()
        width, height = graph.node_size(node)
        assert abs(box["width"] - width) <= 1, node
        assert abs(box["height"] - height) <= 1, node
    # On: shown, pressed. Off: hidden until its node is hovered.
    assert shown(page, "on")
    assert toggle(page, "on").get_attribute("aria-pressed") == "true"
    assert not shown(page, "off")
    page.locator('#flow .react-flow__node[data-id="off"] .sf-card-title').hover()
    assert shown(page, "off")
    assert toggle(page, "off").get_attribute("title") == "Pin"
    # A click flips it, reports it, and doesn't select the node.
    toggle(page, "off").click()
    # The report the toggle sends: the callback runs for either input, and
    # the canvas reports its (empty) selection once drawn, so an earlier
    # report may already be there, with no toggle in it.
    page.wait_for_function(
        """() => {
            const text = document.querySelector('#report').textContent;
            return text !== '' && JSON.parse(text).toggled !== null;
        }""",
    )
    report = json.loads(page.locator("#report").text_content())
    assert report["toggled"]["id"] == "off"
    assert report["toggled"]["mark"] == "pinned"
    assert report["toggled"]["on"] is True
    assert "off" not in (report["selected"] or [])  # the click selected nothing
    page.mouse.move(5, 5)
    assert shown(page, "off")
    assert toggle(page, "off").get_attribute("aria-pressed") == "true"
    # A glyph's: on a disc at its lower right, shown on hover.
    assert not shown(page, "dot")
    page.locator('#flow .react-flow__node[data-id="dot"] .sf-glyph').hover()
    toggle(page, "dot").click()
    page.mouse.move(5, 5)
    page.wait_for_function(
        """() => document.querySelector(
            '#flow .react-flow__node[data-id="dot"] .sf-toggle',
        ).getAttribute('aria-pressed') === 'true'""",
    )
    assert page.errors == []


def test_a_person_s_choice_holds_until_the_app_changes_the_mark(serve, page):
    # The app's graph comes from a store a button changes: first as at the
    # start, then with "off" pinned and "on" not (the app caught up, and
    # changed "on"), then with neither.
    graphs = [
        sample(pinned=("on",)),
        sample(pinned=("on",)),
        sample(pinned=("off",)),
        sample(pinned=()),
    ]

    def callbacks(app):
        @app.callback(
            Output("flow", "graph"),
            Input("next", "n_clicks"),
            prevent_initial_call=True,
        )
        def send(clicks):
            return graphs[min(clicks, len(graphs) - 1)]

    layout = html.Div(
        [
            html.Button("next", id="next"),
            Flow(graphs[0], id="flow", fitView=False, style={"height": 600}),
        ],
    )
    page.goto(serve(layout, callbacks))
    page.wait_for_selector('#flow .react-flow__node[data-id="off"] .sf-card')

    def pressed(node):
        return toggle(page, node).get_attribute("aria-pressed") == "true"

    page.locator('#flow .react-flow__node[data-id="off"] .sf-card-title').hover()
    toggle(page, "off").click()
    assert pressed("off")
    # The same graph again: the app hasn't caught up; the choice holds.
    page.locator("#next").click()
    page.wait_for_timeout(300)
    assert pressed("off") and pressed("on")
    # The app pins "off" and unpins "on": shown as sent.
    page.locator("#next").click()
    page.wait_for_function(
        """() => document.querySelector(
            '#flow .react-flow__node[data-id="on"] .sf-toggle',
        ).getAttribute('aria-pressed') === 'false'""",
    )
    assert pressed("off")
    # Then the app unpins "off": the person's choice was dropped once the
    # app's value changed, so the app's is shown.
    page.locator("#next").click()
    page.wait_for_function(
        """() => document.querySelector(
            '#flow .react-flow__node[data-id="off"] .sf-toggle',
        ).getAttribute('aria-pressed') === 'false'""",
    )
    assert page.errors == []

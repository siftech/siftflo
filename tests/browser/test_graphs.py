"""0.3.0 in a Dash app: graphs built in Python, checked in Python as the
canvas checks them, returned from callbacks as they are, their nodes' and
edges' data sent back with clicks, and the canvas's words in another
language."""

import json

from dash import Input, Output, html

from siftflo import Flow, ProvenanceGraph, row


class RatesGraph(ProvenanceGraph):
    """An app's kinds over the provenance preset."""

    vocabulary = {"edges": {"cites": {"dash": "dotted", "takesColor": False}}}


def payback():
    """A small graph, with the app's own data on a node and an edge."""
    graph = RatesGraph()
    graph.add_glyph(
        "rate",
        kind="value",
        title="energy rate",
        at=(60, 80),
        data={"record": 7},
    )
    graph.add_card(
        "claim",
        kind="claim",
        title="Payback ≤ 10 yr",
        at=(260, 40),
        inputs=[row("supports", "the rate", kind="supports")],
        data={"claim": "c-12"},
    )
    graph.add_edge("rate", "claim", target_port="supports", data={"link": 1})
    return graph


def broken():
    """A graph with one of each problem the canvas reports."""
    graph = payback()
    graph.add_card("odd", kind="claim", inputs=[row("x", kind="nonesuch")])
    graph.add_glyph("rate", kind="value")  # a duplicate
    graph.add_glyph("strange", kind="wobbly")
    graph.add_glyph("child", kind="value", parent="rate")  # not a container
    graph.add_edge("rate", "claim", target_port="nowhere")
    graph.add_edge("ghost", "claim")
    graph.add_edge("rate", "claim", kind="wiggly")
    graph.add_edge("rate", "claim", kind="cites", id="rate:out->claim:in")
    graph.add_callout("note", "about nothing", on="nobody")
    graph.add_callout("tip", "about the rate", on="rate", kind="gossip")
    return graph


def layout(graph, **props):
    return html.Div(
        [
            Flow(graph, id="flow", style={"height": 600}, fitView=False, **props),
            html.Button("more", id="more"),
            html.Pre(id="report"),
        ],
    )


def watching(*props):
    def register(app):
        @app.callback(
            Output("report", "children"),
            [Input("flow", prop) for prop in props],
            prevent_initial_call=True,
        )
        def show(*values):
            return json.dumps(dict(zip(props, values, strict=True)))

    return register


def reported(page):
    page.wait_for_function("document.querySelector('#report').textContent !== ''")
    return json.loads(page.locator("#report").text_content())


def test_check_gives_the_canvas_s_own_problems(serve, page):
    graph = broken()
    page.goto(serve(layout(graph), watching("problems")))
    problems = reported(page)["problems"]
    assert len(problems) == 10
    assert problems == graph.check()


def test_a_callback_returns_the_graph_itself(serve, page):
    def register(app):
        @app.callback(
            Output("flow", "graph"),
            Input("more", "n_clicks"),
            prevent_initial_call=True,
        )
        def grow(_clicks):
            graph = payback()
            graph.add_glyph("rate2", kind="value", title="rate (bill)", at=(60, 240))
            return graph  # a FlowGraph, as it is: Dash encodes it

    page.goto(serve(layout(payback()), register))
    page.wait_for_selector('.react-flow__node[data-id="claim"]')
    assert page.locator(".react-flow__node").count() == 2
    page.locator("#more").click()
    page.wait_for_selector('.react-flow__node[data-id="rate2"]')
    assert page.locator(".react-flow__node").count() == 3
    assert page.errors == []


def test_clicks_carry_the_app_s_data(serve, page):
    page.goto(
        serve(
            layout(payback()),
            watching("clickedNode", "clickedPort", "clickedEdge"),
        ),
    )
    page.wait_for_selector('.react-flow__node[data-id="claim"]')
    page.locator('.react-flow__node[data-id="claim"] .sf-card-title').click()
    assert reported(page)["clickedNode"]["data"] == {"claim": "c-12"}
    page.locator(
        '.react-flow__node[data-id="claim"] .sf-port[data-handleid="supports"]',
    ).click()
    page.wait_for_function(
        "JSON.parse(document.querySelector('#report').textContent).clickedPort",
    )
    port = reported(page)["clickedPort"]
    assert (port["port"], port["data"]) == ("supports", {"claim": "c-12"})
    page.locator(
        '.react-flow__edge[data-id="rate:out->claim:supports"] '
        ".react-flow__edge-interaction",
    ).dispatch_event("click")
    page.wait_for_function(
        "JSON.parse(document.querySelector('#report').textContent).clickedEdge",
    )
    assert reported(page)["clickedEdge"]["data"] == {"link": 1}


def test_the_canvas_s_words_come_from_labels(serve, page):
    labels = {"compact": "Kompakt", "detail": "Detail: {level}"}
    page.goto(serve(layout(payback(), labels=labels)))
    page.wait_for_selector('.react-flow__node[data-id="claim"]')
    page.locator('.react-flow__node[data-id="claim"]').hover()
    button = page.locator('.sf-levels button[title="Kompakt"]')
    button.wait_for()
    assert button.get_attribute("aria-label") == "Detail: Kompakt"

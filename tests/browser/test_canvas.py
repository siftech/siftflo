"""The canvas in a Dash app: drawn, reporting what's clicked and what it
couldn't draw, and staying responsive where dash-flows looped."""

import json

from dash import Input, Output, html

from siftflo import Flow


def graph():
    """A small provenance graph: two glyphs into a card's rows, an output
    glyph, one picture, one dependency."""
    nodes = [
        {
            "id": "rate",
            "kind": "value",
            "position": {"x": 60, "y": 80},
            "title": "energy rate",
            "value": "0.142 USD/kWh",
            "color": "#e8b923",
        },
        {
            "id": "rule",
            "kind": "document",
            "position": {"x": 60, "y": 220},
            "title": "net metering",
        },
        {
            "id": "claim",
            "kind": "claim",
            "position": {"x": 260, "y": 60},
            "title": "Payback ≤ 10 yr",
            "inputs": [
                {"id": "supports", "value": "the rate", "kind": "supports"},
                {"id": "assumes", "value": "net metering", "kind": "assumes"},
            ],
            "outputs": [{"id": "verdict", "value": "supported"}],
            "color": "#43a062",
        },
        {
            "id": "verdict",
            "kind": "value",
            "position": {"x": 600, "y": 140},
            "title": "verdict",
            "value": "supported",
        },
    ]
    edges = [
        {
            "source": "rate",
            "target": "claim",
            "targetPort": "supports",
            "color": ["#e8b923", "#43a062"],
        },
        {
            "source": "rule",
            "target": "claim",
            "targetPort": "assumes",
            "kind": "dependency",
        },
        {"source": "claim", "sourcePort": "verdict", "target": "verdict"},
    ]
    return nodes, edges


def report_layout(**props):
    """A canvas and a <pre> showing whichever of its props changed last."""
    nodes, edges = graph()
    shown = {
        "preset": "provenance",
        "nodes": props.pop("nodes", nodes),
        "edges": props.pop("edges", edges),
    }
    return html.Div(
        [
            Flow(
                shown,
                id="flow",
                style={"height": 600},
                fitView=False,
                **props,
            ),
            html.Pre(id="report"),
        ],
    )


def report_callbacks(*props):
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


def test_the_graph_is_drawn(serve, page):
    page.goto(serve(report_layout()))
    page.wait_for_selector(".react-flow__node")
    assert page.locator(".react-flow__node").count() == 4
    assert page.locator(".react-flow__edge").count() == 3
    assert page.locator(".sf-card").count() == 1
    assert page.locator(".sf-glyph").count() == 3
    assert page.errors == []


def test_a_port_click_reaches_a_callback(serve, page):
    page.goto(serve(report_layout(), report_callbacks("clickedPort")))
    page.wait_for_selector(".react-flow__node")
    page.locator(
        '.react-flow__node[data-id="claim"] .react-flow__handle[data-handleid="assumes"]',
    ).click()
    port = reported(page)["clickedPort"]
    assert (port["node"], port["port"], port["side"]) == ("claim", "assumes", "in")


def test_a_node_click_reaches_a_callback(serve, page):
    page.goto(serve(report_layout(), report_callbacks("clickedNode")))
    page.wait_for_selector(".react-flow__node")
    page.locator('.react-flow__node[data-id="claim"] .sf-card-title').click()
    assert reported(page)["clickedNode"]["id"] == "claim"


def test_a_pane_click_reports_where_in_the_graph(serve, page):
    page.goto(serve(report_layout(), report_callbacks("clickedPane")))
    page.wait_for_selector(".react-flow__node")
    frame = page.locator(".siftflo").bounding_box()
    page.mouse.click(frame["x"] + 700, frame["y"] + 500)
    pane = reported(page)["clickedPane"]
    # Not fitted, at zoom 1: the graph's coordinates are the frame's.
    assert round(pane["x"]) == 700
    assert round(pane["y"]) == 500


def test_edges_to_missing_ports_are_left_out_and_reported(serve, page):
    """dash-flows sent large graphs into a React update loop on such edges;
    siftflo draws the rest and says what it left out."""
    nodes, edges = graph()
    for index in range(300):
        nodes.append(
            {
                "id": f"v{index}",
                "kind": "value",
                "position": {
                    "x": 60 + (index % 30) * 60,
                    "y": 320 + (index // 30) * 50,
                },
            },
        )
        edges.append(
            {"source": f"v{index}", "target": "claim", "targetPort": "nowhere"}
        )
    page.goto(
        serve(
            report_layout(nodes=nodes, edges=edges),
            report_callbacks("problems"),
        ),
    )
    page.wait_for_selector('.react-flow__node[data-id="v299"]')
    problems = reported(page)["problems"]
    assert len(problems) == 300
    assert {problem["problem"] for problem in problems} == {"missing port"}
    assert page.locator(".react-flow__edge").count() == 3
    # Still responsive: a click is answered.
    page.locator('.react-flow__node[data-id="claim"] .sf-card-title').click()
    assert page.locator('.react-flow__node[data-id="claim"].selected').count() == 1
    assert page.errors == []


def test_dark_mode_is_the_frame_s(serve, page):
    page.goto(serve(report_layout(colorMode="dark")))
    page.wait_for_selector(".react-flow__node")
    assert page.locator(".siftflo.sf-dark").count() == 1
    ground = page.locator(".siftflo").evaluate(
        "frame => getComputedStyle(frame).getPropertyValue('--sf-ground').trim()",
    )
    assert ground == "#0e1d1f"


def test_glyph_edges_end_outside_their_rings(serve, page):
    """An edge meets a ringed glyph at its ring's outer edge, never inside,
    where the ring's gap would show it through (round 8). The ring's edge is
    measured from its geometry (its outline, as transformed, plus half its
    stroke): what a browser reports as an SVG stroke's box varies between
    Chromium versions (one pads a non-scaling stroke's box by 10 px a side)."""
    page.goto(serve(report_layout()))
    page.wait_for_selector(".react-flow__node")
    measured = page.evaluate(
        """() => {
            const node = document.querySelector('.react-flow__node[data-id="rate"]');
            const ring = node.querySelector('.sf-glyph-shape path');
            const outline = ring.getBBox();
            const scale = ring.getScreenCTM().a;
            const glyph = node.querySelector('.sf-glyph').getBoundingClientRect();
            const handle = node
                .querySelector('.react-flow__handle.source')
                .getBoundingClientRect();
            return {
                ring: (outline.width / 2) * scale
                    + Number(ring.getAttribute('stroke-width')) / 2,
                handle: handle.x + handle.width / 2 - (glyph.x + glyph.width / 2),
            };
        }""",
    )
    # From the glyph's center: the edge's end is at the ring's outer edge.
    assert measured["handle"] >= measured["ring"] - 0.5
    assert measured["handle"] <= measured["ring"] + 1.5  # and not far past it

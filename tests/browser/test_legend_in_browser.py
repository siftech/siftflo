"""0.9.0 in a Dash app: FlowGraph.legend()'s drawings are the canvas's own
(the same shapes, icons, status icons, and dashes, from icons.json), and
its images render."""

from xml.etree import ElementTree

from dash import html

from siftflo import Flow, WorkflowGraph, row

SVG = "{http://www.w3.org/2000/svg}"


class Audit(WorkflowGraph):
    vocabulary = {
        "nodes": {
            "waypoint": {
                "shape": "glyph",
                "family": "known",
                "icon": "place",
                "size": "small",
            },
        },
        "edges": {"quote": {"end": "arrow", "dash": "dashed"}},
    }


def sample():
    graph = Audit()
    graph.add_card(
        "plan",
        kind="task",
        title="Plan",
        at=(20, 40),
        status="done",
        inputs=[row("q")],
    )
    graph.add_glyph(
        "stop", kind="waypoint", title="stop", at=(400, 80), status="failed"
    )
    graph.add_edge("plan", "stop", kind="quote")
    return graph


def legend_paths(entries, name):
    svg = ElementTree.fromstring(entries[name]["svg"])
    return sorted(element.get("d") for element in svg.iter(f"{SVG}path"))


def test_the_legend_draws_what_the_canvas_draws(serve, page):
    graph = sample()
    entries = {entry["name"]: entry for entry in graph.legend()}
    legend = html.Div(
        [
            html.Img(src=entries[name]["src"].replace("currentColor", "%23123436"))
            for name in entries
        ],
        id="legend",
    )
    layout = html.Div(
        [Flow(graph, id="flow", fitView=False, style={"height": 400}), legend],
    )
    page.goto(serve(layout))
    page.wait_for_selector('#flow .react-flow__node[data-id="plan"] .sf-badge')
    canvas = page.evaluate(
        """() => {
            const paths = (selector) => [...document.querySelectorAll(selector)]
                .map((path) => path.getAttribute('d')).sort();
            const node = (id) => `#flow .react-flow__node[data-id="${id}"]`;
            return {
                task: paths(`${node('plan')} .sf-badge path`),
                waypoint: paths(`${node('stop')} .sf-glyph-shape path`),
                done: paths(`${node('plan')} .sf-status-icon path`),
                failed: paths(`${node('stop')} .sf-status-icon path`),
                dash: getComputedStyle(
                    document.querySelector('#flow .react-flow__edge-path'),
                ).strokeDasharray,
            };
        }""",
    )
    for name in ("task", "waypoint", "done", "failed"):
        assert canvas[name] == legend_paths(entries, name), name
    dash = canvas["dash"].replace("px", "").replace(",", "")
    assert f'stroke-dasharray="{dash}"' in entries["quote"]["svg"]
    # Every image loaded and drew something.
    loaded = page.evaluate(
        """() => [...document.querySelectorAll('#legend img')]
            .map((image) => image.complete && image.naturalWidth > 0)""",
    )
    assert loaded == [True] * len(entries)
    assert page.errors == []

"""0.7.0 in a Dash app: highlighting set from the page's own script, small
glyphs drawn at node_size, each edge kind's label mode under the canvas's
setting, and check() giving the canvas's problems for unknown choices."""

import json

from dash import Input, Output, dcc, html

from siftflo import Flow, WorkflowGraph, row


class Waypoints(WorkflowGraph):
    vocabulary = {
        "nodes": {
            "waypoint": {
                "shape": "glyph",
                "family": "known",
                "icon": "place",
                "size": "small",
            },
        },
        "edges": {
            "quote": {"labels": "always"},
            "aside": {"labels": "hover"},
            "hush": {"labels": "off"},
        },
    }


def sample():
    graph = Waypoints()
    graph.add_card("plan", kind="task", title="Plan", at=(20, 40), inputs=[row("q")])
    graph.add_card("rank", kind="task", title="Rank", at=(300, 40), muted=True)
    graph.add_container(
        "group",
        kind="group",
        title="Group",
        at=(20, 220),
        width=300,
        height=160,
        level="compact",
    )
    graph.add_card("inner", kind="task", title="Inner", at=(30, 60), parent="group")
    graph.add_glyph("small", kind="waypoint", title="small", at=(420, 260))
    graph.add_glyph(
        "ringed",
        kind="waypoint",
        title="ringed",
        at=(500, 260),
        color="#d63a33",
    )
    graph.add_glyph("stack", kind="waypoint", title="stack", at=(580, 260), stack=3)
    graph.add_glyph("full", kind="value", title="full", at=(660, 260))
    graph.add_edge("plan", "rank", kind="quote", label="quote")
    graph.add_edge("plan", "small", kind="aside", label="aside")
    graph.add_edge("plan", "full", kind="hush", label="hush")
    graph.add_edge("rank", "ringed", label="plain")
    return graph


# Whether a node is drawn highlighted: its part ringed, and whole.
LIT = """id => {
    const node = document.querySelector(`#flow .react-flow__node[data-id="${id}"]`);
    const part = node.querySelector('.sf-card, .sf-glyph, .sf-container');
    return getComputedStyle(part).outlineStyle === 'solid'
        && getComputedStyle(node).opacity === '1';
}"""


def lit(page, node):
    """Whether a node is drawn highlighted now."""
    return page.evaluate(LIT, node)


def lights_up(page, node):
    """Whether a node is drawn highlighted within a moment: a muted node
    fades to whole over 120 ms (muting's transition), so wait it out."""
    page.wait_for_function(LIT, arg=node, timeout=2000)
    return True


def test_highlighted_set_from_the_page_s_script(serve, page):
    def register(app):
        # As an app's own script would: set_props, no server round trip.
        app.clientside_callback(
            """function(clicks) {
                dash_clientside.set_props("flow", {
                    highlighted: clicks % 2 ? ["plan", "rank", "inner", "ghost"] : [],
                });
                return clicks;
            }""",
            Output("clicks", "data"),
            Input("point", "n_clicks"),
            prevent_initial_call=True,
        )

    graph = sample()
    layout = html.Div(
        [
            html.Button("point", id="point"),
            dcc.Store(id="clicks"),
            Flow(graph, id="flow", fitView=False, style={"height": 500}),
            # A second canvas with the same ids: its nodes stay unlit.
            Flow(graph, id="other", fitView=False, style={"height": 500}),
        ],
    )
    page.goto(serve(layout, register))
    page.wait_for_selector('#flow .react-flow__node[data-id="plan"]')
    assert not lit(page, "plan")
    page.get_by_role("button", name="point").click()
    # A style element is never "visible": wait for it to be in the page.
    page.wait_for_selector("#flow style[data-sf-highlight]", state="attached")
    assert lights_up(page, "plan")
    assert lights_up(page, "rank")  # muted, drawn whole while highlighted
    assert lights_up(page, "group")  # "inner" is hidden in it: it lights
    assert not lit(page, "small")
    assert (
        page.evaluate(
            """() => getComputedStyle(document.querySelector(
            '#other .react-flow__node[data-id="plan"] .sf-card',
        )).outlineStyle""",
        )
        in ("none", "")
    )
    page.get_by_role("button", name="point").click()
    page.wait_for_selector("#flow style[data-sf-highlight]", state="detached")
    assert not lit(page, "plan")
    assert page.errors == []


def test_small_glyphs_are_drawn_at_node_size(serve, page):
    graph = sample()
    layout = html.Div([Flow(graph, id="flow", fitView=False, style={"height": 500})])
    page.goto(serve(layout))
    page.wait_for_selector('#flow .react-flow__node[data-id="small"]')
    for node in ("small", "ringed", "stack", "full"):
        box = page.locator(f'#flow .react-flow__node[data-id="{node}"]').bounding_box()
        width, height = graph.node_size(node)
        assert abs(box["width"] - width) <= 1, node
        assert abs(box["height"] - height) <= 1, node
    assert graph.node_size("small")[0] < graph.node_size("full")[0]


def test_each_edge_kind_s_label_mode(serve, page):
    def register(app):
        @app.callback(Output("flow", "edgeLabels"), Input("mode", "value"))
        def choose(mode):
            return mode

    layout = html.Div(
        [
            dcc.RadioItems(["always", "hover", "off"], "always", id="mode"),
            Flow(sample(), id="flow", fitView=False, style={"height": 500}),
        ],
    )
    page.goto(serve(layout, register))
    page.wait_for_selector(".sf-edge-label")

    def shown():
        return page.evaluate(
            """() => Object.fromEntries(
                [...document.querySelectorAll('.sf-edge-label')].map(
                    label => [label.textContent, getComputedStyle(label).visibility],
                ),
            )""",
        )

    expected = {
        "always": {"quote": "visible", "plain": "visible"},
        "hover": {"quote": "visible", "plain": "hidden"},
        "off": {"quote": "visible", "plain": "hidden"},
    }
    for mode, labels in expected.items():
        page.get_by_role("radio", name=mode, exact=True).check()
        page.mouse.move(2, 2)
        page.wait_for_timeout(150)
        seen = shown()
        assert seen["aside"] == "hidden", mode  # "hover": not hovered
        assert seen["hush"] == "hidden", mode  # "off": never
        for label, visibility in labels.items():
            assert seen[label] == visibility, (mode, label)
    # "hover" on its kind shows it when an end is hovered, whatever the
    # canvas's own setting.
    page.locator('#flow .react-flow__node[data-id="small"]').hover()
    page.wait_for_timeout(150)
    assert shown()["aside"] == "visible"
    assert page.errors == []


def test_check_gives_the_canvas_s_problems_for_unknown_choices(serve, page):
    class Odd(Waypoints):
        vocabulary = {
            "nodes": {"tiny": {"shape": "glyph", "size": "tiny"}},
            "edges": {"loud": {"labels": "shouting"}},
        }

    graph = Odd()
    graph.add_glyph("one", kind="tiny", at=(100, 100))
    graph.add_card("card", kind="task", at=(200, 60))
    graph.add_edge("card", "one", kind="loud", label="loud")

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
            Flow(graph, id="flow", fitView=False, style={"height": 500}),
            html.Pre(id="report"),
        ],
    )
    page.goto(serve(layout, register))
    page.wait_for_function("document.querySelector('#report').textContent !== ''")
    problems = json.loads(page.locator("#report").text_content())
    assert problems == graph.check()
    assert len(problems) == 2

"""0.4.0 in a Dash app: node_size and label_box against what's drawn (within
a pixel; a note within its most), edge and port labels by mode, and muted
items."""

from dash import Input, Output, html

from siftflo import Flow, ProvenanceGraph, WorkflowGraph, row

PICTURE = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 4 4'/%3E"
)
LONG_NOTE = (
    "A note long enough to wrap past three lines at this width, so the clamp "
    "holds it to its most, however much more it says beyond that."
)


def sample():
    """One of each kind of node, at each level."""
    graph = ProvenanceGraph()
    graph.add_card("plain", kind="claim", title="Plain", at=(40, 40))
    graph.add_card(
        "rows",
        kind="claim",
        title="Rows",
        at=(300, 40),
        inputs=[
            row("supports", "a", kind="supports"),
            row("counters", "b", kind="counters"),
        ],
        outputs=[row("verdict", "yes")],
        color="#43a062",
    )
    graph.add_card(
        "dashed",
        kind="activity",
        title="Outputs only",
        at=(560, 40),
        outputs=[row("x", "1"), row("y", "2")],
        border="dashed",
    )
    graph.add_card(
        "long",
        kind="assessment",
        title="Long note",
        at=(40, 240),
        inputs=[row("a", "1")],
        note=LONG_NOTE,
    )
    graph.add_card(
        "short", kind="assessment", title="Short", at=(300, 240), note="Brief."
    )
    graph.add_card(
        "compact",
        kind="claim",
        title="Compact",
        at=(560, 240),
        inputs=[row("a")],
        level="compact",
        color="#d63a33",
    )
    graph.add_card("wide", kind="claim", title="Wide", at=(40, 420), width=300)
    graph.add_card(
        "asglyph", kind="claim", title="As a glyph", at=(420, 420), level="glyph"
    )
    graph.add_container(
        "box",
        kind="group",
        title="Container",
        at=(40, 560),
        width=380,
        height=200,
        inputs=[row("in1")],
    )
    graph.add_container(
        "folded",
        kind="group",
        title="Folded",
        at=(480, 560),
        inputs=[row("q")],
        outputs=[row("a")],
        level="compact",
    )
    graph.add_glyph("value", kind="value", title="value", value="0.14", at=(800, 80))
    graph.add_glyph(
        "ringed", kind="value", title="ringed", at=(800, 200), color="#e8b923"
    )
    graph.add_glyph(
        "tool", kind="tool", title="tool", at=(800, 320), label_position="right"
    )
    graph.add_glyph("stacked", kind="document", title="docs", at=(800, 460), stack=3)
    graph.add_glyph(
        "picture", kind="person", title="avatar", at=(1000, 80), image=PICTURE
    )
    graph.add_glyph(
        "thumb",
        kind="page",
        title="thumb",
        value="p. 3",
        at=(1000, 220),
        image=PICTURE,
        color="#d63a33",
        label_position="right",
    )
    return graph


def test_python_s_sizes_are_the_drawn_sizes(serve, page):
    graph = sample()
    page.goto(
        serve(html.Div([Flow(graph, id="flow", fitView=False, style={"height": 900})]))
    )
    page.wait_for_selector('.react-flow__node[data-id="thumb"] .sf-label')
    for node in graph.nodes:
        drawn = page.locator(
            f'.react-flow__node[data-id="{node["id"]}"]'
        ).bounding_box()
        width, height = graph.node_size(node["id"])
        assert abs(drawn["width"] - width) <= 1, node["id"]
        if node.get("note"):
            # A note's height is its most: never more, a short one less.
            assert drawn["height"] <= height + 1, node["id"]
        else:
            assert abs(drawn["height"] - height) <= 1, node["id"]
        label = graph.label_box(node["id"])
        if label is None:
            continue
        box = page.locator(
            f'.react-flow__node[data-id="{node["id"]}"] .sf-label'
        ).bounding_box()
        center_x = drawn["x"] + drawn["width"] / 2
        center_y = drawn["y"] + drawn["height"] / 2
        assert abs(box["x"] - center_x - label["x"]) <= 1, node["id"]
        assert abs(box["y"] - center_y - label["y"]) <= 1, node["id"]
        assert abs(box["width"] - label["width"]) <= 1, node["id"]
        assert abs(box["height"] - label["height"]) <= 1, node["id"]
    # The long note is clamped at exactly its most.
    long = page.locator('.react-flow__node[data-id="long"]').bounding_box()
    assert abs(long["height"] - graph.node_size("long")[1]) <= 1
    assert page.errors == []


def labeled():
    graph = WorkflowGraph()
    graph.add_container(
        "task",
        kind="group",
        title="Task",
        at=(40, 40),
        width=420,
        height=220,
        inputs=[row("question")],
        outputs=[row("answer")],
    )
    graph.add_card(
        "step", kind="task", title="Step", at=(140, 70), parent="task", muted=True
    )
    graph.add_glyph(
        "a", kind="value", title="a", at=(600, 100), class_name="app-special"
    )
    graph.add_glyph("b", kind="value", title="b", at=(800, 100))
    graph.add_glyph("c", kind="value", title="c", at=(800, 260))
    graph.add_edge("a", "b", label="a to b")
    graph.add_edge("a", "c", label="a to c", muted=True)
    graph.add_edge("b", "c", label="b to c")
    return graph


def visible(page, selector):
    return page.locator(selector).evaluate_all(
        "(found) => found.map((item) => [item.textContent, "
        "getComputedStyle(item).visibility])",
    )


def test_labels_show_always_on_hover_or_never(serve, page):
    def register(app):
        @app.callback(Output("flow", "edgeLabels"), Input("mode", "value"))
        def edge_mode(mode):
            return mode

        @app.callback(Output("flow", "portLabels"), Input("mode", "value"))
        def port_mode(mode):
            return mode

    from dash import dcc

    layout = html.Div(
        [
            dcc.RadioItems(["always", "hover", "off"], "always", id="mode"),
            Flow(labeled(), id="flow", fitView=False, style={"height": 600}),
        ],
    )
    page.goto(serve(layout, register))
    page.wait_for_selector(".sf-edge-label")
    shown = {text: state for text, state in visible(page, ".sf-edge-label")}
    assert set(shown.values()) == {"visible"}

    page.get_by_role("radio", name="hover", exact=True).check()
    page.mouse.move(5, 5)
    page.wait_for_function(
        "getComputedStyle(document.querySelector('.sf-edge-label')).visibility"
        " === 'hidden'",
    )
    assert {state for _, state in visible(page, ".sf-border-label")} == {"hidden"}
    page.locator('.react-flow__node[data-id="b"]').hover()
    page.wait_for_timeout(200)
    shown = dict(visible(page, ".sf-edge-label"))
    assert shown == {"a to b": "visible", "a to c": "hidden", "b to c": "visible"}
    page.locator('.react-flow__node[data-id="task"] .sf-container-title').hover()
    page.wait_for_timeout(200)
    assert {state for _, state in visible(page, ".sf-border-label")} == {"visible"}

    page.get_by_role("radio", name="off", exact=True).check()
    page.wait_for_timeout(200)
    assert {state for _, state in visible(page, ".sf-edge-label")} == {"hidden"}
    assert page.errors == []


def test_muted_items_are_faint_till_chosen_and_class_names_reach_them(serve, page):
    page.goto(serve(html.Div([Flow(labeled(), id="flow", fitView=False)])))
    page.wait_for_selector('.react-flow__node[data-id="step"]')

    def opacity(selector):
        return float(
            page.locator(selector).evaluate("(item) => getComputedStyle(item).opacity"),
        )

    assert opacity('.react-flow__node[data-id="step"]') < 0.5
    assert opacity('.react-flow__node[data-id="b"]') == 1
    assert opacity('.react-flow__edge[data-id="a:out->c:in"]') < 0.5
    page.locator('.react-flow__node[data-id="step"]').hover()
    page.wait_for_timeout(250)
    assert opacity('.react-flow__node[data-id="step"]') == 1
    assert "app-special" in page.locator(
        '.react-flow__node[data-id="a"]'
    ).get_attribute(
        "class",
    )
    assert page.errors == []

"""0.5.0 in a Dash app: containers collapsed by double-click, their space
closed along the flow exactly as siftflo.reflow works it out, in any order;
expanding returns; edges to hidden children drawn to their container; an
app's new level winning over a person's."""

import json

from dash import Input, Output, dcc, html

from siftflo import Flow, WorkflowGraph, row


def layered():
    graph = WorkflowGraph()
    graph.add_glyph("ask", kind="value", title="question", at=(60, 150))
    graph.add_container(
        "t1",
        kind="group",
        title="Task 1",
        at=(160, 40),
        width=380,
        height=230,
        inputs=[row("q")],
        outputs=[row("a")],
    )
    graph.add_card("s1", kind="task", title="Search", at=(30, 60), parent="t1")
    graph.add_card("s2", kind="task", title="Read", at=(30, 140), parent="t1")
    graph.add_card("wide", kind="task", title="Wide, below", at=(160, 340), width=300)
    graph.add_container(
        "t2",
        kind="group",
        title="Task 2",
        at=(620, 40),
        width=360,
        height=200,
        inputs=[row("q")],
    )
    graph.add_card("s3", kind="task", title="Rank", at=(30, 70), parent="t2")
    graph.add_card("mid", kind="task", title="Beside, below", at=(620, 330))
    graph.add_glyph("answer", kind="value", title="answer", at=(1100, 140))
    graph.add_edge("ask", "t1", target_port="q")
    graph.add_edge("t1", "s1", source_port="q")
    graph.add_edge("s1", "s2")
    graph.add_edge("ask", "s2")  # straight to a child
    graph.add_edge("s2", "t2", target_port="q")
    graph.add_edge("t2", "s3", source_port="q")
    graph.add_edge("s3", "answer")
    return graph


def serve_graph(serve, graph, **props):
    def register(app):
        @app.callback(
            Output("report", "children"),
            Input("flow", "changedLevel"),
            prevent_initial_call=True,
        )
        def show(change):
            return json.dumps(change)

    layout = html.Div(
        [
            dcc.Store(id="unused"),
            Flow(graph, id="flow", fitView=False, style={"height": 600}, **props),
            html.Pre(id="report"),
        ],
    )
    return serve(layout, register)


def toggle(page, container):
    before = page.locator("#report").text_content()
    page.locator(
        f'.react-flow__node[data-id="{container}"] .sf-card-title'
    ).first.dblclick()
    page.wait_for_function(
        "(before) => document.querySelector('#report').textContent !== before",
        arg=before,
    )
    return json.loads(page.locator("#report").text_content())


def positions(page):
    return page.evaluate(
        """() => Object.fromEntries([...document.querySelectorAll('.react-flow__node')]
            .map((node) => {
                const matrix = new DOMMatrix(getComputedStyle(node).transform);
                return [node.dataset.id, [matrix.e, matrix.f]];
            }))""",
    )


def rounded(moved):
    return {key: (round(at["x"], 1), round(at["y"], 1)) for key, at in moved.items()}


def test_collapsing_closes_the_space_as_python_works_it_out(serve, page):
    graph = layered()
    page.goto(serve_graph(serve, graph))
    page.wait_for_selector('.react-flow__node[data-id="t2"]')
    start = positions(page)
    expected = rounded(graph.reflowed({"t1": "compact", "t2": "compact"}))
    for order in (["t1", "t2"], ["t2", "t1"]):
        for container in order:
            change = toggle(page, container)
        assert change["level"] == "compact"
        assert rounded(change["moved"]) == expected, order
        for container in order:
            change = toggle(page, container)
        assert change["moved"] == {}
        back = positions(page)
        assert all(
            abs(back[key][0] - start[key][0]) < 0.01
            and abs(back[key][1] - start[key][1]) < 0.01
            for key in start
        )
    assert page.errors == []


def test_edges_to_hidden_children_are_drawn_to_their_container(serve, page):
    page.goto(serve_graph(serve, layered()))
    page.wait_for_selector(".react-flow__edge")
    assert page.locator(".react-flow__edge").count() == 7
    toggle(page, "t1")
    # Inside t1: gone while it's collapsed; straight to a child: to t1.
    assert page.locator('.react-flow__edge[data-id="s1:out->s2:in"]').count() == 0
    assert page.locator('.react-flow__edge[data-id="ask:out->s2:in"]').count() == 1
    assert page.locator(".react-flow__edge").count() == 5


def test_reflow_can_be_off_and_double_click_too(serve, page):
    graph = layered()
    page.goto(serve_graph(serve, graph, reflow="none"))
    page.wait_for_selector('.react-flow__node[data-id="t2"]')
    start = positions(page)
    change = toggle(page, "t1")
    assert change["moved"] == {}
    assert positions(page)["t2"] == start["t2"]


def test_an_app_s_new_level_wins_over_a_person_s(serve, page):
    collapsed = layered()
    for node in collapsed._nodes:
        if node["id"] == "t1":
            node["level"] = "compact"

    def register(app):
        @app.callback(
            Output("flow", "graph"),
            Input("level", "value"),
            prevent_initial_call=True,
        )
        def send(level):
            graph = layered()
            for node in graph._nodes:
                if node["id"] == "t1":
                    node["level"] = level
            return graph

    layout = html.Div(
        [
            dcc.RadioItems(["compact", "full"], "compact", id="level"),
            Flow(collapsed, id="flow", fitView=False, style={"height": 600}),
        ],
    )
    page.goto(serve(layout, register))
    page.wait_for_selector('.react-flow__node[data-id="t1"] .sf-compact')
    # A person expands what the app collapsed...
    page.locator('.react-flow__node[data-id="t1"] .sf-card-title').dblclick()
    page.wait_for_selector('.react-flow__node[data-id="t1"] .sf-container')
    # ...then each new level the app sends wins, and each choice a person
    # makes between them holds until the app's level changes again.
    page.get_by_role("radio", name="full", exact=True).check()
    page.wait_for_selector('.react-flow__node[data-id="t1"] .sf-container')
    page.locator('.react-flow__node[data-id="t1"] .sf-container-title').dblclick()
    page.wait_for_selector('.react-flow__node[data-id="t1"] .sf-compact')
    page.get_by_role("radio", name="compact", exact=True).check()
    page.wait_for_selector('.react-flow__node[data-id="t1"] .sf-compact')
    page.get_by_role("radio", name="full", exact=True).check()
    page.wait_for_selector('.react-flow__node[data-id="t1"] .sf-container')
    assert page.errors == []

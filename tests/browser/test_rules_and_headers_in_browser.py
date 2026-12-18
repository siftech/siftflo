"""0.11.0 in a Dash app: rules under descriptions, a container's header as
one card-colored band ending where header_height says, and a container
drawn at least as tall as its ports need, at Python's sizes."""

from dash import html

from siftflo import Flow, WorkflowGraph, row

DRAWN = """() => Object.fromEntries(
    [...document.querySelectorAll('#flow .react-flow__node')].map((node) => {
        const box = node.getBoundingClientRect();
        const header = node.querySelector('.sf-container-header');
        const handles = [...node.querySelectorAll('.react-flow__handle')]
            .map((handle) => handle.getBoundingClientRect().bottom - box.top);
        return [node.dataset.id, {
            width: box.width,
            height: box.height,
            rules: node.querySelectorAll('.sf-divider').length,
            header: header ? header.getBoundingClientRect().bottom - box.top : null,
            lowest: handles.length ? Math.max(...handles) : null,
        }];
    }),
)"""


def sample():
    graph = WorkflowGraph()
    graph.add_card(
        "ruled",
        kind="task",
        title="Search",
        at=(20, 30),
        description="Finds independent reports.",
        inputs=[row("query", "Lisbon")],
        outputs=[row("result")],
    )
    graph.add_card("alone", kind="task", at=(280, 30), description="No rows.")
    graph.add_container(
        "tall",
        kind="group",
        title="Check sources",
        at=(20, 220),
        width=380,
        height=120,
        description="Weighs independent reports against the official account.",
        inputs=[row(f"in{index}") for index in range(5)],
    )
    graph.add_container(
        "quiet",
        kind="group",
        at=(460, 220),
        width=300,
        height=160,
        description="No border ports.",
        color="#43a062",
    )
    return graph


def test_rules_bands_and_heights_are_python_s(serve, page):
    graph = sample()
    layout = html.Div([Flow(graph, id="flow", fitView=False, style={"height": 700})])
    page.goto(serve(layout))
    page.wait_for_selector(
        '#flow .react-flow__node[data-id="tall"] .sf-container-header'
    )
    drawn = page.evaluate(DRAWN)
    for node, seen in drawn.items():
        width, height = graph.node_size(node)
        assert abs(seen["width"] - width) <= 1, node
        assert abs(seen["height"] - height) <= 1, node
    assert drawn["ruled"]["rules"] == 2  # under the description, between rows
    assert drawn["alone"]["rules"] == 0
    assert drawn["tall"]["rules"] == 1  # the header's foot: ports follow
    assert drawn["quiet"]["rules"] == 0
    for node in ("tall", "quiet"):
        assert abs(drawn[node]["header"] - graph.header_height(node)) <= 1, node
    # Given 120 px, the container is drawn tall enough for its ports.
    assert drawn["tall"]["height"] > 120
    assert drawn["tall"]["lowest"] < drawn["tall"]["height"]
    assert page.errors == []

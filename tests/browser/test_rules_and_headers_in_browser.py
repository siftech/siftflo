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
            line: header ? getComputedStyle(header).borderBottomStyle : null,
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
    # A container's header ends in one line where ports follow (0.11.1),
    # the band's own border, not a rule above a strip of the card's color.
    assert drawn["tall"]["line"] == "solid"
    assert drawn["quiet"]["line"] == "none"
    for node in ("tall", "quiet"):
        assert abs(drawn[node]["header"] - graph.header_height(node)) <= 1, node
    # Given 120 px, the container is drawn tall enough for its ports.
    assert drawn["tall"]["height"] > 120
    assert drawn["tall"]["lowest"] < drawn["tall"]["height"]
    assert page.errors == []


def test_a_container_s_children_are_above_the_edges_among_them(serve, page):
    # A glyph sitting on an edge between two others, inside a container:
    # the glyph is on top, as nodes are above edges outside containers.
    graph = WorkflowGraph()
    graph.add_container("box", kind="group", at=(20, 20), width=420, height=240)
    graph.add_glyph("a", kind="value", title="a", at=(80, 140), parent="box")
    graph.add_glyph("m", kind="value", title="in the way", at=(190, 140), parent="box")
    graph.add_glyph("b", kind="value", title="b", at=(300, 140), parent="box")
    graph.add_edge("a", "b")
    page.goto(serve(html.Div([Flow(graph, id="flow", fitView=False)])))
    page.wait_for_selector('#flow .react-flow__node[data-id="m"] .sf-glyph')
    on_top = page.evaluate(
        """() => {
            const glyph = (id) => document
                .querySelector(`#flow .react-flow__node[data-id="${id}"] .sf-glyph`)
                .getBoundingClientRect();
            const a = glyph('a');
            const m = glyph('m');
            const hit = document.elementFromPoint(m.x + 3, a.y + a.height / 2);
            const node = hit.closest('.react-flow__node');
            return node ? node.dataset.id : 'an edge';
        }""",
    )
    assert on_top == "m"
    assert page.errors == []


def test_a_selected_container_shows_the_selection_ring(serve, page):
    graph = WorkflowGraph()
    graph.add_container("box", kind="group", title="Box", at=(20, 20), width=300)
    page.goto(serve(html.Div([Flow(graph, id="flow", fitView=False)])))
    page.locator('#flow .react-flow__node[data-id="box"] .sf-card-title-text').click()
    page.wait_for_function(
        """() => getComputedStyle(document.querySelector(
            '#flow .react-flow__node[data-id="box"] .sf-container',
        )).outlineStyle === 'solid'""",
    )
    assert page.errors == []

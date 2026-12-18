"""0.14.0 in a Dash app: where edges meet every kind of node as
port_positions says (proposal 21); a callout on what a collapsed container
hides points at the container (20); several callouts on one anchor open
apart, their hidden marks one with a count (22)."""

from dash import html

from siftflo import Flow, WorkflowGraph, row

HANDLES = """() => Object.fromEntries(
    [...document.querySelectorAll('#flow .react-flow__node')].map((node) => {
        const box = node.getBoundingClientRect();
        const handles = [...node.querySelectorAll('.react-flow__handle')]
            .filter((handle) => handle.closest('.react-flow__node') === node)
            .map((handle) => {
                const rect = handle.getBoundingClientRect();
                return [
                    handle.dataset.handleid,
                    handle.classList.contains('source') ? 'source' : 'target',
                    rect.x + rect.width / 2 - box.x,
                    rect.y + rect.height / 2 - box.y,
                ];
            });
        return [node.dataset.id, handles];
    }),
)"""
OPEN = """() => Object.fromEntries([...document.querySelectorAll('#flow .sf-callout')]
    .map((element) => {
        const box = element.getBoundingClientRect();
        return [element.dataset.callout, [box.x, box.y, box.width, box.height]];
    }))"""


def ports_sample():
    graph = WorkflowGraph()
    graph.add_card(
        "full",
        kind="task",
        title="A card with a title long enough to wrap",
        title_lines=2,
        description="What it's for.",
        at=(20, 20),
        inputs=[row("query", "Lisbon"), row("limit", "10")],
        outputs=[row("result")],
        color="#43a062",
    )
    graph.add_card(
        "compact",
        kind="task",
        title="Compact",
        at=(300, 20),
        inputs=[row("a")],
        outputs=[row("b")],
        level="compact",
    )
    graph.add_container(
        "box",
        kind="group",
        title="A group",
        description="Holds things.",
        at=(20, 240),
        width=300,
        height=200,
        inputs=[row("i1"), row("i2")],
        outputs=[row("o1")],
        port_spacing="even",
    )
    graph.add_glyph("dot", kind="value", title="value", at=(460, 300))
    graph.add_glyph("docs", kind="document", title="docs", at=(560, 300), stack=3)
    return graph


def test_port_positions_are_where_edges_meet_every_node(serve, page):
    graph = ports_sample()
    page.goto(serve(html.Div([Flow(graph, id="flow", fitView=False)])))
    page.wait_for_selector('#flow .react-flow__node[data-id="docs"] .sf-glyph')
    drawn = page.evaluate(HANDLES)
    compared = 0
    for node in graph.nodes:
        inputs = {port["id"] for port in node.get("inputs") or []}
        # The handle an edge from outside meets: an input's (and "in"'s)
        # target, an output's (and "out"'s) source.
        meets = {
            port: (x, y)
            for port, kind, x, y in drawn[node["id"]]
            if kind == ("target" if port == "in" or port in inputs else "source")
        }
        for port, (x, y) in graph.port_positions(node["id"]).items():
            seen = meets[port]
            assert abs(seen[0] - x) <= 1, (node["id"], port, seen, (x, y))
            assert abs(seen[1] - y) <= 1, (node["id"], port, seen, (x, y))
            compared += 1
    assert compared >= 15
    assert page.errors == []


def callouts_sample(level=None):
    graph = WorkflowGraph()
    graph.add_container(
        "task",
        kind="group",
        title="A task",
        at=(40, 220),
        width=320,
        height=200,
        level=level,
    )
    graph.add_glyph("value", kind="value", title="value", at=(90, 110), parent="task")
    graph.add_card("claim", kind="task", title="The claim", at=(520, 300))
    graph.add_callout("inside", "On the value inside.", on="value", kind="agent")
    for index in range(3):
        graph.add_callout(f"c{index}", f"Note {index} on the claim.", on="claim")
    return graph


def test_a_callout_inside_a_collapsed_container_points_at_it(serve, page):
    graph = callouts_sample(level="compact")
    page.goto(serve(html.Div([Flow(graph, id="flow", fitView=False)])))
    page.wait_for_selector('#flow .sf-callout[data-callout="inside"]')
    container = page.locator('#flow .react-flow__node[data-id="task"]').bounding_box()
    dots = page.evaluate(
        """() => [...document.querySelectorAll('#flow .sf-callout-dot')].map(
            (dot) => { const box = dot.getBoundingClientRect();
                       return [box.x + box.width / 2, box.y + box.height / 2]; })""",
    )
    # One of the leaders ends on the collapsed container's edge.
    assert any(
        container["x"] - 1 <= x <= container["x"] + container["width"] + 1
        and abs(y - container["y"]) <= 2
        for x, y in dots
    ), (dots, container)
    assert page.errors == []


def test_callouts_on_one_anchor_open_apart_and_share_a_mark(serve, page):
    graph = callouts_sample()
    layout = html.Div(
        [
            Flow(
                graph,
                id="flow",
                fitView=False,
                calloutMode="shown",
                style={"height": 700},
            )
        ],
    )
    page.goto(serve(layout))
    page.wait_for_selector('#flow .sf-callout[data-callout="c2"]')
    boxes = page.evaluate(OPEN)
    claims = [boxes[f"c{index}"] for index in range(3)]
    for index, first in enumerate(claims):
        for second in claims[index + 1 :]:
            apart = (
                first[1] + first[3] <= second[1] or second[1] + second[3] <= first[1]
            )
            assert apart, (first, second)
    assert page.errors == []


def test_hidden_callouts_on_one_anchor_are_one_mark_with_a_count(serve, page):
    graph = callouts_sample()
    layout = html.Div([Flow(graph, id="flow", fitView=False, calloutMode="hidden")])
    page.goto(serve(layout))
    count = page.locator("#flow .sf-callout-count")
    count.wait_for()
    assert count.text_content() == "3"
    count.click()
    page.wait_for_selector('#flow .sf-callout[data-callout="c2"]')
    assert page.locator("#flow .sf-callout").count() == 3
    assert page.errors == []

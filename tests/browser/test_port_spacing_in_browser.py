"""0.12.0 in a Dash app: a container's border ports drawn where Python's
port_positions says, run down from the header or spread evenly."""

from dash import html

from siftflo import Flow, WorkflowGraph, row


class Tasks(WorkflowGraph):
    vocabulary = {
        "nodes": {
            "task": {"shape": "container", "family": "doing", "portSpacing": "even"},
        },
    }


DRAWN = """id => {
    const node = document.querySelector(`#flow .react-flow__node[data-id="${id}"]`);
    const box = node.getBoundingClientRect();
    const seen = {};
    for (const handle of node.querySelectorAll('.react-flow__handle')) {
        const port = handle.dataset.handleid;
        const r = handle.getBoundingClientRect();
        seen[`${port}:${handle.dataset.handlepos}`] = [
            r.x + r.width / 2 - box.x,
            r.y + r.height / 2 - box.y,
        ];
    }
    return seen;
}"""


def test_ports_are_where_python_says(serve, page):
    graph = Tasks()
    graph.add_container(
        "even",
        kind="task",
        at=(40, 40),
        width=420,
        height=420,
        description="Five in, one out.",
        inputs=[row(f"in{index}") for index in range(5)],
        outputs=[row("out")],
    )
    graph.add_container(
        "top",
        kind="group",
        at=(520, 40),
        width=300,
        height=300,
        inputs=[row("a"), row("b")],
        outputs=[row("c")],
        color="#43a062",
    )
    graph.add_container(
        "short",
        kind="task",
        at=(520, 400),
        width=300,
        height=60,
        inputs=[row(f"s{index}") for index in range(4)],
    )
    page.goto(serve(html.Div([Flow(graph, id="flow", fitView=False)])))
    page.wait_for_selector('#flow .react-flow__node[data-id="even"]')
    for node in ("even", "top", "short"):
        drawn = page.evaluate(DRAWN, node)
        rows = graph.node(node)
        ports = {
            row["id"]
            for row in (rows.get("inputs") or []) + (rows.get("outputs") or [])
        }
        for port, (x, y) in graph.port_positions(node).items():
            if port not in ports:
                continue  # "in" and "out": test_port_positions_in_browser's
            side = (
                "left"
                if any(r["id"] == port for r in rows.get("inputs") or [])
                else "right"
            )
            seen = drawn[f"{port}:{side}"]
            assert abs(seen[0] - x) <= 1, (node, port)
            assert abs(seen[1] - y) <= 1, (node, port)
    assert page.errors == []

"""0.15.0 in a Dash app: an outlined edge kind (proposal 23, round 17)
drawn as a band in the card's color, its rims and its hollow head in the
edge's color, after the edges that aren't outlined; the "or" arc above
every alternative's band."""

from dash import html

from siftflo import Flow, ProvenanceGraph, row

GREEN, RED = "#43a062", "#d63a33"

EDGES = """() => [...document.querySelectorAll('#flow .react-flow__edge')].map(
    (edge) => ({
        id: edge.getAttribute('data-id'),
        outlined: Boolean(edge.querySelector('.sf-edge-outlined')),
        arc: Boolean(edge.querySelector('.sf-or-arc')),
    }),
)"""
PARTS = """([id]) => {
    const edge = document.querySelector(`#flow .react-flow__edge[data-id="${id}"]`);
    const rim = edge.querySelector('.sf-edge-rim');
    const inside = edge.querySelector('.sf-edge-inside');
    const head = edge.querySelector('.sf-edge-head').getBBox();
    const card = getComputedStyle(edge.closest('.siftflo')).getPropertyValue('--sf-card');
    const probe = document.createElement('span');
    probe.style.color = card;
    document.body.appendChild(probe);
    const cardColor = getComputedStyle(probe).color;
    probe.remove();
    return {
        rim: rim.getAttribute('stroke'),
        rimWidth: Number(rim.getAttribute('stroke-width')),
        inside: getComputedStyle(inside).stroke,
        insideWidth: Number(inside.getAttribute('stroke-width')),
        cardColor,
        head: [head.width, head.height],
    };
}"""


def sample():
    graph = ProvenanceGraph()
    graph.add_card(
        "lookup",
        kind="activity",
        title="Look up rate",
        at=(170, 30),
        outputs=[row("rate")],
    )
    graph.add_card(
        "read",
        kind="activity",
        title="Read tariff",
        at=(170, 250),
        inputs=[row("document")],
        outputs=[row("rate")],
    )
    graph.add_glyph("page", kind="page", title="Rebate page", at=(60, 300))
    graph.add_glyph("rate", kind="value", title="rate", at=(520, 160))
    # Outlined first in the app's order: drawn after the line all the same.
    graph.add_edge(
        "lookup",
        "rate",
        kind="alternative",
        source_port="rate",
        color=GREEN,
        id="first",
    )
    graph.add_edge(
        "read",
        "rate",
        kind="alternative",
        source_port="rate",
        color=[GREEN, RED],
        id="second",
    )
    graph.add_edge("page", "read", kind="usage", target_port="document", id="used")
    return graph


def test_outlined_edges_are_hollow_and_drawn_over_lines(serve, page):
    page.goto(serve(html.Div([Flow(sample(), id="flow", fitView=False)])))
    page.wait_for_selector('#flow .react-flow__edge[data-id="second"] .sf-edge-rim')
    drawn = page.evaluate(EDGES)
    assert [edge["id"] for edge in drawn] == ["used", "first", "second"]
    assert [edge["outlined"] for edge in drawn] == [False, True, True]
    # The arc on the last alternative drawn: no band over it.
    assert [edge["arc"] for edge in drawn] == [False, False, True]
    single = page.evaluate(PARTS, ["first"])
    assert single["rim"] == GREEN
    # A band 8 px wide, rims 2.4, the inside the card's color; the head
    # 11 by 11 before its 2.4 px rims (15.8 across with them).
    assert single["rimWidth"] == 8
    assert abs(single["insideWidth"] - 3.2) < 0.01
    assert single["inside"] == single["cardColor"]
    assert [round(side, 2) for side in single["head"]] == [11, 11]
    fading = page.evaluate(PARTS, ["second"])
    assert fading["rim"].startswith("url(#")  # source to target, as lines fade
    used = page.locator('#flow .react-flow__edge[data-id="used"] .sf-edge-rim')
    assert used.count() == 0

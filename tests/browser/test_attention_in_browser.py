"""0.10.0 in a Dash app: whose attention is on which nodes (`highlighted`
as groups, most recent first): each node ringed in the latest group's
color, everyone looking as faces above it, the person's own pointing a
ring alone, and a plain list of ids still the theme's ring."""

from dash import Input, Output, dcc, html

from siftflo import Flow, WorkflowGraph, attention, row

YOU, ASSISTANT, ANA = "#a000aa", "#2f8f8f", "#d08700"


def sample():
    graph = WorkflowGraph()
    graph.add_card("plan", kind="task", title="Plan", at=(20, 60), inputs=[row("q")])
    graph.add_card("rank", kind="task", title="Rank", at=(300, 60), muted=True)
    graph.add_card("cite", kind="task", title="Cite", at=(20, 240))
    graph.add_container(
        "group",
        kind="group",
        title="Group",
        at=(300, 240),
        width=240,
        height=140,
        level="compact",
    )
    graph.add_card("inner", kind="task", title="Inner", at=(20, 40), parent="group")
    return graph


GROUPS = [
    attention(["rank"], color=YOU, face=False),
    attention(
        ["plan", "rank", "cite", "ghost"],
        color=ASSISTANT,
        label="Assistant",
        icon="work",
    ),
    attention(["cite", "inner"], color=ANA, label="Ana"),
]

RING = """id => {
    const node = document.querySelector(`#flow .react-flow__node[data-id="${id}"]`);
    const part = node.querySelector('.sf-card, .sf-glyph, .sf-container');
    return getComputedStyle(node).opacity === '1'
        && getComputedStyle(part).outlineStyle === 'solid'
        ? getComputedStyle(part).outlineColor : null;
}"""

FACES = """id => [...document.querySelectorAll(
    `#flow .sf-faces[data-node="${id}"] .sf-face`,
)].map((face) => face.getAttribute('aria-label'))"""


def rgb(color):
    red, green, blue = (int(color[index : index + 2], 16) for index in (1, 3, 5))
    return f"rgb({red}, {green}, {blue})"


def ring_of(page, node, color):
    """The node's ring, once it's drawn in `color` (a muted node fades to
    whole over 120 ms, so wait for it)."""
    page.wait_for_function(f"id => ({RING})(id) === '{rgb(color)}'", arg=node)
    return color


def test_rings_and_faces_by_who(serve, page):
    def register(app):
        @app.callback(Output("flow", "highlighted"), Input("mode", "value"))
        def point(mode):
            return {"groups": GROUPS, "plain": ["plan"], "none": []}[mode]

    layout = html.Div(
        [
            dcc.RadioItems(["groups", "plain", "none"], "groups", id="mode"),
            Flow(sample(), id="flow", fitView=False, style={"height": 500}),
        ],
    )
    page.goto(serve(layout, register))
    page.wait_for_selector("#flow .sf-face")
    # The latest group's ring: yours on Rank (you pointed last), the
    # assistant's on Plan and Cite, Ana's on the container whose hidden
    # child she's looking at.
    assert ring_of(page, "rank", YOU)
    assert ring_of(page, "plan", ASSISTANT)
    assert ring_of(page, "cite", ASSISTANT)
    assert ring_of(page, "group", ANA)
    # Everyone looking, latest first; your own pointing has no face.
    assert page.evaluate(FACES, "rank") == ["Assistant"]
    assert page.evaluate(FACES, "cite") == ["Assistant", "Ana"]
    assert page.evaluate(FACES, "group") == ["Ana"]
    # The assistant's face is its icon; Ana's, her initial.
    assert page.locator('#flow .sf-faces[data-node="plan"] .sf-face svg').count() == 1
    assert (
        page.locator('#flow .sf-faces[data-node="group"] .sf-face').text_content()
        == "A"
    )

    # A plain list is the theme's ring, with no faces, as in 0.7.0.
    page.get_by_role("radio", name="plain", exact=True).check()
    page.wait_for_selector("#flow .sf-face", state="detached")
    page.wait_for_function(f"id => ({RING})(id) !== null", arg="plan")
    page.get_by_role("radio", name="none", exact=True).check()
    page.wait_for_selector("#flow style[data-sf-highlight]", state="detached")
    assert page.errors == []

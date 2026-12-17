"""0.2.0 in a Dash app: levels of detail (by button and by zoom), a
container collapsing, stacks and badges, the "or" arc, and callouts
(dragged, hidden, listed)."""

import json

from dash import Input, Output, html

from siftflo import Flow


def graph():
    """A Task holding two steps, a stacked tool, a value with a badge, two
    alternatives into a formula, and an outside result."""
    nodes = [
        {
            "id": "task",
            "kind": "group",
            "position": {"x": 40, "y": 40},
            "width": 460,
            "height": 260,
            "title": "Task: estimate",
            "inputs": [{"id": "question"}],
            "outputs": [{"id": "answer"}],
        },
        {
            "id": "lookup",
            "kind": "activity",
            "parent": "task",
            "position": {"x": 60, "y": 70},
            "title": "Lookup",
            "inputs": [{"id": "state", "value": "MN"}],
            "outputs": [{"id": "rebate", "value": "5,000 USD"}],
            "width": 180,
        },
        {
            "id": "sum",
            "kind": "formula",
            "parent": "task",
            "position": {"x": 340, "y": 120},
            "title": "sum",
        },
        {
            "id": "ask",
            "kind": "document",
            "position": {"x": 80, "y": 420},
            "title": "request",
        },
        {
            "id": "calls",
            "kind": "server",
            "position": {"x": 620, "y": 380},
            "title": "calls",
            "stack": 3,
        },
        {
            "id": "rate",
            "kind": "value",
            "position": {"x": 620, "y": 100},
            "title": "rate",
            "badge": {"text": "2", "color": "#43a062", "title": "2 appraisals"},
        },
        {"id": "bill", "kind": "value", "position": {"x": 620, "y": 200}},
        {"id": "pick", "kind": "formula", "position": {"x": 820, "y": 150}},
    ]
    edges = [
        {"source": "ask", "target": "task", "targetPort": "question"},
        {
            "source": "task",
            "sourcePort": "question",
            "target": "lookup",
            "targetPort": "state",
        },
        {"source": "lookup", "sourcePort": "rebate", "target": "sum"},
        {"source": "sum", "target": "task", "targetPort": "answer"},
        {"source": "rate", "target": "pick", "kind": "alternative"},
        {"source": "bill", "target": "pick", "kind": "alternative"},
    ]
    callouts = [
        {
            "id": "note",
            "kind": "agent",
            "author": "agent",
            "text": "Read from this year's schedule.",
            "anchor": {"node": "rate"},
            "offset": {"x": 40, "y": -80},
        },
        {
            "id": "ask-note",
            "kind": "person",
            "text": "Ask about the cap.",
            "anchor": {"node": "ask"},
        },
    ]
    return nodes, edges, callouts


def layout(**props):
    nodes, edges, callouts = graph()
    return html.Div(
        [
            Flow(
                {
                    "preset": "provenance",
                    "nodes": nodes,
                    "edges": edges,
                    "callouts": callouts,
                },
                id="flow",
                style={"height": 640},
                fitView=False,
                **props,
            ),
            html.Pre(id="report"),
        ],
    )


def watching(*props):
    def register(app):
        @app.callback(
            Output("report", "children"),
            [Input("flow", prop) for prop in props],
            prevent_initial_call=True,
        )
        def show(*values):
            return json.dumps(dict(zip(props, values, strict=True)))

    return register


def reported(page):
    page.wait_for_function("document.querySelector('#report').textContent !== ''")
    return json.loads(page.locator("#report").text_content())


def node(page, node_id):
    return page.locator(f'.react-flow__node[data-id="{node_id}"]')


def test_a_level_chosen_by_hand_is_reported_and_kept(serve, page):
    page.goto(serve(layout(), watching("changedLevel")))
    page.wait_for_selector(".react-flow__node")
    card = node(page, "lookup")
    full_height = card.bounding_box()["height"]
    card.hover()
    page.locator('.sf-levels button[aria-label="Compact detail"]').first.click()
    level = reported(page)["changedLevel"]
    assert (level["id"], level["level"]) == ("lookup", "compact")
    assert card.bounding_box()["height"] < full_height / 2
    assert page.errors == []


def test_zooming_out_turns_cards_into_glyphs(serve, page):
    """Far out, the Task (a container, stepping down like a card) is a
    glyph, and its steps are hidden inside it."""
    page.goto(serve(layout(minZoom=0.05)))
    page.wait_for_selector(".react-flow__node")
    assert node(page, "task").locator(".sf-glyph").count() == 0
    frame = page.locator(".siftflo").bounding_box()
    page.mouse.move(frame["x"] + 300, frame["y"] + 300)
    for _ in range(10):
        page.mouse.wheel(0, 300)
        page.wait_for_timeout(50)
    page.wait_for_function(
        "document.querySelector('.react-flow__node[data-id=\"task\"] .sf-glyph')",
    )
    assert node(page, "lookup").count() == 0


def test_a_collapsed_container_hides_its_children(serve, page):
    page.goto(serve(layout()))
    page.wait_for_selector(".react-flow__node")
    assert node(page, "lookup").count() == 1
    node(page, "task").locator(".sf-container-title").hover()
    page.locator('.sf-levels button[aria-label="Compact detail"]').first.click()
    page.wait_for_function(
        "!document.querySelector('.react-flow__node[data-id=\"lookup\"]')",
    )
    # The edge from outside still reaches the collapsed Task, once React
    # Flow has measured its ports where they moved.
    page.wait_for_selector('.react-flow__edge[data-id="ask:out->task:question"]')
    assert page.errors == []


def test_a_stack_counts_itself_and_a_badge_shows_its_text(serve, page):
    page.goto(serve(layout()))
    page.wait_for_selector(".react-flow__node")
    assert node(page, "calls").locator(".sf-label-title").text_content() == "calls (3)"
    badge = node(page, "rate").locator(".sf-badge-pill")
    assert badge.text_content() == "2"
    assert badge.get_attribute("title") == "2 appraisals"


def test_alternatives_draw_one_or_arc(serve, page):
    page.goto(serve(layout()))
    page.wait_for_selector(".react-flow__edge")
    assert page.locator(".sf-or-arc").count() == 1


def test_a_dragged_callout_reports_where_it_was_left(serve, page):
    page.goto(serve(layout(), watching("movedCallout")))
    page.wait_for_selector('.sf-callout[data-callout="note"]')
    callout = page.locator('.sf-callout[data-callout="note"]')
    box = callout.bounding_box()
    page.mouse.move(box["x"] + 20, box["y"] + 10)
    page.mouse.down()
    page.mouse.move(box["x"] + 120, box["y"] + 60, steps=8)
    page.mouse.up()
    moved = reported(page)["movedCallout"]
    # Not fitted, at zoom 1: the offset moves as far as the mouse did.
    assert moved["id"] == "note"
    assert moved["offset"] == {"x": 140, "y": -30}
    assert round(callout.bounding_box()["x"] - box["x"]) == 100


def test_hidden_callouts_are_marks_a_click_opens(serve, page):
    page.goto(serve(layout(calloutMode="hidden"), watching("clickedCallout")))
    page.wait_for_selector(".sf-callout-mark")
    assert page.locator(".sf-callout-mark").count() == 2
    assert page.locator(".sf-callout").count() == 0
    page.locator('.sf-callout-mark[data-callout="ask-note"]').click()
    clicked = reported(page)["clickedCallout"]
    assert (clicked["id"], clicked["open"]) == ("ask-note", True)
    assert page.locator('.sf-callout[data-callout="ask-note"]').count() == 1


def test_listed_callouts_are_numbered(serve, page):
    page.goto(serve(layout(calloutMode="list")))
    page.wait_for_selector(".sf-callout-row")
    assert page.locator(".sf-callout-number").count() == 2
    assert page.locator(".sf-callout-row").count() == 2


def test_a_callout_on_nothing_is_reported(serve, page):
    nodes, edges, callouts = graph()
    callouts.append({"id": "lost", "text": "?", "anchor": {"node": "nowhere"}})
    page.goto(
        serve(
            html.Div(
                [
                    Flow(
                        {
                            "preset": "provenance",
                            "nodes": nodes,
                            "edges": edges,
                            "callouts": callouts,
                        },
                        id="flow",
                    ),
                    html.Pre(id="report"),
                ],
            ),
            watching("problems"),
        ),
    )
    problems = reported(page)["problems"]
    assert [problem["callout"] for problem in problems] == ["lost"]

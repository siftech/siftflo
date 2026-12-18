<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/siftech/siftflo/main/docs/assets/siftflo-logo-dark.png">
    <img alt="siftflo" src="https://raw.githubusercontent.com/siftech/siftflo/main/docs/assets/siftflo-logo-light.png" width="420">
  </picture>
</h1>

<p align="center">
  <a href="https://github.com/siftech/siftflo/actions/workflows/check.yml"><img alt="Check" src="https://github.com/siftech/siftflo/actions/workflows/check.yml/badge.svg"></a>
  <a href="https://pypi.org/project/siftflo/"><img alt="PyPI" src="https://img.shields.io/pypi/v/siftflo"></a>
  <a href="https://pypi.org/project/siftflo/"><img alt="Python" src="https://img.shields.io/pypi/pyversions/siftflo"></a>
  <a href="https://github.com/siftech/siftflo/blob/main/LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/github/license/siftech/siftflo"></a>
  <a href="https://github.com/psf/black"><img alt="Code style: black" src="https://img.shields.io/badge/code%20style-black-000000.svg"></a>
  <a href="https://github.com/astral-sh/ruff"><img alt="Ruff" src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json"></a>
</p>

**siftflo** is SIFT's flow canvas for [Dash](https://dash.plotly.com): a
standalone Dash component, on [React Flow](https://reactflow.dev) 13, for
workflow and provenance graphs. Nodes are **cards** (a title, inputs as rows
each with its own port, outputs) or **glyphs** (a small mark, or a picture,
with its label outside); **edges** run between ports. How each kind of node,
port, and edge looks is a **vocabulary** the app declares as data, starting
from a preset, so an app adds a kind without waiting on a siftflo release.

```bash
pip install siftflo
```

siftflo needs Dash 4.5 or later, serving **React 19**: ask for it before
creating the app.

```python
import dash
from dash import Input, Output, html

import siftflo
from siftflo import Flow, ProvenanceGraph, row

dash._dash_renderer._set_react_version(siftflo.REACT_VERSION)  # or REACT_VERSION=19.2.4
app = dash.Dash(__name__)

graph = ProvenanceGraph()
rate = graph.add_glyph(
    "rate",
    kind="value",
    title="energy rate",
    at=(60, 80),  # a glyph's center
    value="0.142 USD/kWh",
)
graph.add_card(
    "claim",
    kind="claim",
    title="Payback ≤ 10 yr",
    at=(240, 50),  # a card's top-left corner
    inputs=[row("supports", "the rate", kind="supports")],
)
graph.add_edge(rate, "claim", target_port="supports")

app.layout = html.Div(
    [
        Flow(graph, id="flow", style={"height": 500}),
        html.Pre(id="clicked"),
    ],
)


@app.callback(Output("clicked", "children"), Input("flow", "clickedPort"))
def show(port):
    return f"{port}"
```

## Graphs

A graph class stands for a vocabulary of kinds, as networkx has its kinds of
graph: `FlowGraph` knows only the default kinds, `WorkflowGraph` and
`ProvenanceGraph` siftflo's presets. Builders add to it, each returning the
new id: `add_card`, `add_glyph`, `add_container`, `add_edge`, and
`add_callout`, with `row` for a card's rows and `badge` for a node's badge.
They take Python's names (`target_port`, `label_position`, `at=(x, y)`) and
write the canvas's (`targetPort`, `labelPosition`, `position`).

`graph.check()` lists what the canvas would report in its `problems`, in the
same words, so a test catches a bad graph without a browser. A callback may
return a graph as it is (Dash encodes it), and `FlowGraph.from_dict()` reads
the `graph` prop back from a callback's State. `Flow` also takes a dict of
the prop's shape, `{nodes, edges, callouts, vocabulary, preset}`, for
graphs written by hand.

## Nodes and edges

A **node** has an `id`, a `kind` (from the vocabulary: its shape, family, and
icon), a `position`, and a `title`. Its `data` is the app's own: the canvas
ignores it and sends it back with the node's clicks.

- A **card** may have `inputs` and `outputs`: rows, each `{"id", "label",
  "value", "kind"}`, its port on the card's left edge (inputs) or right
  (outputs), at that row; and a `note`.
- A **glyph** may have a `value` (its label's second line), an `image` (a
  picture's address: a record's thumbnail, an agent's avatar, loaded
  lazily, its kind's icon standing in until it loads or if it fails), and a
  `labelPosition` ("below" or "right").
- A `color` (a confidence's, say) rings a glyph and borders a card, tinting
  its title row. Without one, nodes are the theme's neutral colors: color is
  the app's to give.

Every node also has two ports of its own, `in` and `out` (a glyph's sides, a
card's title row). An **edge** has a `source` and a `target`, and may name a
`sourcePort` (an output; `out` by default) and a `targetPort` (an input; `in`
by default), a `kind`, a `color` (one, or `[from, to]` to fade between), a
`label`, and `data`. An edge naming a node or port that doesn't exist is left out and
reported in `problems`, as are duplicate ids and unknown kinds.

## Levels, containers, stacks, and badges

Cards show at three **levels of detail**: full (every row), compact (the
title row, its rows' ports merged), or a glyph. Zooming out steps them down
(`levelZoom`); buttons above a hovered or selected node set its level by
hand, and a node's `level` fixes it. A **container** (`shape: "container"`,
the presets' `group`) holds the nodes naming it as their `parent`, at
positions relative to it; its inputs and outputs are ports on its border,
facing both ways, so an edge from outside meets one and an edge from inside
leaves it. Collapsed, a container is a card whose rows are its border ports.
A glyph's `stack` draws a few alike as layers; a node's `badge`
(`{"text": "2", "color": ..., "title": ...}`) sits at its upper right. A
glyph kind's `size: "small"` draws its shape and icon at two thirds, for
minor nodes (a waypoint, an aside) that should say what they are without
competing with the ones that matter; its ring keeps its width, and
`node_size` and reflow know its size.

A node or edge that's `muted` is drawn faint (off the path a reader follows,
switched off, filtered but kept), whole again while hovered or selected; a
muted container mutes what's inside it. A `className` is added to a node's
or edge's element, for what the vocabulary can't say.

## Status and marks

A node's `status` (from the vocabulary's `statuses`; the workflow preset has
pending, running, done, failed, blocked, and skipped) shows as an icon in ink
at a card's title row's right, or a glyph's lower left; its word shows at
once on hover. Ink, because a card's border may already be a confidence: the
icon's shape says the status, as a kind's icon says the kind. A status may
have an `accent` if the app wants one. `statusStyle` shows the `"icon"`
(default), the `"word"`, `"both"`, or `"none"`. A card's `progress` (0 to 1)
is a line along its title row's foot.

Marks set a node or edge apart without changing what it means (new,
proposed, removed, added by a person): an app's own, in the vocabulary's
`marks`, each with a `label` (its word), an `outline` (a color for its chip
and edge halo, if the app wants one), `dash`, and `strike`. A node's `marks`
show as chips with their words, right-justified above it, where its status
sits; an edge's as a halo beneath it.

```python
class Audit(WorkflowGraph):
    vocabulary = {"marks": {"new": {"label": "new"}, "removed": {"label": "removed", "strike": True}}}


graph = Audit()
graph.add_card("search", kind="task", status="running", progress=0.4, marks=["new"])
```

A mark whose spec says `toggle` is a person's to set on the canvas, such as
"pinned": every node offers it, as a button in a card's title row (before
the status) or on a disc at a glyph's lower right, with its `icon` (`"pin"`,
built in, by default; or `{"path": ...}` in a 14 × 14 box). On, the icon is
filled and always shown; off, it's outlined and shows while the node is
hovered or selected, its `offer` (say, "Pin") as its word. A click flips it
at once, without selecting the node, and reports `toggledMark`
(`{id, mark, on}`, and the node's `data`); the canvas keeps the person's
choice until the app sends a different value for it (the node's `marks`
naming it or not), so the app can just save it. The slots are kept on or
off, so a card's size never changes when it's pinned. On an edge, a toggle
mark is an ordinary mark.

```python
class Pinning(WorkflowGraph):
    vocabulary = {
        "marks": {"pinned": {"label": "Pinned", "offer": "Pin", "toggle": True}},
    }


graph = Pinning()
graph.add_card("search", kind="task", marks=["pinned"])  # pinned already
```

## Sizes, for laying out

siftflo places nothing: positions are the app's. To place nodes without
overlap before the browser draws them, `graph.node_size(id)` gives a node's
width and height as drawn (at its level, or `level=`), and
`graph.label_box(id)` the room a glyph's label takes outside it, from its
center. Mark chips sit above a node, outside its size; reflow counts them
as part of its room. The measures live in `geometry.json`, which the canvas
reads too, and a browser test holds the two to within a pixel.

```python
width, height = graph.node_size("claim")  # a card: from its top-left corner
room = graph.label_box("rate")  # a glyph's label: {x, y, width, height}
top = graph.header_height("group")  # a container's children go below this
least = graph.container_min_height("group")  # its header and border ports
```

A container is the size the app gives it, but never shorter than its header
and the border ports down its busier side need (`container_min_height`): the
canvas draws it that tall, and `node_size` says so.

Its border ports run down each side from below its header, or, with
`portSpacing: "even"` (on its kind or itself), spread evenly along each side,
one alone at the middle.

`graph.port_positions(id)` says where edges meet any node, as `{port: (x,
y)}` from its top-left corner: a card's rows level with each row, a
container's border ports down its sides, and every node's `"in"` and `"out"`
(where an edge without a port meets it: at a card's or container's title, at
a glyph's sides). Collapsed, or drawn as a glyph, a node's ports all meet at
its title or its middle; pass `level=` to ask how it would be drawn. So an
app can lay nodes out level with what they're tied to:

```python
for port, (x, y) in graph.port_positions("task").items():
    ...  # place the child fed by `port` at height y
```

## Text that wraps

A title is one line, cut short with "…", unless its node or kind says
`titleLines` (a statement, say: `titleLines: 4`). A `description`, beneath
the title, says what a card or container is for, in up to three lines; a
`note` follows the rows, in up to three. A rule separates a description
from the rows below it (or a container's description from its border
ports), and a container's title and description sit together on the card's
color. A compact card shows its title alone (the description in its
tooltip); a glyph's description is its tooltip.

How text wraps depends on the font, which Python can't see, so neither side
asks it: both wrap with one table of character widths (`text.json`, the
widest of the theme's fonts, with a margin), the same rule (words while they
fit; a word too wide broken where it must be; "…" past the last line), and
the same arithmetic, and the canvas draws exactly those lines. So
`node_size` is exact, `graph.node_text(id)` gives the lines themselves, and
nothing moves when the page's font loads. The table leans wide, so a line
may end a little short of the card's edge, never past it.

```python
graph.add_card("claim", kind="claim", title=statement, title_lines=4,
               description="From three sources that disagree.")
graph.add_container("checks", kind="group", title="Check sources",
                    description="Weighs independent reports against the official account.")
```

## Collapsing, and reflow

A container collapses and expands by its level buttons, or by
double-clicking it (`collapseOnDoubleClick`; still reported as
`doubleClickedNode`). Lay the graph out with every container expanded:
collapsed, a container gives up room, and the canvas closes it along the
flow (`reflow`: `"right"`, the default, `"down"`, or `"none"`). Everything
beyond its far edge moves back together, as far as it can without coming
closer than `reflowGap` (by default, the smallest gap between neighbors in
your layout) to a node that stayed, so columns stay columns and nothing
lands on anything. Positions depend only on which containers are collapsed,
never on the order, and expanding returns exactly. Edges to a hidden child
are drawn to its container. Each change is reported as `changedLevel`,
with every moved node's position; a node's `level` from the app wins over a
person's choice when it changes, so "expand all" is a graph with every
container's `level` set to `"full"`. Python works out the same positions:

```python
graph.reflowed({"task": "compact"})  # {"verify": {"x": 320, "y": 60}, ...}
```

## Labels

Edge labels, and labels drawn outside a node (a container's border ports),
show `"always"`, while hovered or selected (`"hover"`: an edge's label while
it, or a node at either end, is), or `"off"`: `edgeLabels` and
`portLabels`. Switching redraws nothing. A card's rows are its content, and
always show. An edge kind's `labels` (`"always"`, `"hover"`, or `"off"`)
wins over `edgeLabels` for edges of that kind: an app whose quotes carry
the point shows them always, the rest on hover.

## A legend, for the app's own panel

siftflo draws no legend on the canvas: an app's legend sits beside it, and
holds what siftflo shouldn't own (a scale for its data colors, clicks that
hide a kind). What siftflo gives is each entry, drawn as the canvas draws
it, from the same drawings (`icons.json`, which the canvas reads too), so
the legend never drifts from the canvas:

```python
for entry in graph.legend(size=18):  # the kinds in use; in_use=False: all
    entry["section"], entry["name"], entry["word"]  # "edges", "quote", "quotes"
    entry["svg"]  # SVG markup in currentColor, for inline use
    entry["src"]  # a data: URI, for html.Img (pass color= for an image)
```

Entries are the node kinds (their family's shape with their icon), edge
kinds (a short line, dashed and ended as drawn), statuses (their icons),
and marks (their chips; a toggle mark's icon, filled) a graph uses, in that
order. A kind's word is its
spec's `label`, else its name.

## Highlighting from beside the canvas

An app often points into the canvas from beside it: hovering an entry in a
list (a finding, a search result) lights up the nodes it's about.
`highlighted` is a list of node ids, drawn with a ring set off by a gap and
lit from behind by a glow, in `--sf-highlight`; a muted node is drawn whole
while it's highlighted, and a node hidden in a collapsed container lights
the container. Changing it redraws no node, so a page's own script can set
it as the pointer moves, with no trip to the server:

```js
dash_clientside.set_props("flow", {highlighted: ["search", "rank"]});
```

Ids the graph lacks are ignored. The canvas never sets `highlighted` itself:
a person's own choice is `selectedNodes`.

### Whose attention

When several are pointing (a person, an assistant talking about nodes,
teammates looking at them), `highlighted` takes groups, most recent first.
Each node shows the ring and glow of the latest group naming it, and
everyone looking at it as small faces above its upper left: a group's
`initials`, else its `label`'s first letter, or an `icon`. A person's own
pointing can be the ring alone (`face=False`). Colors are any CSS colors,
the theme's `--sf-highlight` when none is given.

```python
from siftflo import attention

highlighted = [
    attention(["rank"], color="#a000aa", face=False),  # you, just now
    attention(["rank", "cite"], color="#2f8f8f", label="Assistant", icon="work"),
    attention(["cite"], color="#d08700", label="Ana"),
]
```

## Callouts

Notes on the canvas, anchored to a node, a port, or an edge:

```python
graph.add_callout(
    "rate-note",
    "Read from the tariff's 2026 schedule.",
    on="rate",  # a node; or ("claim", "supports"), a port; or an edge's id
    kind="agent",  # the vocabulary's: an icon and an accent
    author="Task agent",
)
Flow(graph, id="flow", calloutMode="shown")  # or "hidden" (marks), "hover", "list"
```

A callout is drawn beside a rule, with a leader to its anchor. Dragged, it
stays where it's left and reports `movedCallout` (`{id, offset}`): send the
offset back in the callout's `offset` to keep it there. Several on one
anchor open one above another; hidden, they share one mark with their count,
which opens them all. A callout on something a collapsed container hides
points at the container until it's expanded again.

## Vocabularies

Two presets ship: **workflow** (cards for tasks, tools, and models; glyphs
for values and documents) and **provenance** (glyphs for agents, records,
and values; cards for activities, assessments, and claims; ports marking an
argument's bearing by shape; what an activity generated drawn as a hollow
arrow, its outline in the edge's color; edges that carry no confidence left
uncolored). Extend one with the app's own kinds:

```python
from siftflo import PROVENANCE, ProvenanceGraph, extend

ours = {
    "ports": {"weighs": {"shape": "diamond", "fill": "muted"}},
    "edges": {"cites": {"dash": "dotted", "takesColor": False}},
}


class RatesGraph(ProvenanceGraph):
    """Our kinds, merged over the provenance preset's, down the chain."""

    vocabulary = ours


assert RatesGraph.vocabulary == extend(PROVENANCE, ours)  # the whole, merged
```

Every field a kind may set is in `siftflo.presets`' docstring. An edge
kind with `outline: True` is drawn as a band in the card's color, its rims
and a hollow head in the edge's color (or the line color), above the edges
that aren't outlined. Ring and edge
widths are `measures` (`{"ring": 1.5, "edge": 2.0}`, the defaults); light,
dark, or the browser's setting is `colorMode`.

## Events

Each is a prop a callback reads: `clickedNode`, `doubleClickedNode`,
`clickedEdge`, `clickedPort` (`{node, port, side}`), `clickedPane` (where,
in the graph's coordinates), `selectedNodes`, `selectedEdges`,
`changedLevel`, `toggledMark`, `clickedCallout`, `movedCallout`, and
`problems`. Clicks
carry a `time`, so clicking the same thing twice is two events, and the
clicked item's `data` (a port's, its node's).

## Theming

The look is CSS variables on the frame (`.siftflo`): `--sf-ink`,
`--sf-muted`, `--sf-line`, `--sf-edge`, `--sf-ground`, `--sf-card`,
`--sf-glyph`, `--sf-selection`, `--sf-highlight`, `--sf-font`, and others,
light and dark.
siftflo's styles sit in a CSS cascade layer after React Flow's, so an app's
own CSS overrides them without fighting specificity. The canvas's few words
(the level buttons' names, a note mark's spoken label) are `labels`, over
its English: `labels={"compact": "Kompakt", "detail": "Detail: {level}"}`.

## Development

siftflo is JavaScript (the canvas, under `src/`) and Python (the package,
`siftflo/`). The bundle and the component classes are built, not committed:

```bash
poetry install
poetry run poe setup         # npm ci (Node 22 or later), and Chromium
poetry run poe build         # webpack, then Dash's component generator
poetry run poe check         # build, format, lint, tests
poetry run poe test-browser  # the canvas in a Dash app, in headless Chromium
```

Releases are tagged with `poetry run poe release`; pushing the tag publishes
to PyPI, building the bundle from the tag in the same job.

## License

Apache-2.0. The bundle includes React Flow, zustand, and other packages under
their own licenses: see [NOTICE](NOTICE).

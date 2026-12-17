<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/siftech/siftflo/main/docs/assets/siftflo-logo-dark.png">
    <img alt="siftflo" src="https://raw.githubusercontent.com/siftech/siftflo/main/docs/assets/siftflo-logo-light.png" width="420">
  </picture>
</h1>

<p align="center">
  <a href="https://github.com/siftech/siftflo/actions/workflows/check.yml"><img alt="Check" src="https://github.com/siftech/siftflo/actions/workflows/check.yml/badge.svg"></a>
  <a href="https://github.com/siftech/siftflo/blob/main/pyproject.toml"><img alt="Python" src="https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fsiftech%2Fsiftflo%2Fmain%2Fpyproject.toml"></a>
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
from siftflo import Flow

dash._dash_renderer._set_react_version(siftflo.REACT_VERSION)  # or REACT_VERSION=19.2.4
app = dash.Dash(__name__)

app.layout = html.Div(
    [
        Flow(
            id="flow",
            preset="provenance",
            nodes=[
                {
                    "id": "rate",
                    "kind": "value",
                    "position": {"x": 60, "y": 80},  # a glyph's center
                    "title": "energy rate",
                    "value": "0.142 USD/kWh",
                },
                {
                    "id": "claim",
                    "kind": "claim",
                    "position": {"x": 240, "y": 50},  # a card's top-left corner
                    "title": "Payback ≤ 10 yr",
                    "inputs": [
                        {"id": "supports", "value": "the rate", "kind": "supports"},
                    ],
                },
            ],
            edges=[{"source": "rate", "target": "claim", "targetPort": "supports"}],
            style={"height": 500},
        ),
        html.Pre(id="clicked"),
    ],
)


@app.callback(Output("clicked", "children"), Input("flow", "clickedPort"))
def show(port):
    return f"{port}"
```

## Nodes and edges

A **node** has an `id`, a `kind` (from the vocabulary: its shape, family, and
icon), a `position`, and a `title`.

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
by default), a `kind`, a `color` (one, or `[from, to]` to fade between), and
a `label`. An edge naming a node or port that doesn't exist is left out and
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
(`{"text": "2", "color": ..., "title": ...}`) sits at its upper right.

## Callouts

Notes on the canvas, anchored to a node, a port, or an edge:

```python
Flow(
    ...,
    callouts=[
        {
            "id": "rate-note",
            "kind": "agent",  # the vocabulary's: an icon and an accent
            "author": "Task agent",
            "text": "Read from the tariff's 2026 schedule.",
            "anchor": {"node": "rate"},  # or {"edge": id}, {"node": id, "port": id}
        },
    ],
    calloutMode="shown",  # or "hidden" (marks), "hover", "list"
)
```

A callout is drawn beside a rule, with a leader to its anchor. Dragged, it
stays where it's left and reports `movedCallout` (`{id, offset}`): send the
offset back in the callout's `offset` to keep it there.

## Vocabularies

Two presets ship: **workflow** (cards for tasks, tools, and models; glyphs
for values and documents) and **provenance** (glyphs for agents, records,
and values; cards for activities, assessments, and claims; ports marking an
argument's bearing by shape; edges that carry no confidence left
uncolored). Extend one with the app's own kinds:

```python
from siftflo import Flow, PROVENANCE, extend

vocabulary = {
    "ports": {"weighs": {"shape": "diamond", "fill": "muted"}},
    "edges": {"cites": {"dash": "dotted", "takesColor": False}},
}
Flow(preset="provenance", vocabulary=vocabulary)  # merged in the browser
mine = extend(PROVENANCE, vocabulary)  # the same merge, in Python
```

Every field a kind may set is in `siftflo.presets`' docstring. Ring and edge
widths are `measures` (`{"ring": 1.5, "edge": 2.0}`, the defaults); light,
dark, or the browser's setting is `colorMode`.

## Events

Each is a prop a callback reads: `clickedNode`, `doubleClickedNode`,
`clickedEdge`, `clickedPort` (`{node, port, side}`), `clickedPane` (where,
in the graph's coordinates), `selectedNodes`, `selectedEdges`,
`changedLevel`, `clickedCallout`, `movedCallout`, and `problems`. Clicks
carry a `time`, so clicking the same thing twice is two events.

## Theming

The look is CSS variables on the frame (`.siftflo`): `--sf-ink`,
`--sf-muted`, `--sf-line`, `--sf-edge`, `--sf-ground`, `--sf-card`,
`--sf-glyph`, `--sf-selection`, `--sf-font`, and others, light and dark.
siftflo's styles sit in a CSS cascade layer after React Flow's, so an app's
own CSS overrides them without fighting specificity.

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

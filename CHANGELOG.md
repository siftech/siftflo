# Changelog

Notable changes to siftflo, newest first: what changed, and what callers must
do about it. The layout follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
with entries under Added, Changed, Fixed, and Removed. Versions follow
[Semantic Versioning](https://semver.org/); below 1.0, a minor version may
break things, so such entries start with **Breaking:** and say what to change.

## Unreleased

## 0.15.0 (2026-12-18)

### Added

- Outlined edges (proposal 23, round 17): an edge kind's `outline: true`
  draws it as a band in the card's color, its rims and a hollow head at
  its end in the edge's color (a confidence, fading from source to target
  as lines do; else the line color). At the default edge measure, the band
  is 8 px wide, its rims 2.4, its head 15.8 px across and 11 long
  (`icons.json`'s `edges.outline`, scaled by the edge measure; a kind's
  `weight` widens the band and head). Its kind's dash and opacity apply;
  its `mid` and `end` aren't drawn. Outlined edges are drawn after the
  rest, so a band crossing a line hides it, as a bridge does. The legend
  draws an outlined kind as it's drawn, its inside cut out. `check()`
  reports an `outline` other than true or false ("unknown choice").

### Changed

- The provenance preset's `generation` and `alternative` are outlined, in
  place of a middle chevron, so what an activity made reads apart from
  what it used. An app that wants the chevron back sets
  `{"generation": {"outline": False, "mid": "chevron"}}` in its vocabulary.
- The "or" arc across alternatives is drawn by the last of them (it was
  the first), so no band of the group covers it; outside an outlined
  edge's head.

## 0.14.0 (2026-12-18)

### Added

- `port_positions` for every node (proposal 21): a card's rows level with
  each row, a glyph's at its sides' middle, and every node's `"in"` and
  `"out"`, at its title (or a glyph's sides). A compact card, a collapsed
  container, or any node drawn as a glyph meets all its ports there too.
  `level=` asks how a node would be drawn at that level. A browser test
  holds the canvas to it for each shape.
- Several callouts on one anchor (proposal 22) open apart, each one above
  the last and a little to its left, so leaders don't cross the notes below
  them; a callout with its own `offset` (or dragged) keeps its place.
  Hidden, or in the hover mode, they share one mark showing their count;
  clicking (or hovering) it opens them all. In the list mode, their numbers
  sit side by side.

### Changed

- A callout on a node, port, or edge that a collapsed container hides
  points at that container (proposal 20), as edges do, and goes back when
  it's expanded.
- **Breaking:** a container's `port_positions` now includes `"in"` and
  `"out"`, besides its border ports. Code that read every entry as a border
  port should keep only its rows' ids.

## 0.13.0 (2026-12-18)

### Added

- Toggle marks: a mark whose spec says `toggle` (such as "pinned") is a
  person's to set on the canvas. Every node offers it, as a button in a
  card's (or container's) title row, before its status, or on a disc at a
  glyph's lower right, with its `icon` (`"pin"`, new among the built-in
  icons, by default; or `{"path": ...}`). On, the icon is filled and always
  shown; off, it's outlined and shows while the node is hovered or
  selected (or the button has keyboard focus), its `offer` ("Pin") as its
  word. A click flips it at once, without selecting the node, and reports
  `toggledMark` (`{id, mark, on, time}`, and the node's `data`). The canvas
  keeps the person's choice until the app sends a different value for that
  mark on that node, so an app can save the change without sending the
  graph back. On an edge, a toggle mark is an ordinary mark.
- `siftflo.geometry.toggle_marks(vocabulary)`: the vocabulary's toggle
  marks, in order. The legend draws a toggle mark as its icon, filled.

### Changed

- **Breaking, for layouts with wrapped titles:** in a vocabulary with
  toggle marks, a wrapped title (`titleLines` over 1) gives each toggle
  mark a 14 px slot and a gap, on or off, so pinning never changes a card's
  size; such titles may take a line more than before. `node_size`,
  `node_text`, `header_height`, and reflow count it. Vocabularies without
  toggle marks are unchanged.

## 0.12.1 (2026-12-18)

### Fixed

- A node's level buttons stay while the pointer crosses the gap between the
  node and them (6 px, or 26 above mark chips), and go 300 ms after it has
  left both. They used to vanish the moment it left the node, so they could
  only be reached by selecting the node first, or by a quick flick across
  the gap.

## 0.12.0 (2026-12-18)

### Added

- A container's `portSpacing` (its kind's, or its own; `port_spacing=` in
  `add_container`): `"top"` (the default, as before: each side's border
  ports run down from below the header, `portStep` apart) or `"even"`:
  each side's spread along the body below the header, port i of n at
  (i + ½)/n of it, each side on its own, so a lone port sits at the middle.
  A container is drawn tall enough that even ports are never closer than
  `portStep`.
- `graph.port_positions(id)` (and `siftflo.geometry`'s): each border
  port's center, from the container's top-left corner, as drawn, so an app
  can lay children out level with the ports that feed them;
  `geometry.container_height` (the height drawn).
- `check()` (and the canvas) report a node's own `portSpacing` outside its
  choices, as "unknown choice" for the node; a kind's, for the kind.

## 0.11.1 (2026-12-18)

### Fixed

- A container's children are drawn above the edges among them, as nodes
  are above edges everywhere else. siftflo lifted those edges a level (so
  the container wouldn't cover them), but React Flow already draws an edge
  at its deeper end's level, so the lift drew them over the children; it's
  gone, at every depth.
- A selected container draws the selection ring, as a card does.
- A container's header ends in one line where border ports follow its
  description: the band's own bottom border, in place of a rule above a
  strip of the card's color. Its height (`header_height`) is unchanged.

## 0.11.0 (2026-12-18)

### Added

- `graph.container_min_height(id)` (and `siftflo.geometry`'s): an expanded
  container's header, then its border ports down its busier side, and room
  below the last. The ports' spacing moved to `geometry.json`
  (`container.portsBelow`, `portStep`, `portsEnd`), read by the canvas and
  Python.

### Changed

- A description followed by rows (or a container's description followed by
  border ports) has a rule under it, as between inputs and outputs, in
  place of the gap; `node_size` and `header_height` count it, so such cards
  and headers are 4 px taller.
- A container's header (its title row and description) is one band on the
  card's color; the tinted area begins below it.
- A container is never drawn shorter than `container_min_height`: given
  less, the canvas draws it that tall, and `node_size` and reflow say so.
  Nothing moves: it only grows at the bottom.

## 0.10.0 (2026-12-17)

### Added

- Whose attention is on which nodes (round 13): `highlighted` also takes
  groups, most recent first, `{ids, color, label, initials, icon, face}`
  (`siftflo.attention()` builds one). Each node shows the ring and glow of
  the latest group naming it, in that group's color, and everyone looking
  at it as faces above its upper left (initials, else the label's first
  letter, or an icon; the latest on top). A group with `face: false` (a
  person's own pointing) is its ring alone. A plain list of ids works as
  in 0.7.0. Rings stay style rules (no node redrawn); faces are a layer
  over the canvas that follows the nodes.
- The glow's parts as variables (`--sf-highlight-band`,
  `--sf-highlight-strength`, `--sf-highlight-blur`,
  `--sf-highlight-spread`); `--sf-highlight-glow` is now worked out on
  each node from its own `--sf-highlight`, so a group's color glows as the
  theme's does. An app that set `--sf-highlight-glow` on the frame sets it
  on `.react-flow__node` instead.

## 0.9.0 (2026-12-17)

### Added

- `FlowGraph.legend(size=, color=, in_use=, edge_measure=, id_prefix=)`
  and `siftflo.legend`: a legend's entries for the app's own panel beside
  the canvas, `{section, name, word, svg, src}` for each node kind, edge
  kind, status, and mark in use (or every one the vocabulary has), drawn as
  the canvas draws them: a node kind's family shape with its icon cut out,
  an edge kind's line (width, dash, chevron, end mark, opacity), a status's
  icon, a mark's chip. SVG markup in `currentColor`, and the same as a
  `data:` URI for `html.Img`. No colors of data: the app draws its scale.
- A `label` on node and edge kinds: the kind's word in a legend.

### Changed

- The canvas's drawings (family shapes, icons, status icons, edge widths,
  dashes, and the chevron) moved to `siftflo/icons.json`, read by the
  canvas and by Python, as the measures moved to `geometry.json`. Nothing
  draws differently.

## 0.8.0 (2026-12-17)

### Added

- `titleLines` on a node or its kind: its title wraps to that many lines
  (one by default, cut short as before).
- `description` on cards and containers (beneath the title, up to three
  lines, muted; the tooltip at compact, and a glyph's tooltip); the
  builders take `description=` and `title_lines=`.
- `graph.header_height(id)`: an expanded container's header (its title
  row and description at its width), so the app places its children below
  it; its border ports start below it too.
- `graph.node_text(id)` and `siftflo.text` (`wrap_text`, `text_width`):
  the lines a node's text is drawn in. Python and the canvas wrap with one
  table of character widths (`text.json`: the widest of Inter and Arial,
  with a 5% margin for the system fonts of the theme's stack), the same
  rule, and the same arithmetic, and the canvas draws exactly those lines,
  so sizes stay exact.
- The title row's and description's measures in `geometry.json`
  (`card.titleRow`, `card.description`, `card.textInset`, `card.noteSize`),
  read by the CSS as variables.

### Changed

- **Breaking:** a note takes the lines it wraps to (up to three), not
  always three, so a card with a short note is shorter than in 0.7.0
  (`node_size` says by how much). Lay out again with `node_size` if you
  cached heights.

## 0.7.0 (2026-12-17)

### Added

- `highlighted`: node ids an app points at from beside the canvas (a list
  entry hovered), drawn with a ring set off by a gap and a glow in
  `--sf-highlight` (round 12b), whole even when muted; a node hidden in a
  collapsed container lights the container, and unknown ids are ignored.
  The canvas writes one style rule for the ids, so changing it redraws no
  node, and a page's script can set it with `dash_clientside.set_props`.
  The look's parts are variables (`--sf-highlight-ring`,
  `--sf-highlight-gap`, `--sf-highlight-glow`), stronger in dark mode.
- A glyph kind's `size: "small"`: its shape, icon, and stack at two thirds
  (`geometry.json`'s `glyph.sizes`), its ring the same width as any
  glyph's, pictures unchanged; `node_size`, `label_box`, and reflow agree.
- An edge kind's `labels` (`"always"`, `"hover"`, `"off"`), over
  `edgeLabels` for edges of that kind.
- `check()` reports a kind's `size` or `labels` outside its choices
  (`"unknown choice"`, once per kind, as the canvas does); it's drawn as if
  unset. `siftflo.graph.CHOICES` lists them.

## 0.6.0 (2026-12-17)

### Added

- A node's `status`, from a new vocabulary section, `statuses` (`icon`,
  `label`, and an optional `accent`); the workflow preset has pending,
  running, done, failed, blocked, and skipped. It shows as an icon in ink at
  a card's or container's title row's right (a glyph's lower left), its word
  at once on hover; `statusStyle` shows the `"icon"` (default), the
  `"word"`, `"both"`, or `"none"`. Ink, because a card's border may already
  be a confidence (round 11b). A card's `progress` (0 to 1), a line along
  its title row's foot. Its spoken label is `labels`' `"status"`
  ("Status: {label}").
- Marks, from a new vocabulary section, `marks` (`label`, `outline`,
  `dash`, `strike`): a node's `marks` show as chips with their words,
  right-justified above it; an edge's as a halo beneath it (its words on
  hover); `strike` draws a line through a card's title, an ✕ across an
  edge. The level buttons rise above a marked node's chips.
- Builders take `status=`, `progress=`, and `marks=` (`marks=` on edges
  too); `check()` reports an unknown status (drawn as the default) and an
  unknown mark (left out), as the canvas does. A marked node's room in a
  reflow includes its chips.

## 0.5.0 (2026-12-17)

### Added

- Reflow: a collapsed container's space closed along the flow (`reflow`:
  `"right"`, `"down"`, or `"none"`). The app lays out with containers
  expanded; everything beyond a collapsed one's far edge moves back
  together, as far as it can, never closer than `reflowGap` (by default
  the smallest gap between neighbors in the app's layout) to a node that
  stayed. Positions depend only on the levels in force, never on the order
  of collapsing; expanding returns exactly; zoom's levels never move
  anything. `siftflo.reflow` and `FlowGraph.reflowed(levels)` work out the
  same positions in Python, held to the canvas by a browser test.
- A container collapses and expands by double-click
  (`collapseOnDoubleClick`, on by default; still reported as
  `doubleClickedNode`).
- `changedLevel` carries `moved`: every node the reflow moved, where it put
  them (as the app places them).

### Changed

- **Breaking:** containers' collapsing now moves what lies beyond them
  (`reflow="right"` by default); pass `reflow="none"` to keep 0.4.0's
  behavior.
- Edges to or from a node hidden inside a collapsed container are drawn to
  the container (its `in` or `out`) instead of disappearing; an edge inside
  one is left out while it's collapsed.
- A node's `level` from the app wins over a person's choice when it
  changes (before, a person's choice always won); a graph sent again with
  the same level leaves a person's choice alone.

## 0.4.0 (2026-12-17)

### Added

- Sizes in Python, for laying out (`siftflo.geometry`): `node_size` and
  `label_box`, and `FlowGraph.node_size(id)`, `FlowGraph.label_box(id)`,
  and `FlowGraph.node(id)`. A node's width and height as drawn, at its
  level or one given: a card's from its title, rows, divider, note, and
  border; a container's area, or collapsed, a card; a glyph's out to its
  ring and stack; and the room a glyph's label takes outside it. The
  measures live in `siftflo/geometry.json`, which the canvas reads too
  (cards', labels', and containers' sizes as CSS variables on the frame),
  and a browser test holds Python to the drawn size within a pixel.
- `edgeLabels` and `portLabels`: `"always"` (as before), `"hover"` (an
  edge's label while it, or a node at either end, is hovered or selected;
  a container's border-port labels while it is), or `"off"`. Switching
  redraws nothing.
- `muted`, on a node or an edge: drawn faint (`--sf-muted-opacity`),
  whole again while hovered or selected; a muted container mutes what's
  inside it. `className`, on a node or an edge, added to its element. The
  builders take `muted=` and `class_name=`.

### Changed

- A card's note is clamped at three lines (its whole text on hover), so a
  card's height has a most Python can work out.
- The README's badges read PyPI now that siftflo is there: its version,
  and the Python versions its classifiers name.

## 0.3.0 (2026-12-17)

### Added

- Graphs built in Python (`siftflo.graph`): `FlowGraph`, with the default
  kinds alone, and `WorkflowGraph` and `ProvenanceGraph`, with siftflo's
  presets. A subclass declares the kinds it adds or changes in its
  `vocabulary` class attribute, merged over its parent's, down the chain
  (an instance may add its own, too). Builders: `add_card`, `add_glyph`,
  `add_container`, `add_edge`, and `add_callout`, each returning the new
  id, with `row` and `badge` for a card's rows and a node's badge. They
  take Python's names (`target_port`, `label_position`, `at=(x, y)`) and
  write the canvas's. A kind of another shape is refused by the wrong
  builder (`add_card(kind="value")`, where `value` is a glyph).
- `FlowGraph.check()` (and `check_graph()` for a dict): the problems the
  canvas would report, in its order and words, so a test can catch a bad
  graph without a browser. A browser test holds the two to the same
  answers.
- `FlowGraph.to_plotly_json()`: a callback may return a graph as it is,
  and Dash encodes it. `FlowGraph.from_dict()` reads the prop back (a
  callback's State) to change and return.
- A node's or edge's `data`: the app's own, which the canvas ignores and
  sends back with the item's clicks (`clickedNode`, `doubleClickedNode`,
  `clickedPort` with its node's, `clickedEdge`).
- `labels`: the canvas's few words (the level buttons' names and spoken
  labels, a note mark's), over its English.

### Changed

- **Breaking:** the graph is one prop, `graph`
  (`{nodes, edges, callouts, vocabulary, preset}`), taken first:
  `Flow(graph, id="flow")`, a `FlowGraph` or a dict of that shape. The
  props `nodes`, `edges`, `callouts`, `preset`, and `vocabulary` are gone:
  pass `Flow({"preset": "provenance", "nodes": ..., "edges": ...})`, or
  build a `ProvenanceGraph`. Without a `preset`, the graph's vocabulary is
  the whole of it (the graph classes send theirs merged already); 0.2.0
  drew with the workflow preset by default.
- `Flow` is now a thin class over the one Dash generates (which is
  internal), so that it can take the graph first.

## 0.2.0 (2026-12-17)

### Added

- Levels of detail: a card (or container) shown full, compact (its title
  row, its rows' ports merged into one in and one out), or as a glyph.
  Zooming out steps cards down (`levelZoom`, `{"compact": 0.55, "glyph":
  0.3}` by default; `False` turns it off); buttons above a hovered or
  selected node set its level by hand, which it then keeps; a node's
  `level` fixes it from the app. A person's choice is reported as
  `changedLevel`.
- Containers (`shape: "container"`, the presets' `group` kind): nodes
  naming one as their `parent` are drawn inside it, at positions relative
  to it; its inputs and outputs are ports on its border, each facing both
  ways (arrived at from outside, left from inside, and the reverse).
  Collapsed, it's a card whose rows are its border ports, its children
  hidden.
- Stacks: a glyph's `stack` (how many alike) draws layers behind it, one
  border around them all when colored, and adds the count to its title.
- Badges: a node's `badge` (`{text, color, title}`) at its upper right.
- Alternatives: an edge kind with `"join": "any"` (the provenance preset's
  `alternative`) draws one arc across its edges arriving at the same port.
- Callouts (`callouts`, `calloutMode`): notes anchored to a node, a port,
  or an edge, beside a rule with a leader to their anchor; dragged anywhere
  (`movedCallout` reports the offset, which the app can send back);
  hidden as note marks a click opens, opened on hover, or listed at the
  canvas's edge with numbered marks; `clickedCallout`. Callout kinds (an
  icon, an accent) are a new vocabulary section, `callouts`.
- Problems also report a missing parent and a callout anchored to nothing.
- siftflo's logo (`docs/assets`): a card taking three inputs, its edge
  plugging into the i's dot, ringed in teal; light, dark, and one-color,
  a square mark (an s card plugged into an f glyph), and a social card.
  The README's header shows it, with badges that read nothing from PyPI
  before siftflo is there.

## 0.1.0 (2026-12-17)

### Added

- `Flow`: a flow canvas for Dash on React Flow 13. Nodes are cards (a title
  row with the kind's badge, inputs as rows each with its port, outputs,
  a note) or glyphs (the kind's icon on its family's shape, or a picture
  cropped round or square, the label outside); edges run between ports,
  fading from one data color to another where their kind takes color.
- Vocabularies: node, port, and edge kinds as data, from a preset
  (`"workflow"`, `"provenance"`) extended by the app's own
  (`siftflo.presets.extend`, and the `vocabulary` prop).
- Events as props: `clickedNode`, `doubleClickedNode`, `clickedEdge`,
  `clickedPort`, `clickedPane` (in the graph's coordinates),
  `selectedNodes`, `selectedEdges`.
- `problems`: edges to missing nodes or ports are left out and reported,
  as are duplicate ids and unknown kinds, never looped on.
- `measures` (ring and edge widths), `colorMode` (light, dark, or the
  browser's), and the theme as CSS variables on the frame.

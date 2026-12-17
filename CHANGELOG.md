# Changelog

Notable changes to siftflo, newest first: what changed, and what callers must
do about it. The layout follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
with entries under Added, Changed, Fixed, and Removed. Versions follow
[Semantic Versioning](https://semver.org/); below 1.0, a minor version may
break things, so such entries start with **Breaking:** and say what to change.

## Unreleased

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

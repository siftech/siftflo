# Changelog

Notable changes to siftflo, newest first: what changed, and what callers must
do about it. The layout follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
with entries under Added, Changed, Fixed, and Removed. Versions follow
[Semantic Versioning](https://semver.org/); below 1.0, a minor version may
break things, so such entries start with **Breaking:** and say what to change.

## Unreleased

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

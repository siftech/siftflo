// Highlighting from outside the canvas (the frame's `highlighted`): an app
// points at nodes from beside the canvas (a list entry hovered, a finding,
// a search result), and they light up at once. The canvas writes one style
// rule naming the ids, so changing the list redraws no node: a pointer
// moving down a long list costs a stylesheet update, not a React render.
//
// The look is the theme's (round 12b, "C+"): a ring set off by a gap, lit
// from behind by a glow, in --sf-highlight. Its parts are variables
// (siftflo.css), so an app restyles it without knowing which nodes are lit.

/** A string for a CSS attribute selector, whatever characters an id has. */
function quoted(text) {
  const escaped =
    typeof CSS !== "undefined" && CSS.escape
      ? CSS.escape(text)
      : String(text).replace(/["\\]/g, (character) => `\\${character}`);
  return `"${escaped}"`;
}

/**
 * The ids to light: each highlighted id the graph has, or, when it's
 * hidden inside a collapsed container, the nearest container shown (as an
 * edge to a hidden node is drawn to it), so pointing at a hidden step
 * still shows where it is. Ids the graph lacks are ignored: the list may
 * have been built before the graph changed.
 */
export function litIds(highlighted, nodes) {
  if (!highlighted || !highlighted.length) {
    return [];
  }
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const lit = new Set();
  for (const id of highlighted) {
    let node = byId.get(String(id));
    while (node && node.hidden && node.parentId !== undefined) {
      node = byId.get(node.parentId);
    }
    if (node && !node.hidden) {
      lit.add(node.id);
    }
  }
  return [...lit];
}

/**
 * The rule that lights `ids` in the frame marked `frame`: each node drawn
 * whole (above muting), and its card, glyph, or container ringed. In
 * siftflo's cascade layer, as its own styles are, so an app's CSS wins.
 */
export function highlightRule(frame, ids) {
  if (!ids.length) {
    return "";
  }
  const scope = `.siftflo[data-sf-frame=${quoted(frame)}]`;
  const nodes = `:is(${ids
    .map((id) => `.react-flow__node[data-id=${quoted(id)}]`)
    .join(", ")})`;
  return [
    "@layer siftflo {",
    `  ${scope} ${nodes} { opacity: 1; }`,
    `  ${scope} ${nodes} :is(.sf-card, .sf-glyph, .sf-container) {`,
    "    outline: var(--sf-highlight-ring) solid var(--sf-highlight);",
    "    outline-offset: var(--sf-highlight-gap);",
    "    box-shadow: var(--sf-highlight-glow);",
    "  }",
    `  ${scope} ${nodes} .sf-glyph { border-radius: 50%; }`,
    "}",
  ].join("\n");
}

/** The frame's highlight, as a style element (nothing when none is lit). */
export function Highlight({ frame, ids }) {
  const rule = highlightRule(frame, ids);
  return rule ? <style data-sf-highlight="">{rule}</style> : null;
}

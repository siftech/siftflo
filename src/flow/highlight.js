// Attention from outside the canvas (the frame's `highlighted`): who is
// pointing at which nodes. A person hovering a list beside the canvas, an
// assistant talking about a node, a teammate looking at one: each is a
// group of ids, drawn as a ring set off by a gap and lit from behind by a
// glow (round 12b), in the group's color.
//
// Several at once (round 13, "C"): a node shows the ring of the latest
// group that names it (groups are given most recent first), and everyone
// looking at it as small faces above its upper left, so a whole team's
// attention stays light. A plain list of ids is one group in the theme's
// --sf-highlight, with no face, as in 0.7.0.
//
// Rings are style rules the canvas writes for the ids, so changing who
// looks at what redraws no node; faces are a layer over the canvas that
// follows the nodes (as callouts do), the only part that re-renders.

import { ViewportPortal, useInternalNodes } from "@xyflow/react";
import { Icon } from "./marks";

/** A string for a CSS attribute selector, whatever characters an id has. */
function quoted(text) {
  const escaped =
    typeof CSS !== "undefined" && CSS.escape
      ? CSS.escape(text)
      : String(text).replace(/["\\]/g, (character) => `\\${character}`);
  return `"${escaped}"`;
}

/**
 * The frame's `highlighted` as groups, most recent first: a plain id is in
 * the default group (the theme's highlight, no face), placed where its
 * first id is; an object is a group of its own ({ids, color, label,
 * initials, icon, face}). A face is shown when a group says who (a label,
 * initials, or an icon), unless it says `face: false`.
 */
export function attentionGroups(highlighted) {
  const groups = [];
  let plain = null;
  for (const entry of highlighted || []) {
    if (entry === null || entry === undefined) {
      continue;
    }
    if (typeof entry !== "object") {
      if (!plain) {
        plain = { ids: [], color: null, face: false };
        groups.push(plain);
      }
      plain.ids.push(String(entry));
      continue;
    }
    const says = Boolean(entry.label || entry.initials || entry.icon);
    groups.push({
      ids: (entry.ids || []).map(String),
      color: entry.color || null,
      label: entry.label || null,
      initials: entry.initials || null,
      icon: entry.icon || null,
      face: entry.face === undefined ? says : Boolean(entry.face) && says,
    });
  }
  return groups;
}

/**
 * Each lit node's ring (the latest group naming it) and faces (every group
 * naming it that shows one, latest first). A node hidden inside a collapsed
 * container lights the nearest container shown, as an edge to it is drawn
 * there; ids the graph lacks are ignored (a list may predate the graph).
 */
export function attentionOf(highlighted, nodes) {
  const groups = attentionGroups(highlighted);
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const shown = (id) => {
    let node = byId.get(id);
    while (node && node.hidden && node.parentId !== undefined) {
      node = byId.get(node.parentId);
    }
    return node && !node.hidden ? node.id : null;
  };
  const rings = new Map();  // node id -> the latest group's color (null: the theme's)
  const faces = new Map();  // node id -> groups, latest first
  for (const group of groups) {
    const seen = new Set();
    for (const id of group.ids) {
      const target = shown(id);
      if (target === null || seen.has(target)) {
        continue;
      }
      seen.add(target);
      if (!rings.has(target)) {
        rings.set(target, group.color);
      }
      if (group.face) {
        faces.set(target, [...(faces.get(target) || []), group]);
      }
    }
  }
  return { rings, faces };
}

/**
 * The rules that light the rings in the frame marked `frame`: each node
 * drawn whole (above muting), and its card, glyph, or container ringed in
 * its latest group's color. One rule per color, in siftflo's cascade
 * layer, as its own styles are, so an app's CSS wins.
 */
export function highlightRule(frame, rings) {
  if (!rings.size) {
    return "";
  }
  const byColor = new Map();
  for (const [id, color] of rings) {
    byColor.set(color, [...(byColor.get(color) || []), id]);
  }
  const scope = `.siftflo[data-sf-frame=${quoted(frame)}]`;
  const lines = ["@layer siftflo {"];
  for (const [color, ids] of byColor) {
    const nodes = `:is(${ids
      .map((id) => `.react-flow__node[data-id=${quoted(id)}]`)
      .join(", ")})`;
    // The group's color is the node's highlight; its glow is worked out
    // from it on the node (siftflo.css), so every group glows alike.
    const own = color ? ` --sf-highlight: ${color};` : "";
    lines.push(`  ${scope} ${nodes} { opacity: 1;${own} }`);
    lines.push(`  ${scope} ${nodes} :is(.sf-card, .sf-glyph, .sf-container) {`);
    lines.push("    outline: var(--sf-highlight-ring) solid var(--sf-highlight);");
    lines.push("    outline-offset: var(--sf-highlight-gap);");
    lines.push("    box-shadow: var(--sf-highlight-glow);");
    lines.push("  }");
    lines.push(`  ${scope} ${nodes} .sf-glyph { border-radius: 50%; }`);
  }
  lines.push("}");
  return lines.join("\n");
}

/** The frame's rings, as a style element (nothing when none is lit). */
export function Highlight({ frame, rings }) {
  const rule = highlightRule(frame, rings);
  return rule ? <style data-sf-highlight="">{rule}</style> : null;
}

/** A face's text: its initials, else its label's first letter. */
function initialsOf(group) {
  if (group.initials) {
    return group.initials;
  }
  return group.label ? Array.from(group.label.trim())[0].toUpperCase() : "";
}

/** One face: the group's color, its icon or initials, its label on hover. */
function Face({ group, above }) {
  return (
    <span
      className="sf-face"
      // The latest on top, where faces overlap.
      style={{ "--sf-face": group.color || "var(--sf-highlight)", zIndex: above }}
      title={group.label || undefined}
      role="img"
      aria-label={group.label || initialsOf(group)}
    >
      {group.icon ? (
        <svg aria-hidden="true" width="12" height="12" viewBox="0 0 14 14">
          <Icon icon={group.icon} color="currentColor" width={1.8} />
        </svg>
      ) : (
        initialsOf(group)
      )}
    </span>
  );
}

/**
 * Everyone looking at each node, as faces above its upper left: just past
 * its ring, and past the corner, where a hidden callout's mark sits. A
 * layer over the canvas that follows the nodes, so a change of attention
 * re-renders it alone.
 */
export function AttentionFaces({ faces }) {
  const ids = [...faces.keys()];
  const found = useInternalNodes(ids);
  if (!found.length) {
    return null;
  }
  return (
    <ViewportPortal>
      <div className="sf-attention">
        {found.map((internal) => {
          const origin = internal.internals.positionAbsolute;
          return (
            <div
              key={internal.id}
              className="sf-faces"
              data-node={internal.id}
              style={{ left: origin.x, top: origin.y }}
            >
              {faces.get(internal.id).map((group, index, all) => (
                <Face key={index} group={group} above={all.length - index} />
              ))}
            </div>
          );
        })}
      </div>
    </ViewportPortal>
  );
}

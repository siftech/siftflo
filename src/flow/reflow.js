// Reflow: closing a collapsed container's space along the flow, worked out
// exactly as siftflo.reflow (Python) works it out, so an app laying out on
// the server gets the canvas's answer. A browser test holds the two to the
// same positions.
//
// The app lays its graph out with every container expanded. A container
// shown collapsed gives up room along the flow; everything beyond its far
// edge moves back toward it, together, as far as it can: at most the room
// given up, never closer to a node that stayed than the reflow gap. Each
// layout is worked out from the app's positions and the levels in force
// (containers in flow order), so the order they were collapsed in never
// matters, and collapsing then expanding returns exactly.

import {
  cardBorder,
  containerMinHeight,
  descriptionHeight,
  hasPorts,
  GEOMETRY,
  glyphExtent,
  glyphScale,
  nodeText,
  nodeWidth,
  titleRowHeight,
} from "./geometry";
import { stackLayers } from "./graph";

const FALLBACK_GAP = 24;
const EPSILON = 0.5;

/** The level a node is drawn at, for sizing: a glyph always a glyph. */
function shownLevel(node, level) {
  return node.shape === "glyph" ? "glyph" : level || node.level || "full";
}

/** A node's width and height as drawn (siftflo.geometry.node_size). `node`
 * is the app's node with its kind's `spec` and its `shape`. */
export function nodeSize(node, level, ring) {
  const spec = node.spec || {};
  const shown = shownLevel(node, level);
  const { card, container } = GEOMETRY;
  if (shown === "glyph") {
    if (node.shape === "glyph") {
      const scale = glyphScale(spec, Boolean(node.image));
      const extent = glyphExtent(
        spec.family || "known",
        Boolean(node.image),
        Boolean(node.color),
        ring,
        scale,
      );
      const reach = stackLayers(node.stack) * GEOMETRY.glyph.stackStep * scale;
      return [(extent.x + reach) * 2, (extent.y + reach) * 2];
    }
    const extent = glyphExtent(spec.family || "doing", false, Boolean(node.color), ring);
    return [extent.x * 2, extent.y * 2];
  }
  if (node.shape === "container" && shown === "full") {
    return [
      node.width || spec.width || container.width,
      Math.max(node.height || container.height, containerMinHeight(node, spec)),
    ];
  }
  const width = nodeWidth(node, spec, node.shape, shown);
  const border = cardBorder(node, spec);
  const text = nodeText(node, spec, node.shape, shown);
  if (shown === "compact") {
    return [width, titleRowHeight(text) + 2 * border];
  }
  const inputs = (node.inputs || []).length;
  const outputs = (node.outputs || []).length;
  let height = 2 * border + titleRowHeight(text) + card.titleGap;
  height += descriptionHeight(text, hasPorts(node));
  height += (inputs + outputs) * card.row;
  if (inputs && outputs) {
    height += card.dividerAbove + card.dividerLine + card.dividerBelow;
  }
  if (text.note.length) {
    height += card.notePad + text.note.length * card.noteLine;
  }
  return [width, height + card.bottom];
}

/** A glyph's label's room outside it, from its center
 * (siftflo.geometry.label_box), or null. */
export function labelBox(node, level, ring) {
  if (shownLevel(node, level) !== "glyph") {
    return null;
  }
  const glyph = node.shape === "glyph";
  const value = node.value;
  const hasValue = glyph && value !== undefined && value !== null && value !== "";
  const hasTitle = Boolean(node.title) || (glyph && stackLayers(node.stack) > 0);
  const lines = (hasTitle ? 1 : 0) + (hasValue ? 1 : 0);
  if (!lines) {
    return null;
  }
  const [width, height] = nodeSize(node, level, ring);
  const { label } = GEOMETRY;
  const tall = lines * label.line;
  if (glyph && node.labelPosition === "right") {
    return { x: width / 2 + label.right.gap, y: -tall / 2, width: label.right.width, height: tall };
  }
  return { x: -label.below.width / 2, y: height / 2 + label.below.gap, width: label.below.width, height: tall };
}

/** The room a node takes where the app placed it: [left, top, width,
 * height], its glyph's label and its mark chips' row included
 * (siftflo.reflow.node_room). */
export function nodeRoom(node, level, ring) {
  const [left, top, width, height] = boxWithLabel(node, level, ring);
  if (!(node.markList || []).length) {
    return [left, top, width, height];
  }
  const above = GEOMETRY.chips.height + GEOMETRY.chips.gap;
  return [left, top - above, width, height + above];
}

function boxWithLabel(node, level, ring) {
  const [width, height] = nodeSize(node, level, ring);
  const position = node.position || { x: 0, y: 0 };
  const x = position.x || 0;
  const y = position.y || 0;
  let left = x;
  let top = y;
  if (node.shape === "glyph") {
    left = x - width / 2;
    top = y - height / 2;
  }
  const label = labelBox(node, level, ring);
  if (!label) {
    return [left, top, width, height];
  }
  const labelLeft = left + width / 2 + label.x;
  const labelTop = top + height / 2 + label.y;
  const right = Math.max(left + width, labelLeft + label.width);
  const bottom = Math.max(top + height, labelTop + label.height);
  const newLeft = Math.min(left, labelLeft);
  const newTop = Math.min(top, labelTop);
  return [newLeft, newTop, right - newLeft, bottom - newTop];
}

const along = (room, flow) => (flow === "right" ? [room[0], room[2]] : [room[1], room[3]]);
const across = (room, flow) => (flow === "right" ? [room[1], room[3]] : [room[0], room[2]]);

function overlapAcross(first, second, flow) {
  const [start, size] = across(first, flow);
  const [otherStart, otherSize] = across(second, flow);
  return start < otherStart + otherSize - EPSILON && otherStart < start + size - EPSILON;
}

/** A node's room as the app laid it out: a container expanded. */
function laidOut(node, ring) {
  return nodeRoom(node, node.shape === "container" ? "full" : undefined, ring);
}

/** The smallest gap along the flow between neighbors in the app's layout. */
export function defaultGap(nodes, flow, ring) {
  const rooms = nodes.map((node) => laidOut(node, ring));
  let smallest = null;
  for (const first of rooms) {
    const [start, size] = along(first, flow);
    for (const second of rooms) {
      const gap = along(second, flow)[0] - (start + size);
      if (first === second || gap <= EPSILON || !overlapAcross(first, second, flow)) {
        continue;
      }
      smallest = smallest === null ? gap : Math.min(smallest, gap);
    }
  }
  return smallest === null ? FALLBACK_GAP : smallest;
}

/**
 * How far each top-level node moves along the flow ({id: shift}, a
 * negative number), for `levels` ({id: level}, a person's choices, over
 * each node's own). `nodes` are the app's top-level nodes, each with its
 * kind's `spec` and its `shape`.
 */
export function reflowShifts(nodes, levels, flow, gap, ring) {
  const shift = {};
  if (flow !== "right" && flow !== "down") {
    return shift;
  }
  const levelOf = (node) => levels[node.id] || node.level || "full";
  const reflowGap = gap === undefined || gap === null ? defaultGap(nodes, flow, ring) : gap;
  const rooms = new Map(nodes.map((node) => [node.id, nodeRoom(node, levelOf(node), ring)]));
  const full = new Map(nodes.map((node) => [node.id, laidOut(node, ring)]));
  for (const node of nodes) {
    shift[node.id] = 0;
  }
  const movedRoom = (id) => {
    const [left, top, width, height] = rooms.get(id);
    return flow === "right"
      ? [left + shift[id], top, width, height]
      : [left, top + shift[id], width, height];
  };
  const collapsed = nodes
    .filter((node) => node.shape === "container" && levelOf(node) !== "full")
    .sort((first, second) => {
      const [a, b] = [full.get(first.id), full.get(second.id)];
      return (
        along(a, flow)[0] - along(b, flow)[0] ||
        across(a, flow)[0] - across(b, flow)[0] ||
        (first.id < second.id ? -1 : first.id > second.id ? 1 : 0)
      );
    });
  for (const container of collapsed) {
    const id = container.id;
    const start = along(movedRoom(id), flow)[0];
    const farEdge = start + along(full.get(id), flow)[1];
    const freed = along(full.get(id), flow)[1] - along(rooms.get(id), flow)[1];
    if (freed <= EPSILON) {
      continue;
    }
    const ids = [...rooms.keys()];
    const beyond = ids.filter(
      (other) => other !== id && along(movedRoom(other), flow)[0] >= farEdge - EPSILON,
    );
    const moving = new Set(beyond);
    const stayed = ids.filter((other) => !moving.has(other));
    let limit = freed;
    for (const mover of beyond) {
      const moverRoom = movedRoom(mover);
      const moverStart = along(moverRoom, flow)[0];
      for (const still of stayed) {
        const stillRoom = movedRoom(still);
        const [stillStart, stillSize] = along(stillRoom, flow);
        const stillEnd = stillStart + stillSize;
        if (stillEnd > moverStart + EPSILON) {
          continue;
        }
        if (overlapAcross(moverRoom, stillRoom, flow)) {
          limit = Math.min(limit, moverStart - stillEnd - reflowGap);
        }
      }
    }
    const step = Math.max(limit, 0);
    for (const mover of beyond) {
      shift[mover] -= step;
    }
  }
  return shift;
}

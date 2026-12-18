// Shapes, icons, and measures shared by glyphs, cards, and edges.
//
// Every shape is drawn in a 40 x 28 box; every icon in a 14 x 14 box. The
// numbers are the ones siftflo's look was designed with, so a glyph in an
// app matches the glyph it was drawn as. The measures that size a node come
// from geometry.json, which Python reads too (siftflo.geometry), so a size
// worked out in Python is the size drawn.

import GEOMETRY from "../../siftflo/geometry.json";
import { wrapText } from "./text";

export { GEOMETRY };

// A family's shape: one per family, the icon says which kind within it.
export const SHAPES = {
  doing:
    "M14 2 H26 A6 6 0 0 1 32 8 V20 A6 6 0 0 1 26 26 H14 A6 6 0 0 1 8 20 V8 A6 6 0 0 1 14 2 Z",
  known: "M20 1 A13 13 0 1 1 20 27 A13 13 0 1 1 20 1 Z",
  judged:
    "M17.4 2.6 Q20 0 22.6 2.6 L32.4 11.4 Q35 14 32.4 16.6 L22.6 25.4 Q20 28 17.4 25.4 L7.6 16.6 Q5 14 7.6 11.4 Z",
};

// Half of each shape's width and height, from its center (20, 14): where a
// glyph's edges meet it, and how much room its ring needs.
export const SHAPE_HALF = GEOMETRY.glyph.half;

// The built-in icons, by name. An app adds its own as {"path": "..."} in
// its vocabulary, drawn in the same 14 x 14 box.
export const ICONS = {
  person:
    "M7 6.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z M2.5 12.5c0-2.5 2-4 4.5-4s4.5 1.5 4.5 4",
  directive: "M2 3h10v6.5H6L3.5 12V9.5H2z",
  document: "M4 1.5h4.5L11 4v8.5H4z M8.5 1.5V4H11 M5.5 7h4 M5.5 9.5h4",
  page: "M1.5 3h11v8.5h-11z M1.5 5.5h11",
  place:
    "M7 12.5s4-3.8 4-6.8a4 4 0 0 0-8 0c0 3 4 6.8 4 6.8z M7 7.2a1.4 1.4 0 1 0 0-2.8 1.4 1.4 0 0 0 0 2.8z",
  organization:
    "M2.5 12.5V3.5h6v9 M8.5 6.5h3v6 M4.5 5.5h2 M4.5 8h2 M4.5 10.5h2 M1.5 12.5h11",
  tool: "M9.5 1.8a3 3 0 0 0-3.2 4L1.8 10.3a1.1 1.1 0 0 0 1.6 1.6L7.9 7.4a3 3 0 0 0 4-3.2l-1.8 1.8-1.7-.4-.4-1.7z",
  model:
    "M4 4h6v6H4z M5.5 2v2 M8.5 2v2 M5.5 10v2 M8.5 10v2 M2 5.5h2 M2 8.5h2 M10 5.5h2 M10 8.5h2",
  server: "M2.5 2.5h9v4h-9z M2.5 7.5h9v4h-9z M4.5 4.5h1 M4.5 9.5h1",
  formula: "M9.5 2.5c-2 0-2.5 1-2.8 3L5.8 10c-.3 1.6-.9 2-2.3 2 M4.5 6h5",
  value: "M5 2L4 12 M10 2L9 12 M2.5 5h10 M2 9h10",
  judged:
    "M7 2v10 M3.5 12h7 M2.5 4.5h9 M2.5 4.5L1 8h3z M11.5 4.5L10 8h3z",
  work: "M7 1.5l1.3 3.7L12 6.5 8.3 7.8 7 11.5 5.7 7.8 2 6.5l3.7-1.3z",
};

// A confidence ring's width at 1x, in px: the same for every glyph type,
// icons and pictures alike (round 7 found pictures drawn thinner).
export const RING = GEOMETRY.glyph.ring;

// An icon glyph's ring is its shape, scaled about its center.
export const RING_SCALE = GEOMETRY.glyph.ringScale;

// A picture: a plate of this radius (half-size, for squares), the picture
// inside it, and a 2 px gap before the ring.
export const PLATE = GEOMETRY.glyph.plate;
export const PICTURE_GAP = GEOMETRY.glyph.pictureGap;

// A stack's layers step up and to the right by this much each (px), two
// layers at most behind its front.
export const STACK_STEP = GEOMETRY.glyph.stackStep;
export const STACK_LAYERS_MAX = GEOMETRY.glyph.stackLayersMax;

// A glyph kind's `size` (proposal 9): how much of its family's size its
// shape and icon are drawn at. A minor node (a waypoint, an aside) says
// what it is without competing with the nodes that matter. Its ring keeps
// its width, as every glyph's does, and pictures keep their size.
export const GLYPH_SIZES = GEOMETRY.glyph.sizes;

/** How much of its family's size a glyph of this kind is drawn at. */
export function glyphScale(spec, picture = false) {
  return picture ? 1 : GLYPH_SIZES[spec && spec.size] ?? 1;
}

// ------------------------------------------------------------ node text

/** A card's border width (siftflo.geometry._card_border). */
export function cardBorder(node, spec) {
  const { border } = GEOMETRY.card;
  if (node.color) {
    return border.colored;
  }
  return (node.border || spec.border) === "dashed" ? border.dashed : border.solid;
}

/** A card's or container's width at the level it's shown. */
export function nodeWidth(node, spec, shape, shown) {
  if (shape === "container") {
    return shown === "full"
      ? node.width || spec.width || GEOMETRY.container.width
      : GEOMETRY.container.collapsedWidth;
  }
  return node.width || spec.width || GEOMETRY.card.width;
}

function borderAt(node, spec, shape, shown) {
  if (shape === "container" && shown === "full") {
    return node.color ? 2 : 1;
  }
  return cardBorder(node, spec);
}

/**
 * The lines a card's or container's text is drawn in at `shown` (Python's
 * siftflo.geometry.node_text, line for line): `title` (its lines, or null
 * when its kind keeps one line), `description` and `note` (only in full; a
 * note only on cards), and `cut` (each one cut short, for its tooltip).
 */
export function nodeText(node, spec, shape, shown) {
  const { card } = GEOMETRY;
  const titleRow = card.titleRow;
  const inner = nodeWidth(node, spec, shape, shown) - 2 * borderAt(node, spec, shape, shown);
  const textWidth = inner - 2 * card.textInset;
  const cut = {};
  let title = null;
  const titleLines = node.titleLines || spec.titleLines || 1;
  if (titleLines > 1) {
    let titleWidth =
      inner - titleRow.padLeft - titleRow.badge - titleRow.gap - titleRow.padRight;
    // The status's slot is kept whether or not it's shown, so a card's
    // height never depends on statusStyle.
    if (node.status !== undefined && node.status !== null) {
      titleWidth -= titleRow.gap + titleRow.status;
    }
    const wrapped = wrapText(node.title, titleWidth, {
      size: titleRow.size,
      weight: "semibold",
      maxLines: titleLines,
    });
    title = wrapped.lines;
    cut.title = wrapped.cut;
  }
  let description = [];
  let note = [];
  if (shown === "full") {
    const wrapped = wrapText(node.description, textWidth, {
      size: card.description.size,
      maxLines: card.description.lines,
    });
    description = wrapped.lines;
    cut.description = wrapped.cut;
    if (shape !== "container") {
      const noted = wrapText(node.note, textWidth, {
        size: card.noteSize,
        maxLines: card.noteLines,
      });
      note = noted.lines;
      cut.note = noted.cut;
    }
  }
  return { title, description, note, cut };
}

/** The title row's height: one line's, and a line more for each more. */
export function titleRowHeight(text) {
  const lines = Math.max(1, (text.title || []).length);
  return GEOMETRY.card.title + (lines - 1) * GEOMETRY.card.titleRow.line;
}

/** A description's block: its lines and the gap below, or nothing. */
export function descriptionHeight(text) {
  const { description } = GEOMETRY.card;
  return text.description.length
    ? text.description.length * description.line + description.below
    : 0;
}

/**
 * The measures that size cards, labels, and containers, as CSS variables
 * on the frame: siftflo.css reads them, never numbers of its own.
 */
export function sizeVariables() {
  const { card, container, label } = GEOMETRY;
  return {
    "--sf-card-width": `${card.width}px`,
    "--sf-title-height": `${card.title}px`,
    "--sf-title-gap": `${card.titleGap}px`,
    "--sf-row-height": `${card.row}px`,
    "--sf-divider-above": `${card.dividerAbove}px`,
    "--sf-divider-line": `${card.dividerLine}px`,
    "--sf-divider-below": `${card.dividerBelow}px`,
    "--sf-note-pad": `${card.notePad}px`,
    "--sf-note-line": `${card.noteLine}px`,
    "--sf-note-lines": String(card.noteLines),
    "--sf-note-size": `${card.noteSize}px`,
    "--sf-text-inset": `${card.textInset}px`,
    "--sf-title-pad-left": `${card.titleRow.padLeft}px`,
    "--sf-title-pad-right": `${card.titleRow.padRight}px`,
    "--sf-title-row-gap": `${card.titleRow.gap}px`,
    "--sf-title-size": `${card.titleRow.size}px`,
    "--sf-title-line": `${card.titleRow.line}px`,
    "--sf-description-size": `${card.description.size}px`,
    "--sf-description-line": `${card.description.line}px`,
    "--sf-description-below": `${card.description.below}px`,
    "--sf-card-bottom": `${card.bottom}px`,
    "--sf-border-solid": `${card.border.solid}px`,
    "--sf-border-dashed": `${card.border.dashed}px`,
    "--sf-border-colored": `${card.border.colored}px`,
    "--sf-label-line": `${label.line}px`,
    "--sf-label-below-width": `${label.below.width}px`,
    "--sf-label-below-gap": `${label.below.gap}px`,
    "--sf-label-right-width": `${label.right.width}px`,
    "--sf-label-right-gap": `${label.right.gap}px`,
    "--sf-container-collapsed-width": `${container.collapsedWidth}px`,
    "--sf-chip-height": `${GEOMETRY.chips.height}px`,
    "--sf-chip-gap": `${GEOMETRY.chips.gap}px`,
  };
}

// The zooms below which cards step down a level of detail, by default:
// compact (the title row alone) below 0.55, a glyph below 0.3.
export const DEFAULT_LEVEL_ZOOM = { compact: 0.55, glyph: 0.3 };

// The defaults for the app's measures (the `measures` prop): rings and
// edges as multiples of their 1x widths (Scott: rings 1.5x, edges 2x).
export const DEFAULT_MEASURES = GEOMETRY.measures;

/** The icon's path: a built-in name, or an app's own {path}. */
export function iconPath(icon) {
  if (!icon) {
    return null;
  }
  if (typeof icon === "object") {
    return icon.path || null;
  }
  return ICONS[icon] || null;
}

// Each family's outline as circles (center, radius) around its corners,
// on a shape centered at (0, 0): a stack's border is their hull, pushed out.
const CORNERS = {
  doing: [
    [-6, -6, 6],
    [6, -6, 6],
    [-6, 6, 6],
    [6, 6, 6],
  ],
  known: [[0, 0, 13]],
  judged: [
    [0, -11, 2.6],
    [0, 11, 2.6],
    [-11, 0, 2.6],
    [11, 0, 2.6],
  ],
};

/**
 * The path of one border around a stack (Scott: "an actual border around
 * everything"): the convex hull of every layer's outline, each layer
 * stepped up and to the right, pushed out by `margin`, around (0, 0).
 */
export function stackBorder(family, layers, margin) {
  const points = [];
  for (let layer = 0; layer <= layers; layer += 1) {
    const dx = STACK_STEP * layer;
    const dy = -STACK_STEP * layer;
    for (const [x, y, radius] of CORNERS[family] || CORNERS.known) {
      for (let step = 0; step < 36; step += 1) {
        const angle = (2 * Math.PI * step) / 36;
        points.push([
          x + dx + (radius + margin) * Math.cos(angle),
          y + dy + (radius + margin) * Math.sin(angle),
        ]);
      }
    }
  }
  return `M${convexHull(points)
    .map(([x, y]) => `${x.toFixed(2)} ${y.toFixed(2)}`)
    .join(" L")} Z`;
}

/** The convex hull of points, counterclockwise (Andrew's monotone chain). */
function convexHull(points) {
  const sorted = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o, a, b) =>
    (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (list) => {
    const hull = [];
    for (const point of list) {
      while (
        hull.length >= 2 &&
        cross(hull[hull.length - 2], hull[hull.length - 1], point) <= 0
      ) {
        hull.pop();
      }
      hull.push(point);
    }
    hull.pop();
    return hull;
  };
  return [...half(sorted), ...half([...sorted].reverse())];
}

/**
 * Where a glyph's edges meet it and how big its box is: half its width and
 * height from its center, out to its ring's outer edge when it has one, so
 * edges never end inside a ring (where its gap would show them through).
 */
export function glyphExtent(family, picture, colored, ringWeight, scale = 1) {
  const strokeHalf = (RING * ringWeight) / 2;
  if (picture) {
    const outer = colored ? PLATE + PICTURE_GAP + RING * ringWeight : PLATE;
    return { x: outer, y: outer };
  }
  const half = SHAPE_HALF[family] || SHAPE_HALF.known;
  if (!colored) {
    return { x: half.x * scale, y: half.y * scale };
  }
  // The shape scales; its ring's stroke doesn't (the same width on every
  // glyph), so the ring's outer edge is the scaled shape plus half of it.
  return {
    x: half.x * RING_SCALE * scale + strokeHalf,
    y: half.y * RING_SCALE * scale + strokeHalf,
  };
}

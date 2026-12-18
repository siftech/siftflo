// Shapes, icons, and measures shared by glyphs, cards, and edges.
//
// Every shape is drawn in a 40 x 28 box; every icon in a 14 x 14 box. The
// numbers are the ones siftflo's look was designed with, so a glyph in an
// app matches the glyph it was drawn as. The measures that size a node come
// from geometry.json, which Python reads too (siftflo.geometry), so a size
// worked out in Python is the size drawn.

import GEOMETRY from "../../siftflo/geometry.json";
import ICON_DATA from "../../siftflo/icons.json";
import { wrapText } from "./text";

export { GEOMETRY, ICON_DATA };

// A family's shape: one per family, the icon says which kind within it.
export const SHAPES = ICON_DATA.shapes;

// Half of each shape's width and height, from its center (20, 14): where a
// glyph's edges meet it, and how much room its ring needs.
export const SHAPE_HALF = GEOMETRY.glyph.half;

// The built-in icons, by name. An app adds its own as {"path": "..."} in
// its vocabulary, drawn in the same 14 x 14 box.
export const ICONS = ICON_DATA.icons;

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
    // Each toggle mark's slot too, on or off (Python's toggle_marks).
    titleWidth -= (node.toggleList || []).length * (titleRow.gap + titleRow.toggle);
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

/** Whether a card has rows, or a container border ports. */
export function hasPorts(node) {
  return Boolean((node.inputs || []).length || (node.outputs || []).length);
}

/** A description's block: its lines, then a rule when rows (or border
 * ports) follow it, else a gap; or nothing. */
export function descriptionHeight(text, ruled) {
  const { card } = GEOMETRY;
  if (!text.description.length) {
    return 0;
  }
  const lines = text.description.length * card.description.line;
  return ruled
    ? lines + card.dividerAbove + card.dividerLine + card.dividerBelow
    : lines + card.description.below;
}

/** An expanded container's header from its top (siftflo.geometry's
 * header_height): border, title row, gap, description and its rule. */
export function headerHeight(node, spec) {
  const text = nodeText(node, spec, "container", "full");
  return (
    borderAt(node, spec, "container", "full") +
    titleRowHeight(text) +
    GEOMETRY.card.titleGap +
    descriptionHeight(text, hasPorts(node))
  );
}

/** An expanded container's height as drawn: the app's (or the default),
 * never less than containerMinHeight. */
export function containerHeight(node, spec) {
  return Math.max(node.height || GEOMETRY.container.height, containerMinHeight(node, spec));
}

/**
 * A side's border ports' centers, from the container's top (Python's
 * port_positions): with portSpacing "top" (the default), down from below
 * the header, portStep apart; with "even", spread along the body below the
 * header, port i of n at (i + 1/2)/n of it.
 */
export function borderPortTops(node, spec, count) {
  const { container } = GEOMETRY;
  const top = headerHeight(node, spec);
  const body = containerHeight(node, spec) - borderAt(node, spec, "container", "full") - top;
  const even = (node.portSpacing || spec.portSpacing) === "even";
  const tops = [];
  for (let index = 0; index < count; index += 1) {
    tops.push(
      even
        ? top + ((index + 0.5) / count) * body
        : top + container.portsBelow + index * container.portStep,
    );
  }
  return tops;
}

/** The least an expanded container is drawn: its header, then its border
 * ports down its busier side, and room below the last. */
export function containerMinHeight(node, spec) {
  const { container } = GEOMETRY;
  const ports = Math.max((node.inputs || []).length, (node.outputs || []).length);
  let height = headerHeight(node, spec);
  if (ports) {
    height += container.portsBelow + (ports - 1) * container.portStep + container.portsEnd;
  }
  return height;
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
    "--sf-toggle-size": `${card.titleRow.toggle}px`,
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

// An edge, drawn by its kind: plain, dashed, dotted, or faint; with a
// mid-line chevron or a mark at its end; or outlined (what an activity
// generated, say): a band in the card's color, its rims and its hollow
// head in the edge's color. Colored by data (a confidence, fading from its
// source's color to its target's) only when its kind takes color. Edges
// that carry no confidence (a semantic dependency, a plain flow) stay the
// theme's edge color in every view.

import { createContext, memo, useContext, useId } from "react";
import { BaseEdge, EdgeLabelRenderer } from "@xyflow/react";
import { colorOf } from "./vocabulary";
import { ICON_DATA } from "./geometry";

// With edge labels shown on hover (`edgeLabels="hover"`), what's hovered
// and selected: {node, edge, selected (a Set of node ids)}. Null otherwise,
// so edges don't redraw as the pointer moves.
export const EdgeLitContext = createContext(null);

/** Whether an edge's label shows when labels show on hover: the edge, or a
 * node at either end, hovered or selected. */
// An edge kind's label modes (its spec's `labels`), over edgeLabels.
const LABEL_MODES = ["always", "hover", "off"];

function isLit(lit, id, source, target, selected) {
  if (selected) {
    return true;
  }
  if (!lit) {
    return false;
  }
  return (
    lit.edge === id ||
    lit.node === source ||
    lit.node === target ||
    lit.selected.has(source) ||
    lit.selected.has(target)
  );
}

// An edge's width at 1x: colored edges a little heavier than neutral ones,
// as drawn in the design round; the `edge` measure multiplies both.
// (icons.json, which Python's legend reads too.)
const COLORED_WIDTH = ICON_DATA.edges.coloredWidth;
const NEUTRAL_WIDTH = ICON_DATA.edges.neutralWidth;

// Dash patterns by name, at an edge's own width (dots need round caps).
const DASHES = ICON_DATA.edges.dashes;
// An outlined edge's band, rims, and head, per unit of the edge measure.
const OUTLINE = ICON_DATA.edges.outline;

/**
 * An outlined edge's measures, in px: its band's width (rims included), each
 * rim's, and its head's half width and length (the head's rims outside
 * those). The edge measure scales them all; the kind's weight, the band and
 * the head (the rims stay the measure's).
 */
export function outlineMeasures(measure, weight) {
  const scale = measure * (weight || 1);
  return {
    band: OUTLINE.band * scale,
    rim: OUTLINE.rim * measure,
    headHalf: OUTLINE.headHalf * scale,
    headLength: OUTLINE.headLength * scale,
  };
}

/**
 * A left-to-right cubic from (sx, sy) to (tx, ty), its middle point, and
 * its direction there (a unit vector), for the chevron.
 */
export function curve(sx, sy, tx, ty) {
  const reach = Math.max(Math.abs(tx - sx) / 2, 30);
  const c1 = [sx + reach, sy];
  const c2 = [tx - reach, ty];
  const path = `M${sx} ${sy} C${c1[0]} ${c1[1]} ${c2[0]} ${c2[1]} ${tx} ${ty}`;
  // At t = 1/2 a cubic's point is (p0 + 3 p1 + 3 p2 + p3) / 8, and its
  // direction is (p3 + p2 - p1 - p0).
  const middle = [
    (sx + 3 * c1[0] + 3 * c2[0] + tx) / 8,
    (sy + 3 * c1[1] + 3 * c2[1] + ty) / 8,
  ];
  const dx = tx + c2[0] - c1[0] - sx;
  const dy = ty + c2[1] - c1[1] - sy;
  const length = Math.hypot(dx, dy) || 1;
  return { path, middle, direction: [dx / length, dy / length] };
}

function SiftEdge({
  id,
  source,
  target,
  sourceX,
  sourceY,
  targetX,
  targetY,
  data,
  selected,
}) {
  const lit = useContext(EdgeLitContext);
  const gradientId = `sf-edge-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;
  const spec = (data && data.spec) || {};
  const measures = (data && data.measures) || { edge: 1 };
  const colors = spec.takesColor === false ? [] : colorsOf(data && data.color);
  const outlined = spec.outline === true;
  const outline = outlined ? outlineMeasures(measures.edge, spec.weight) : null;
  // An outlined band stops inside its head (by a rim and a pixel), so the
  // head's fill covers the seam; the head's tip is the edge's end.
  const bandEnd = outlined ? targetX - outline.headLength + outline.rim + 1 : targetX;
  const { path, middle, direction } = curve(sourceX, sourceY, bandEnd, targetY);
  const width = outlined
    ? outline.band
    : (colors.length ? COLORED_WIDTH : NEUTRAL_WIDTH) *
      measures.edge *
      (spec.weight || 1);
  let stroke = "var(--sf-edge)";
  if (colors.length === 1) {
    stroke = colors[0];
  } else if (colors.length === 2) {
    stroke = `url(#${gradientId})`;
  }
  const style = {
    stroke,
    strokeWidth: width,
    strokeLinecap: "round",
    opacity: spec.opacity ?? 1,
  };
  if (spec.dash) {
    style.strokeDasharray = DASHES[spec.dash] || spec.dash;
  }
  const markColor = colors[colors.length - 1] || "var(--sf-edge)";
  return (
    <>
      {colors.length === 2 ? (
        <defs>
          <linearGradient
            id={gradientId}
            gradientUnits="userSpaceOnUse"
            x1={sourceX}
            y1={sourceY}
            x2={targetX}
            y2={targetY}
          >
            <stop offset="0" stopColor={colors[0]} />
            <stop offset="1" stopColor={colors[1]} />
          </linearGradient>
        </defs>
      ) : null}
      {((data && data.markList) || []).map((mark, index) => (
        // A mark's halo beneath the edge: never its stroke, whose dash and
        // color already say its kind and confidence.
        <path
          key={`mark-${mark.name}`}
          d={path}
          className="sf-edge-mark"
          style={{
            // Ink-quiet by default; the mark's own color if the app gives it.
            stroke: mark.outline ? colorOf(mark.outline, null) : "var(--sf-muted)",
            strokeWidth: width + 7 + index * 5,
            strokeDasharray: mark.dash === "dashed" ? "6 5" : undefined,
          }}
        >
          <title>{mark.label || mark.name}</title>
        </path>
      ))}
      {((data && data.markList) || []).some((mark) => mark.strike) ? (
        <path
          d={`M${middle[0] - 5} ${middle[1] - 5} L${middle[0] + 5} ${middle[1] + 5} M${middle[0] + 5} ${middle[1] - 5} L${middle[0] - 5} ${middle[1] + 5}`}
          className="sf-edge-strike"
        />
      ) : null}
      {selected ? (
        <path
          d={path}
          className="sf-edge-selected"
          style={{ strokeWidth: width + 6 }}
        />
      ) : null}
      {outlined ? (
        <Outlined
          id={id}
          path={path}
          style={style}
          outline={outline}
          tip={[targetX, targetY]}
          headColor={markColor}
        />
      ) : (
        <>
          <BaseEdge id={id} path={path} style={style} interactionWidth={16} />
          {spec.mid === "chevron" ? (
            <Chevron at={middle} direction={direction} color={markColor} />
          ) : null}
          {spec.end ? (
            <EndMark
              kind={spec.end}
              x={targetX}
              y={targetY}
              color={markColor}
              width={width}
            />
          ) : null}
        </>
      )}
      {data && data.orArc ? (
        <OrArc
          x={targetX}
          y={targetY}
          color={markColor}
          // Outside an outlined edge's head, which would hide it.
          radius={outlined ? outline.headLength + 9 : 22}
        />
      ) : null}
      {data && data.label ? (
        <EdgeLabelRenderer>
          <div
            className={[
              "sf-edge-label",
              "nodrag",
              "nopan",
              // Its kind's own label mode, over the canvas's (proposal 10).
              LABEL_MODES.includes(spec.labels) ? `sf-labels-${spec.labels}` : "",
              isLit(lit, id, source, target, selected) ? "sf-lit" : "",
              // A muted edge's label is muted with it (it's drawn apart from
              // the edge, so the edge's class can't reach it), unless chosen.
              data.muted && !selected ? "sf-muted" : "",
            ].join(" ")}
            style={{
              transform: `translate(-50%, -50%) translate(${middle[0]}px, ${middle[1]}px)`,
            }}
          >
            {data.label}
          </div>
        </EdgeLabelRenderer>
      ) : null}
    </>
  );
}

/** An edge's colors: none, one, or a [from, to] pair. */
function colorsOf(color) {
  if (!color) {
    return [];
  }
  if (Array.isArray(color)) {
    return color.filter(Boolean).slice(0, 2);
  }
  return [color];
}

/**
 * An outlined edge (round 17): its rims, the band's and the hollow head's,
 * in the edge's stroke (a gradient, too), then their inside in the card's
 * color over them. Edges arrive from the left, level, so the head points
 * right with its tip at the edge's end. Its kind's dash and opacity apply
 * to the whole; a middle chevron or end mark isn't drawn (the head is its
 * end).
 */
function Outlined({ id, path, style, outline, tip, headColor }) {
  const { band, rim, headHalf, headLength } = outline;
  const [tipX, tipY] = tip;
  const head = [
    [tipX - headLength, tipY - headHalf],
    [tipX, tipY],
    [tipX - headLength, tipY + headHalf],
  ]
    .map((point) => point.join(" "))
    .join(" ");
  const dash = style.strokeDasharray;
  return (
    <g className="sf-edge-outlined" opacity={style.opacity}>
      {/* The rims: the band at its full width, the head grown by a rim. */}
      <path
        className="sf-edge-rim"
        d={path}
        fill="none"
        stroke={style.stroke}
        strokeWidth={band}
        strokeDasharray={dash}
      />
      <polygon
        className="sf-edge-head"
        points={head}
        fill={headColor}
        stroke={headColor}
        strokeWidth={2 * rim}
        strokeLinejoin="round"
      />
      {/* The inside, in the card's color: what's left between the rims. */}
      <path
        className="sf-edge-inside"
        d={path}
        fill="none"
        stroke="var(--sf-card)"
        strokeWidth={Math.max(band - 2 * rim, 0)}
        strokeDasharray={dash}
      />
      <polygon className="sf-edge-head-inside" points={head} fill="var(--sf-card)" />
      {/* Clicks and hover, on the band's full width (drawn transparent). */}
      <BaseEdge
        id={id}
        path={path}
        style={{ stroke: "transparent", strokeWidth: band }}
        interactionWidth={Math.max(16, band + 8)}
      />
    </g>
  );
}

/** A small chevron at the edge's middle, pointing along it ("made by"). */
function Chevron({ at, direction, color }) {
  const angle = (Math.atan2(direction[1], direction[0]) * 180) / Math.PI;
  return (
    <path
      d={ICON_DATA.edges.chevron}
      transform={`translate(${at[0]} ${at[1]}) rotate(${angle})`}
      fill="none"
      stroke={color}
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  );
}

/**
 * The "or" arc: a short arc across the edges arriving at one port, centered
 * on it, as feature models draw "any one of these". Edges arrive from the
 * left, so the arc spans the left side, 150 to 210 degrees.
 */
function OrArc({ x, y, color, radius = 22 }) {
  const point = (degrees) => [
    x + radius * Math.cos((degrees * Math.PI) / 180),
    y + radius * Math.sin((degrees * Math.PI) / 180),
  ];
  const [startX, startY] = point(150);
  const [endX, endY] = point(210);
  return (
    <path
      className="sf-or-arc"
      d={`M${startX} ${startY} A${radius} ${radius} 0 0 1 ${endX} ${endY}`}
      fill="none"
      stroke={color}
      strokeWidth={2}
      strokeLinecap="round"
    />
  );
}

/** A mark at the edge's end: an arrow, a bar, or an open circle. */
function EndMark({ kind, x, y, color, width }) {
  if (kind === "arrow") {
    return <path d={`M${x - 10} ${y - 5} L${x} ${y} L${x - 10} ${y + 5} Z`} fill={color} />;
  }
  if (kind === "bar") {
    return (
      <path
        d={`M${x - 4} ${y - 6} V${y + 6}`}
        stroke={color}
        strokeWidth={Math.max(width, 3)}
        strokeLinecap="round"
      />
    );
  }
  if (kind === "circle") {
    return (
      <circle
        cx={x - 6}
        cy={y}
        r={4}
        fill="var(--sf-card)"
        stroke={color}
        strokeWidth={1.8}
      />
    );
  }
  return null;
}

export default memo(SiftEdge);

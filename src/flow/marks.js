// Small drawings shared by cards and glyphs: a kind's badge (its family's
// shape, filled, with its icon), and an icon alone.

import { SHAPES, iconPath } from "./geometry";

/** An icon in its 14 x 14 box, at (x, y), in `color`. */
export function Icon({ icon, x = 0, y = 0, scale = 1, color, width = 1.5 }) {
  const path = iconPath(icon);
  if (!path) {
    return null;
  }
  return (
    <path
      d={path}
      transform={`translate(${x} ${y}) scale(${scale})`}
      fill="none"
      stroke={color}
      strokeWidth={width / scale}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  );
}

/** A kind's badge in a card's title row: its family's shape and its icon. */
export function KindBadge({ family, icon }) {
  return (
    <svg
      className="sf-badge"
      aria-hidden="true"
      width="30"
      height="21"
      viewBox="0 0 40 28"
    >
      <path d={SHAPES[family] || SHAPES.doing} fill="var(--sf-glyph)" />
      <Icon icon={icon} x={13} y={7} color="var(--sf-glyph-ink)" />
    </svg>
  );
}

/** Dark or white text, whichever reads on a fill given as #rrggbb. */
function inkOn(fill) {
  const match = /^#([0-9a-f]{6})$/i.exec(fill || "");
  if (!match) {
    return "#ffffff";
  }
  const value = parseInt(match[1], 16);
  const [red, green, blue] = [value >> 16, (value >> 8) & 255, value & 255];
  const luminance = (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255;
  return luminance > 0.55 ? "#10292b" : "#ffffff";
}

/**
 * A corner badge: short text (a count, say) in a pill, filled with the
 * badge's color (the app's: an appraisal's weighted average, say), or
 * neutral without one. Centered at (x, y) in its node's box.
 */
export function Badge({ badge, x, y }) {
  if (!badge || badge.text === undefined || badge.text === null) {
    return null;
  }
  const style = { left: x, top: y };
  if (badge.color) {
    style.background = badge.color;
    style.color = inkOn(badge.color);
    style.borderColor = "transparent";
  }
  return (
    <div className="sf-badge-pill" style={style} title={badge.title}>
      {badge.text}
    </div>
  );
}

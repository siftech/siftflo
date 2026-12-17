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

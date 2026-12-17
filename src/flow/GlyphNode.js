// A glyph: a node that is only a small mark, its label outside it. Either
// its kind's icon on its family's shape, or a picture (a record's
// thumbnail, an agent's avatar), cropped round or as a rounded square with
// its kind's icon as a corner badge. A data color draws a ring around it,
// the same width for every glyph type, with a gap on pictures.

import { memo, useState } from "react";
import { Port } from "./ports";
import { NODE_IN, NODE_OUT } from "./graph";
import { Icon } from "./marks";
import {
  PICTURE_GAP,
  PLATE,
  RING,
  RING_SCALE,
  SHAPES,
} from "./geometry";

function GlyphNode({ id, data }) {
  const { spec, color, extent, measures } = data;
  const family = spec.family || "known";
  const icon = data.icon || spec.icon;
  const ring = color ? (Array.isArray(color) ? color[0] : color) : null;
  const width = extent.x * 2;
  const height = extent.y * 2;
  const crop = data.picture || spec.picture || "square";
  return (
    <div className="sf-glyph" style={{ width, height }}>
      <Port node={id} port={NODE_IN} side="target" hidden />
      {data.image ? (
        <Picture
          image={data.image}
          crop={crop}
          icon={icon}
          ring={ring}
          ringWeight={measures.ring}
          label={data.title}
        />
      ) : (
        <IconShape
          family={family}
          icon={icon}
          ring={ring}
          ringWeight={measures.ring}
          extent={extent}
        />
      )}
      <Port node={id} port={NODE_OUT} side="source" hidden />
      <Label
        title={data.title}
        value={data.value}
        place={data.labelPosition || "below"}
      />
    </div>
  );
}

/** An icon glyph: its family's shape, filled, its icon, and its ring. */
function IconShape({ family, icon, ring, ringWeight, extent }) {
  const shape = SHAPES[family] || SHAPES.known;
  // The view box is centered on the shape's center (20, 14), so the
  // shape's own coordinates place it.
  const viewBox = `${20 - extent.x} ${14 - extent.y} ${extent.x * 2} ${extent.y * 2}`;
  return (
    <svg
      className="sf-glyph-shape"
      aria-hidden="true"
      width={extent.x * 2}
      height={extent.y * 2}
      viewBox={viewBox}
    >
      {ring ? (
        <path
          d={shape}
          transform={`translate(20 14) scale(${RING_SCALE}) translate(-20 -14)`}
          fill="none"
          stroke={ring}
          strokeWidth={RING * ringWeight}
          vectorEffect="non-scaling-stroke"
        />
      ) : null}
      <path d={shape} fill="var(--sf-glyph)" />
      <Icon icon={icon} x={13} y={7} color="var(--sf-glyph-ink)" />
    </svg>
  );
}

/**
 * A picture glyph: the picture on a plate, cropped round (agents) or as a
 * rounded square (records), its kind's icon as a corner badge, and its
 * ring following its outline. The kind's icon stands in while the picture
 * loads, and if it fails.
 */
function Picture({ image, crop, icon, ring, ringWeight, label }) {
  const [failed, setFailed] = useState(false);
  const round = crop === "round";
  const ringHalf = PLATE + PICTURE_GAP + RING * ringWeight;
  // Nested rounded squares stay concentric: each corner's radius grows
  // with its half-size.
  const corner = (half) => (round ? "50%" : `${9 + (half - PLATE)}px`);
  return (
    <div className="sf-picture">
      {ring ? (
        <div
          className="sf-picture-ring"
          style={{
            width: ringHalf * 2,
            height: ringHalf * 2,
            borderWidth: RING * ringWeight,
            borderColor: ring,
            borderRadius: corner(ringHalf),
          }}
        />
      ) : null}
      <div
        className={ring ? "sf-plate" : "sf-plate sf-plate-plain"}
        style={{ borderRadius: corner(PLATE) }}
      >
        {failed ? (
          <svg aria-hidden="true" width="20" height="20" viewBox="0 0 14 14">
            <Icon icon={icon} color="var(--sf-muted)" />
          </svg>
        ) : (
          <img
            src={image}
            alt={label || ""}
            loading="lazy"
            referrerPolicy="no-referrer"
            style={{ borderRadius: corner(PLATE - 1) }}
            onError={() => setFailed(true)}
          />
        )}
      </div>
      <svg
        className="sf-picture-badge"
        aria-hidden="true"
        width="15"
        height="15"
        viewBox="0 0 15 15"
      >
        <circle cx="7.5" cy="7.5" r="7.5" fill="var(--sf-glyph)" />
        <Icon icon={icon} x={2.6} y={2.6} scale={0.7} color="var(--sf-glyph-ink)" />
      </svg>
    </div>
  );
}

/** A glyph's label, outside it: its title, then its value, both haloed. */
function Label({ title, value, place }) {
  if (!title && (value === undefined || value === null || value === "")) {
    return null;
  }
  return (
    <div className={place === "right" ? "sf-label sf-label-right" : "sf-label"}>
      {title ? <div className="sf-label-title">{title}</div> : null}
      {value !== undefined && value !== null && value !== "" ? (
        <div className="sf-label-value">{value}</div>
      ) : null}
    </div>
  );
}

export default memo(GlyphNode);

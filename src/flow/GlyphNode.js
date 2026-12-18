// A glyph: a node that is only a small mark, its label outside it. Either
// its kind's icon on its family's shape, or a picture (a record's
// thumbnail, an agent's avatar), cropped round or as a rounded square with
// its kind's icon as a corner badge. A data color draws a ring around it,
// the same width for every glyph type, with a gap on pictures. A stack (a
// few alike) draws layers behind it and one border around them all.

import { memo, useState } from "react";
import { Port } from "./ports";
import { NODE_IN, NODE_OUT } from "./graph";
import { Badge, Icon } from "./marks";
import { LevelControls, useLingeringHover } from "./levels";
import { GlyphStatus, GlyphToggles, MarkChips } from "./status";
import {
  PICTURE_GAP,
  PLATE,
  RING,
  RING_SCALE,
  SHAPES,
  STACK_STEP,
  stackBorder,
} from "./geometry";

function GlyphNode({ id, data, selected }) {
  const { spec, color, extent, measures } = data;
  const family = spec.family || "known";
  const icon = data.icon || spec.icon;
  const ring = color ? (Array.isArray(color) ? color[0] : color) : null;
  const layers = data.layers || 0;
  // A small glyph (its kind's size) scales its shape, icon, and stack.
  const scale = data.scale || 1;
  const reach = layers * STACK_STEP * scale;
  const width = (extent.x + reach) * 2;
  const height = (extent.y + reach) * 2;
  const crop = data.picture || spec.picture || "square";
  const title =
    Number(data.stack) > 1 ? `${data.title || ""} (${data.stack})` : data.title;
  // The badge sits at the glyph's upper right, past a stack's border.
  const corner = (data.image ? 17 : 16) * scale;
  return (
    <div className="sf-glyph" style={{ width, height }} title={data.description || undefined}>
      {/* A stack reaches up and right: the left port stays at the glyph's own edge. */}
      <Port node={id} port={NODE_IN} side="target" hidden style={{ left: reach }} />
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
          ring={layers ? null : ring}
          ringWeight={measures.ring}
          extent={{ x: extent.x + reach, y: extent.y + reach }}
          scale={scale}
          layers={layers}
          stackRing={layers ? ring : null}
        />
      )}
      <Port node={id} port={NODE_OUT} side="source" hidden />
      <Badge
        badge={data.badge}
        x={width / 2 + corner + reach}
        y={height / 2 - corner - reach}
      />
      <GlyphStatus status={data.status} spec={data.statusSpec} />
      <GlyphToggles id={id} data={data} />
      <MarkChips marks={data.markList} />
      <Label
        title={title}
        value={data.value}
        place={data.labelPosition || "below"}
      />
    </div>
  );
}

/**
 * An icon glyph: its family's shape, filled, its icon, and its ring; for a
 * stack, the layers behind it and one border around them all.
 */
export function IconShape({
  family,
  icon,
  ring,
  ringWeight,
  extent,
  scale = 1,
  layers = 0,
  stackRing = null,
}) {
  const shape = SHAPES[family] || SHAPES.known;
  // The view box is centered on the shape's center (20, 14), so the
  // shape's own coordinates place it; drawn into a box `scale` times its
  // size, it scales the shape and icon (rings keep their width: their
  // strokes don't scale).
  const halfX = extent.x / scale;
  const halfY = extent.y / scale;
  const viewBox = `${20 - halfX} ${14 - halfY} ${halfX * 2} ${halfY * 2}`;
  const behind = [];
  for (let layer = layers; layer > 0; layer -= 1) {
    behind.push(
      <path
        key={layer}
        d={shape}
        transform={`translate(${STACK_STEP * layer} ${-STACK_STEP * layer})`}
        fill="var(--sf-card)"
        stroke="var(--sf-muted)"
        strokeWidth={1.4}
      />,
    );
  }
  return (
    <svg
      className="sf-glyph-shape"
      aria-hidden="true"
      width={extent.x * 2}
      height={extent.y * 2}
      viewBox={viewBox}
    >
      {stackRing ? (
        <path
          d={stackBorder(family, layers, 4.5)}
          transform="translate(20 14)"
          fill="none"
          stroke={stackRing}
          strokeWidth={RING * ringWeight}
          vectorEffect="non-scaling-stroke"
          strokeLinejoin="round"
        />
      ) : null}
      {behind}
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
export function Label({ title, value, place }) {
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

/** A glyph that also shows the level buttons: a card drawn at glyph level. */
export function GlyphLevel({ id, data, selected, children }) {
  const [hovered, setHovered] = useLingeringHover();
  return (
    <div
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <LevelControls
        marked={Boolean(data.markList && data.markList.length)}
        node={id}
        level="glyph"
        visible={hovered || selected}
        onHover={setHovered}
      />
      {children}
    </div>
  );
}

export default memo(GlyphNode);

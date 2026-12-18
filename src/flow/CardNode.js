// A card: a title row with its kind's badge, inputs as rows (each with its
// port on the card's left edge, at that row), outputs below (ports on the
// right), and an optional note. A data color (confidence, say) colors the
// border and tints the title row; text never takes a data color.
//
// At three levels of detail: full (every row), compact (the title row, its
// rows' ports merged into one in and one out), or a glyph (its family's
// shape and icon, the title outside). A container collapsed to a card is
// drawn here too, its border ports as rows.

import { memo } from "react";
import { Port } from "./ports";
import { NODE_IN, NODE_OUT } from "./graph";
import { Badge, KindBadge } from "./marks";
import { LevelControls, useLingeringHover } from "./levels";
import { GlyphLevel, IconShape, Label } from "./GlyphNode";
import {
  GEOMETRY,
  glyphExtent,
  nodeText,
  titleRowHeight,
} from "./geometry";
import { Lines, TitleText, tooltipOf } from "./TextLines";
import {
  CardStatus,
  CardToggles,
  GlyphStatus,
  GlyphToggles,
  MarkChips,
  Progress,
} from "./status";

function CardNode({ id, data, selected }) {
  const [hovered, setHovered] = useLingeringHover();
  const level = data.shownLevel || "full";
  if (level === "glyph") {
    return <CardAsGlyph id={id} data={data} selected={selected} />;
  }
  const { spec, portSpecs, color } = data;
  const inputs = data.inputs || [];
  const outputs = data.outputs || [];
  const container = data.shape === "container";
  const dashed = (data.border || spec.border) === "dashed";
  const classes = ["sf-card"];
  if (color) {
    classes.push("sf-colored");
  }
  if (dashed) {
    classes.push("sf-dashed");
  }
  if (level === "compact") {
    classes.push("sf-compact");
  }
  const width =
    data.width && !container ? data.width : spec.width || GEOMETRY.card.width;
  // A collapsed container is a card of its own width, whatever its area's.
  const style = { width: container ? GEOMETRY.container.collapsedWidth : width };
  if (color) {
    style["--sf-data"] = Array.isArray(color) ? color[0] : color;
  }
  const full = level === "full";
  const struck = (data.markList || []).some((mark) => mark.strike);
  // The title's, description's, and note's lines, as Python works them out.
  const text = nodeText(data, spec, data.shape, level);
  return (
    <div
      className={classes.join(" ")}
      style={style}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <LevelControls
        marked={Boolean(data.markList && data.markList.length)}
        node={id}
        level={level}
        visible={hovered || selected}
        onHover={setHovered}
      />
      <div
        className={text.title ? "sf-card-title sf-title-wrapped" : "sf-card-title"}
        style={text.title ? { height: titleRowHeight(text) } : undefined}
      >
        <Port node={id} port={NODE_IN} side="target" hidden />
        {/* Compact: every row's ports merge into the title row's sides. */}
        {full ? null : <MergedPorts id={id} data={data} container={container} />}
        <KindBadge family={spec.family} icon={data.icon || spec.icon} />
        <TitleText
          title={data.title}
          lines={text.title}
          struck={struck}
          tooltip={tooltipOf(data, full)}
        />
        <CardToggles id={id} data={data} />
        <CardStatus status={data.status} spec={data.statusSpec} />
        <Progress progress={data.progress} spec={data.statusSpec} />
        <Port node={id} port={NODE_OUT} side="source" hidden />
      </div>
      {text.description.length ? (
        <Lines
          className={
            inputs.length || outputs.length
              ? "sf-description sf-ruled"
              : "sf-description"
          }
          lines={text.description}
          title={text.cut.description ? data.description : undefined}
        />
      ) : null}
      {/* A rule between the description and the rows (proposal 13), as
          between inputs and outputs, so the two don't run together. */}
      {text.description.length && (inputs.length || outputs.length) ? (
        <div className="sf-divider" />
      ) : null}
      {full
        ? inputs.map((row) => (
            <div className="sf-row" key={`in-${row.id}`}>
              <Port
                node={id}
                port={row.id}
                side="target"
                spec={portSpecs[row.id]}
                color={color}
              />
              {/* A collapsed container's input is also left from inside. */}
              {container ? (
                <Port node={id} port={row.id} side="source" hidden at="left" />
              ) : null}
              <span className="sf-row-label">{row.label ?? row.id}</span>
              <span className="sf-row-value" title={valueText(row.value)}>
                {row.value}
              </span>
            </div>
          ))
        : null}
      {/* A divider only between inputs and outputs (none on output-only cards). */}
      {full && inputs.length > 0 && outputs.length > 0 ? (
        <div className="sf-divider" />
      ) : null}
      {full
        ? outputs.map((row) => (
            <div className="sf-row sf-output" key={`out-${row.id}`}>
              <span className="sf-row-value">{row.value}</span>
              <span className="sf-row-label">{row.label ?? row.id} →</span>
              {container ? (
                <Port node={id} port={row.id} side="target" hidden at="right" />
              ) : null}
              <Port
                node={id}
                port={row.id}
                side="source"
                spec={portSpecs[row.id]}
                color={color}
              />
            </div>
          ))
        : null}
      {text.note.length ? (
        <Lines
          className="sf-note"
          lines={text.note}
          title={text.cut.note ? data.note : undefined}
        />
      ) : null}
      <Badge badge={data.badge} x={style.width - 4} y={4} />
      <MarkChips marks={data.markList} />
    </div>
  );
}

/** Every row's ports, hidden, at the title row's sides: edges to a row of
 * a compact card meet the card there. */
function MergedPorts({ id, data, container }) {
  const handles = [];
  for (const row of data.inputs || []) {
    handles.push(
      <Port key={`in-${row.id}`} node={id} port={row.id} side="target" hidden />,
    );
    if (container) {
      handles.push(
        <Port key={`in-out-${row.id}`} node={id} port={row.id} side="source" hidden />,
      );
    }
  }
  for (const row of data.outputs || []) {
    handles.push(
      <Port key={`out-${row.id}`} node={id} port={row.id} side="source" hidden />,
    );
    if (container) {
      handles.push(
        <Port key={`out-in-${row.id}`} node={id} port={row.id} side="target" hidden />,
      );
    }
  }
  return handles;
}

/** A card at glyph level: its family's shape and icon, its title outside,
 * every port merged into the glyph's two sides. */
function CardAsGlyph({ id, data, selected }) {
  const { spec, color, measures } = data;
  const family = spec.family || "doing";
  const ring = color ? (Array.isArray(color) ? color[0] : color) : null;
  const extent = glyphExtent(family, false, Boolean(ring), measures.ring);
  return (
    <GlyphLevel id={id} data={data} selected={selected}>
      <div
        className="sf-glyph"
        style={{ width: extent.x * 2, height: extent.y * 2 }}
        title={data.description || undefined}
      >
        <Port node={id} port={NODE_IN} side="target" hidden />
        <MergedPorts id={id} data={data} container={data.shape === "container"} />
        <IconShape
          family={family}
          icon={data.icon || spec.icon}
          ring={ring}
          ringWeight={measures.ring}
          extent={extent}
        />
        <Port node={id} port={NODE_OUT} side="source" hidden />
        <Badge badge={data.badge} x={extent.x * 2 + 1} y={-1} />
        <GlyphStatus status={data.status} spec={data.statusSpec} />
        <GlyphToggles id={id} data={data} />
        <MarkChips marks={data.markList} />
        <Label title={data.title} place="below" />
      </div>
    </GlyphLevel>
  );
}

function valueText(value) {
  return typeof value === "string" || typeof value === "number"
    ? String(value)
    : undefined;
}

export default memo(CardNode);

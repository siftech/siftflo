// A card: a title row with its kind's badge, inputs as rows (each with its
// port on the card's left edge, at that row), outputs below (ports on the
// right), and an optional note. A data color (confidence, say) colors the
// border and tints the title row; text never takes a data color.

import { memo } from "react";
import { Port } from "./ports";
import { NODE_IN, NODE_OUT } from "./graph";
import { KindBadge } from "./marks";

function CardNode({ id, data }) {
  const { spec, portSpecs, color } = data;
  const inputs = data.inputs || [];
  const outputs = data.outputs || [];
  const dashed = (data.border || spec.border) === "dashed";
  const classes = ["sf-card"];
  if (color) {
    classes.push("sf-colored");
  }
  if (dashed) {
    classes.push("sf-dashed");
  }
  const style = { width: data.width || spec.width || 220 };
  if (color) {
    style["--sf-data"] = Array.isArray(color) ? color[0] : color;
  }
  return (
    <div className={classes.join(" ")} style={style}>
      <div className="sf-card-title">
        <Port node={id} port={NODE_IN} side="target" hidden />
        <KindBadge family={spec.family} icon={data.icon || spec.icon} />
        <span className="sf-card-title-text" title={data.title}>
          {data.title}
        </span>
        <Port node={id} port={NODE_OUT} side="source" hidden />
      </div>
      {inputs.map((row) => (
        <div className="sf-row" key={`in-${row.id}`}>
          <Port
            node={id}
            port={row.id}
            side="target"
            spec={portSpecs[row.id]}
            color={color}
          />
          <span className="sf-row-label">{row.label ?? row.id}</span>
          <span className="sf-row-value" title={valueText(row.value)}>
            {row.value}
          </span>
        </div>
      ))}
      {/* A divider only between inputs and outputs (none on output-only cards). */}
      {inputs.length > 0 && outputs.length > 0 ? (
        <div className="sf-divider" />
      ) : null}
      {outputs.map((row) => (
        <div className="sf-row sf-output" key={`out-${row.id}`}>
          <span className="sf-row-value">{row.value}</span>
          <span className="sf-row-label">{row.label ?? row.id} →</span>
          <Port
            node={id}
            port={row.id}
            side="source"
            spec={portSpecs[row.id]}
            color={color}
          />
        </div>
      ))}
      {data.note ? <div className="sf-note">{data.note}</div> : null}
    </div>
  );
}

function valueText(value) {
  return typeof value === "string" || typeof value === "number"
    ? String(value)
    : undefined;
}

export default memo(CardNode);

// A container: a node holding other nodes (a workflow's Task holding its
// steps), drawn as a tinted area with a title row. Its ports sit on its
// border and face both ways: an input is arrived at from outside (on the
// left border) and left from inside, toward the children; an output, the
// reverse on the right border. Collapsed (compact or glyph), it's a card
// whose rows are those border ports, its children hidden.

import { memo } from "react";
import { Port } from "./ports";
import { NODE_IN, NODE_OUT } from "./graph";
import { Badge, KindBadge } from "./marks";
import { LevelControls, useLingeringHover } from "./levels";
import CardNode from "./CardNode";
import { CardStatus, CardToggles, MarkChips, Progress } from "./status";
import { borderPortTops, hasPorts, nodeText, titleRowHeight } from "./geometry";
import { Lines, TitleText, tooltipOf } from "./TextLines";


function ContainerNode(props) {
  const { id, data, selected } = props;
  const [hovered, setHovered] = useLingeringHover();
  const level = data.shownLevel || "full";
  if (level !== "full") {
    return <CardNode {...props} />;
  }
  const { spec, portSpecs, color } = data;
  const style = {};
  if (color) {
    style["--sf-data"] = Array.isArray(color) ? color[0] : color;
  }
  const classes = ["sf-container"];
  if (color) {
    classes.push("sf-colored");
  }
  // The header's lines at the container's width (Python's header_height).
  const text = nodeText(data, spec, "container", "full");
  const ruled = text.description.length > 0 && hasPorts(data);
  // Each side's ports' centers (Python's port_positions), from the
  // container's top; a port's style is from inside its border.
  const border = color ? 2 : 1;
  const inputTops = borderPortTops(data, spec, (data.inputs || []).length);
  const outputTops = borderPortTops(data, spec, (data.outputs || []).length);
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
        level="full"
        visible={hovered || selected}
        onHover={setHovered}
      />
      {/* The header: title row and description, on the card's color as
          one band (proposal 14), the tinted area beginning below it. */}
      <div className={ruled ? "sf-container-header sf-ruled" : "sf-container-header"}>
      <div
        className={
          text.title
            ? "sf-card-title sf-container-title sf-title-wrapped"
            : "sf-card-title sf-container-title"
        }
        style={text.title ? { height: titleRowHeight(text) } : undefined}
      >
        <Port node={id} port={NODE_IN} side="target" hidden />
        <KindBadge family={spec.family} icon={data.icon || spec.icon} />
        <TitleText
          title={data.title}
          lines={text.title}
          struck={(data.markList || []).some((mark) => mark.strike)}
          tooltip={tooltipOf(data, true)}
        />
        <CardToggles id={id} data={data} />
        <CardStatus status={data.status} spec={data.statusSpec} />
        <Progress progress={data.progress} spec={data.statusSpec} />
        <Port node={id} port={NODE_OUT} side="source" hidden />
      </div>
      {text.description.length ? (
        <Lines
          className="sf-description"
          lines={text.description}
          title={text.cut.description ? data.description : undefined}
        />
      ) : null}
      </div>
      {(data.inputs || []).map((row, index) => (
        <div key={`in-${row.id}`}>
          <Port
            node={id}
            port={row.id}
            side="target"
            spec={portSpecs[row.id]}
            color={color}
            style={{ top: inputTops[index] - border }}
          />
          <Port node={id} port={row.id} side="source" hidden at="left" style={{ top: inputTops[index] - border }} />
          <div className="sf-border-label sf-border-left" style={{ top: inputTops[index] - border }}>
            {row.label ?? row.id}
          </div>
        </div>
      ))}
      {(data.outputs || []).map((row, index) => (
        <div key={`out-${row.id}`}>
          <Port node={id} port={row.id} side="target" hidden at="right" style={{ top: outputTops[index] - border }} />
          <Port
            node={id}
            port={row.id}
            side="source"
            spec={portSpecs[row.id]}
            color={color}
            style={{ top: outputTops[index] - border }}
          />
          <div className="sf-border-label sf-border-right" style={{ top: outputTops[index] - border }}>
            {row.label ?? row.id}
          </div>
        </div>
      ))}
      <Badge badge={data.badge} x="calc(100% - 4px)" y={4} />
      <MarkChips marks={data.markList} />
    </div>
  );
}

export default memo(ContainerNode);

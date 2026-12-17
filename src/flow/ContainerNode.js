// A container: a node holding other nodes (a workflow's Task holding its
// steps), drawn as a tinted area with a title row. Its ports sit on its
// border and face both ways: an input is arrived at from outside (on the
// left border) and left from inside, toward the children; an output, the
// reverse on the right border. Collapsed (compact or glyph), it's a card
// whose rows are those border ports, its children hidden.

import { memo, useState } from "react";
import { Port } from "./ports";
import { NODE_IN, NODE_OUT } from "./graph";
import { Badge, KindBadge } from "./marks";
import { LevelControls } from "./levels";
import CardNode from "./CardNode";
import { CardStatus, MarkChips, Progress } from "./status";

// Where the first border port sits below the top, and the step between them.
const FIRST_PORT = 52;
const PORT_STEP = 24;

function ContainerNode(props) {
  const { id, data, selected } = props;
  const [hovered, setHovered] = useState(false);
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
  const at = (index) => ({ top: FIRST_PORT + index * PORT_STEP });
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
      <div className="sf-card-title sf-container-title">
        <Port node={id} port={NODE_IN} side="target" hidden />
        <KindBadge family={spec.family} icon={data.icon || spec.icon} />
        <span
          className={
            (data.markList || []).some((mark) => mark.strike)
              ? "sf-card-title-text sf-struck"
              : "sf-card-title-text"
          }
          title={data.title}
        >
          {data.title}
        </span>
        <CardStatus status={data.status} spec={data.statusSpec} />
        <Progress progress={data.progress} spec={data.statusSpec} />
        <Port node={id} port={NODE_OUT} side="source" hidden />
      </div>
      {(data.inputs || []).map((row, index) => (
        <div key={`in-${row.id}`}>
          <Port
            node={id}
            port={row.id}
            side="target"
            spec={portSpecs[row.id]}
            color={color}
            style={at(index)}
          />
          <Port node={id} port={row.id} side="source" hidden at="left" style={at(index)} />
          <div className="sf-border-label sf-border-left" style={at(index)}>
            {row.label ?? row.id}
          </div>
        </div>
      ))}
      {(data.outputs || []).map((row, index) => (
        <div key={`out-${row.id}`}>
          <Port node={id} port={row.id} side="target" hidden at="right" style={at(index)} />
          <Port
            node={id}
            port={row.id}
            side="source"
            spec={portSpecs[row.id]}
            color={color}
            style={at(index)}
          />
          <div className="sf-border-label sf-border-right" style={at(index)}>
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

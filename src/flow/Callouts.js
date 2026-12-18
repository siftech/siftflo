// Callouts: notes an agent or a person attaches to a node, a port, or an
// edge (at its middle), drawn on the canvas, zooming with the graph.
//
// The style (round 10, Scott's): no box, a vertical rule beside the text on
// the side facing its anchor, and a diagonal leader from the rule's top or
// bottom end to the anchor. A callout can be dragged anywhere (for a
// screenshot, say); where it was left is reported, so the app can keep it.
// Hidden, a callout leaves a note mark at its anchor's upper left (a node's
// badge has the upper right); in the list mode, numbered marks, the notes
// in a list at the canvas's edge.

import { memo, useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  Panel,
  ViewportPortal,
  useInternalNodes,
  useViewportStore,
} from "@xyflow/react";
import { curve } from "./SiftEdge";
import { fill, useLabels } from "./labels";
import { Icon } from "./marks";
import { colorOf } from "./vocabulary";

// Where a callout sits from its anchor when the app gives no offset: above
// and to the right.
export const DEFAULT_OFFSET = { x: 36, y: -86 };
const WIDTH = 220;
// Several callouts on one anchor open apart (proposal 22): each one above
// the last, and a little to the left, so each leader drops past the rules
// and text below it rather than through them. The step is a clipped
// callout's most (its byline and four lines of text), and a gap; one
// opened whole may still reach the next.
export const STACK_STEP = { x: -16, y: -92 };
// Marks of several callouts on one anchor, in the list mode: side by side.
const MARK_STEP = 20;

/** A callout's anchor as a key: callouts with the same key share it. */
function anchorKey(callout) {
  const anchor = callout.anchor || {};
  if (anchor.edge !== undefined) {
    return `edge:${anchor.edge}`;
  }
  return anchor.port !== undefined
    ? `port:${anchor.node}:${anchor.port}`
    : `node:${anchor.node}`;
}

/** A handle's center on the canvas, or null when the node has no such port. */
function handleCenter(internal, side, id) {
  const bounds = internal.internals.handleBounds;
  const handles = (bounds && bounds[side]) || [];
  const handle = handles.find((candidate) => candidate.id === id);
  if (!handle) {
    return null;
  }
  const origin = internal.internals.positionAbsolute;
  return {
    x: origin.x + handle.x + handle.width / 2,
    y: origin.y + handle.y + handle.height / 2,
  };
}

/** A node's box on the canvas. */
function boxOf(internal) {
  const origin = internal.internals.positionAbsolute;
  return {
    x: origin.x,
    y: origin.y,
    width: internal.measured?.width ?? 0,
    height: internal.measured?.height ?? 0,
  };
}

/**
 * Where a callout points: its anchor's point (a node's top middle, a
 * port's center, an edge's middle), the box a leader may end on (a node's),
 * and where its mark goes (a node's upper left; a port or edge, its point).
 */
function anchorOf(callout, internals, edgesById) {
  const anchor = callout.anchor || {};
  if (anchor.edge !== undefined) {
    const edge = edgesById.get(String(anchor.edge));
    const source = edge && internals.get(edge.source);
    const target = edge && internals.get(edge.target);
    if (!source || !target) {
      return null;
    }
    const start = handleCenter(source, "source", edge.sourceHandle);
    const end = handleCenter(target, "target", edge.targetHandle);
    if (!start || !end) {
      return null;
    }
    const [x, y] = curve(start.x, start.y, end.x, end.y).middle;
    return { point: { x, y }, box: null, mark: { x, y } };
  }
  const internal = internals.get(String(anchor.node));
  if (!internal) {
    return null;
  }
  if (anchor.port !== undefined) {
    const port =
      handleCenter(internal, "target", String(anchor.port)) ||
      handleCenter(internal, "source", String(anchor.port));
    if (port) {
      return { point: port, box: null, mark: port };
    }
  }
  const box = boxOf(internal);
  return {
    point: { x: box.x + box.width / 2, y: box.y },
    box,
    mark: { x: box.x, y: box.y },
  };
}

/** The point of a box nearest another point (the point itself, inside it). */
function nearestOnBox(box, point) {
  return {
    x: Math.min(Math.max(point.x, box.x), box.x + box.width),
    y: Math.min(Math.max(point.y, box.y), box.y + box.height),
  };
}

/** Who wrote a callout: their kind's icon on a disc of its accent, and a name. */
function Byline({ callout }) {
  const spec = callout.spec || {};
  const accent = colorOf(spec.accent ?? "muted", null, "var(--sf-muted)");
  const name = callout.author ?? spec.label ?? callout.kind ?? "";
  return (
    <div className="sf-callout-byline">
      <svg aria-hidden="true" width="14" height="14" viewBox="0 0 16 16">
        <circle cx="8" cy="8" r="8" fill={accent} />
        <Icon icon={spec.icon} x={2.4} y={2.4} scale={0.8} color="#fff" width={1.5} />
      </svg>
      {name ? <span>{name}</span> : null}
    </div>
  );
}

/**
 * One callout, open: its text beside its rule, and its leader. Dragging it
 * moves it (reported when dropped); a click without dragging shows the
 * whole text, or clips it again.
 */
const OpenCallout = memo(function OpenCallout({
  callout,
  anchor,
  offset,
  zoom,
  onMove,
  onClick,
}) {
  const block = useRef(null);
  const [height, setHeight] = useState(40);
  const [dragging, setDragging] = useState(null);  // {start, from, at, moved}
  const [whole, setWhole] = useState(false);
  useLayoutEffect(() => {
    if (block.current) {
      setHeight(block.current.offsetHeight);
    }
  });
  const shown = dragging ? dragging.at : offset;
  const left = anchor.point.x + shown.x;
  const top = anchor.point.y + shown.y;
  // The rule faces the anchor: on the text's left when the anchor is left
  // of the text's middle, else on its right.
  const ruleLeft = anchor.point.x < left + WIDTH / 2;
  const ruleX = ruleLeft ? left : left + WIDTH;
  // The leader leaves the rule's end nearest the anchor.
  const endY = anchor.point.y < top + height / 2 ? top : top + height;
  const end = { x: ruleX, y: endY };
  const target = anchor.box ? nearestOnBox(anchor.box, end) : anchor.point;

  const onPointerDown = (event) => {
    if (event.button !== 0) {
      return;
    }
    event.stopPropagation();
    event.currentTarget.setPointerCapture(event.pointerId);
    setDragging({
      start: { x: event.clientX, y: event.clientY },
      from: offset,
      at: offset,
      moved: false,
    });
  };
  const onPointerMove = (event) => {
    if (!dragging) {
      return;
    }
    const dx = (event.clientX - dragging.start.x) / zoom;
    const dy = (event.clientY - dragging.start.y) / zoom;
    setDragging({
      ...dragging,
      at: { x: dragging.from.x + dx, y: dragging.from.y + dy },
      // A few pixels of jitter is still a click.
      moved: dragging.moved || Math.abs(dx) + Math.abs(dy) > 3 / zoom,
    });
  };
  const onPointerUp = (event) => {
    if (!dragging) {
      return;
    }
    event.stopPropagation();
    if (dragging.moved) {
      onMove(callout.id, {
        x: Math.round(dragging.at.x),
        y: Math.round(dragging.at.y),
      });
    } else {
      setWhole(!whole);
      onClick(callout.id);
    }
    setDragging(null);
  };

  return (
    <>
      <svg className="sf-callout-lines" aria-hidden="true">
        <path d={`M${ruleX} ${top} V${top + height}`} className="sf-callout-rule" />
        <path d={`M${end.x} ${end.y} L${target.x} ${target.y}`} className="sf-callout-leader" />
        <circle cx={target.x} cy={target.y} r={3} className="sf-callout-dot" />
      </svg>
      <div
        ref={block}
        className={[
          "sf-callout",
          "nodrag",
          "nopan",
          "nowheel",
          ruleLeft ? "sf-rule-left" : "sf-rule-right",
          whole ? "sf-callout-whole" : "",
          dragging && dragging.moved ? "sf-callout-dragging" : "",
        ].join(" ")}
        data-callout={callout.id}
        style={{ left, top, width: WIDTH }}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerUp}
      >
        <Byline callout={callout} />
        <div className="sf-callout-text">{callout.text}</div>
      </div>
    </>
  );
});

/**
 * A hidden callout's mark: a small note at its anchor (several on one
 * anchor share one, with their count, opening them all), or its number in
 * the list mode.
 */
function Mark({ group, at, number, onToggle, onHover }) {
  const labels = useLabels();
  const first = group[0];
  const spec = first.spec || {};
  const accent = colorOf(spec.accent ?? "muted", null, "var(--sf-muted)");
  const text = group.map((callout) => callout.text).join("\n\n");
  const classes = ["sf-callout-mark", "nodrag", "nopan"];
  if (number) {
    classes.push("sf-callout-number");
  } else if (group.length > 1) {
    classes.push("sf-callout-count");
  }
  return (
    <button
      type="button"
      className={classes.join(" ")}
      data-callout={group.map((callout) => callout.id).join(" ")}
      style={{ left: at.x, top: at.y, "--sf-accent": accent }}
      title={number ? undefined : text}
      aria-label={fill(labels.note, { text })}
      onPointerDown={(event) => event.stopPropagation()}
      onClick={(event) => {
        event.stopPropagation();
        onToggle(group);
      }}
      onMouseEnter={() => onHover(group)}
      onMouseLeave={() => onHover(null)}
    >
      {number || (group.length > 1 ? group.length : <span className="sf-callout-mark-lines" />)}
    </button>
  );
}

/**
 * Every callout: open, or as a mark. `mode`: "shown" (open, unless the
 * callout says `hidden` or the canvas is zoomed far out), "hidden" (marks;
 * a click opens one), "hover" (marks; hovering opens one), or "list"
 * (numbered marks, the notes listed at the canvas's edge).
 */
export function CalloutLayer({
  callouts,
  mode,
  edges,
  offsets,
  opened,
  farOut,
  onMove,
  onToggle,
  onClick,
}) {
  const [hovered, setHovered] = useState(null);  // the ids hovered open
  const zoom = useViewportStore((state) => state.transform[2]);
  const edgesById = useMemo(
    () => new Map(edges.map((edge) => [edge.id, edge])),
    [edges],
  );
  // The nodes the callouts point at (an edge's, its two ends), watched for
  // moves and resizes.
  const ids = useMemo(() => {
    const wanted = new Set();
    for (const callout of callouts) {
      const anchor = callout.anchor || {};
      if (anchor.node !== undefined) {
        wanted.add(String(anchor.node));
      }
      const edge = anchor.edge !== undefined && edgesById.get(String(anchor.edge));
      if (edge) {
        wanted.add(edge.source);
        wanted.add(edge.target);
      }
    }
    return [...wanted];
  }, [callouts, edgesById]);
  const found = useInternalNodes(ids);
  const internals = new Map(found.map((node) => [node.id, node]));

  // Each callout's anchor and its place among those sharing it.
  const placed = [];
  const sharing = new Map();
  callouts.forEach((callout, index) => {
    const anchor = anchorOf(callout, internals, edgesById);
    if (!anchor) {
      return;  // not measured yet
    }
    const key = anchorKey(callout);
    const together = sharing.get(key) || [];
    sharing.set(key, together);
    const own = offsets[callout.id] || callout.offset;
    // Only those placed by default stack: a callout the app (or a person)
    // moved keeps its place.
    const stacked = own ? null : together.filter((other) => !other.own).length;
    const entry = { callout, anchor, key, own, stacked, number: mode === "list" ? index + 1 : null };
    together.push(entry);
    placed.push(entry);
  });
  const isOpen = (entry) =>
    opened.has(entry.callout.id) ||
    (hovered !== null && hovered.includes(entry.callout.id)) ||
    (mode === "shown" && !entry.callout.hidden && !farOut);
  // Clicking a shared mark opens all its callouts (or, all open, closes them).
  const toggleGroup = (group) => {
    const ids = group.map((callout) => callout.id);
    const closed = ids.filter((id) => !opened.has(id));
    for (const id of closed.length ? closed : ids) {
      onToggle(id);
    }
  };
  const hoverGroup = (group) => setHovered(group ? group.map((callout) => callout.id) : null);

  const drawn = [];
  const listed = [];
  const marked = new Map();  // anchor key -> the entries shown as its mark
  for (const entry of placed) {
    const { callout, anchor } = entry;
    const open = isOpen(entry);
    if (!open || mode !== "shown" || callout.hidden || farOut) {
      const group = marked.get(entry.key) || [];
      marked.set(entry.key, group);
      group.push(entry);
    }
    if (open) {
      const offset =
        entry.own ||
        (entry.stacked
          ? {
              x: DEFAULT_OFFSET.x + entry.stacked * STACK_STEP.x,
              y: DEFAULT_OFFSET.y + entry.stacked * STACK_STEP.y,
            }
          : DEFAULT_OFFSET);
      drawn.push(
        <OpenCallout
          key={`open-${callout.id}`}
          callout={callout}
          anchor={anchor}
          offset={offset}
          zoom={zoom}
          onMove={onMove}
          onClick={onClick}
        />,
      );
    }
    if (entry.number) {
      listed.push(
        <button
          key={`row-${callout.id}`}
          type="button"
          className="sf-callout-row"
          onClick={() => onToggle(callout.id)}
        >
          <span className="sf-callout-number-static">{entry.number}</span>
          <span>
            <Byline callout={callout} />
            <span className="sf-callout-text">{callout.text}</span>
          </span>
        </button>,
      );
    }
  }
  for (const group of marked.values()) {
    const at = group[0].anchor.mark;
    if (mode === "list") {
      // Numbers side by side: each says which row of the list it is.
      group.forEach((entry, index) => {
        drawn.push(
          <Mark
            key={`mark-${entry.callout.id}`}
            group={[entry.callout]}
            at={{ x: at.x + index * MARK_STEP, y: at.y }}
            number={entry.number}
            onToggle={toggleGroup}
            onHover={() => {}}
          />,
        );
      });
      continue;
    }
    drawn.push(
      <Mark
        key={`mark-${group[0].callout.id}`}
        group={group.map((entry) => entry.callout)}
        at={at}
        number={null}
        onToggle={toggleGroup}
        onHover={mode === "hover" ? hoverGroup : () => {}}
      />,
    );
  }
  return (
    <>
      <ViewportPortal>
        <div className="sf-callouts">{drawn}</div>
      </ViewportPortal>
      {listed.length ? (
        <Panel position="top-right" className="sf-callout-list nodrag nopan nowheel">
          {listed}
        </Panel>
      ) : null}
    </>
  );
}

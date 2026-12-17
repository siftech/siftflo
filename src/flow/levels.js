// Levels of detail: a card shown full (its rows), compact (its title row,
// its ports merged into one in and one out), or as a glyph. Zooming out
// steps cards down a level; a person can set a node's level by hand (it then
// keeps it), and each change is reported so the app can lay out again.

import { createContext, useContext } from "react";
import { NodeToolbar, Position } from "@xyflow/react";
import { GEOMETRY } from "./geometry";
import { fill, useLabels } from "./labels";

export const LEVELS = ["full", "compact", "glyph"];

// The canvas's level setter, for the controls inside nodes.
export const LevelContext = createContext(null);

/** The level zoom calls for: "full", "compact", or "glyph". */
export function levelAt(zoom, levelZoom) {
  if (!levelZoom) {
    return "full";
  }
  if (levelZoom.glyph !== undefined && zoom < levelZoom.glyph) {
    return "glyph";
  }
  if (levelZoom.compact !== undefined && zoom < levelZoom.compact) {
    return "compact";
  }
  return "full";
}

// Each level's button: a small drawing of the node at that level.
const MARKS = {
  full: "M2.5 2.5h9v9h-9z M2.5 5.5h9 M4.5 7.5h5 M4.5 9.5h5",
  compact: "M2.5 5h9v4h-9z",
  glyph: "M7 4a3 3 0 1 0 0 6 3 3 0 1 0 0-6z",
};

/**
 * The level buttons, above a node's upper right, shown while it's hovered
 * or selected (round 5: never in the way of its title); above its mark
 * chips, when it has some.
 */
export function LevelControls({ node, level, visible, onHover, marked = false }) {
  const choose = useContext(LevelContext);
  const labels = useLabels();
  if (!choose) {
    return null;
  }
  return (
    <NodeToolbar
      isVisible={visible}
      position={Position.Top}
      align="end"
      offset={marked ? 6 + GEOMETRY.chips.height + GEOMETRY.chips.gap : 6}
      className="sf-levels nodrag nopan"
      onMouseEnter={() => onHover(true)}
      onMouseLeave={() => onHover(false)}
    >
      {LEVELS.map((name) => (
        <button
          key={name}
          type="button"
          title={labels[name]}
          aria-label={fill(labels.detail, { level: labels[name] })}
          aria-pressed={name === level}
          className={name === level ? "sf-level sf-level-on" : "sf-level"}
          onClick={(event) => {
            event.stopPropagation();
            choose(node, name);
          }}
        >
          <svg aria-hidden="true" width="14" height="14" viewBox="0 0 14 14">
            <path
              d={MARKS[name]}
              fill="none"
              stroke="currentColor"
              strokeWidth="1.4"
              strokeLinejoin="round"
            />
          </svg>
        </button>
      ))}
    </NodeToolbar>
  );
}

// Ports: React Flow's handles, each drawn as its kind's mark (a dot, a
// square, a diamond; filled, hollow, or colored), and reporting clicks.

import { createContext, useContext } from "react";
import { Handle, Position } from "@xyflow/react";
import { colorOf } from "./vocabulary";

// The canvas's port-click reporter, for the handles inside nodes.
export const PortClickContext = createContext(null);

/** The CSS of a port's mark, from its kind's spec. */
export function markStyle(spec, itemColor) {
  const shape = spec.shape || "dot";
  const size = spec.size || (shape === "dot" ? 8 : 9);
  const fill = colorOf(spec.fill ?? "muted", itemColor, "var(--sf-muted)");
  const stroke = colorOf(spec.stroke, itemColor);
  return {
    width: size,
    height: size,
    boxSizing: "border-box",
    borderRadius: shape === "dot" ? "50%" : 1.5,
    background: fill,
    border: stroke ? `1.6px solid ${stroke}` : "none",
    // A diamond is a square turned, a little smaller so it reads the same size.
    transform: shape === "diamond" ? "rotate(45deg) scale(0.85)" : undefined,
    boxShadow: "0 0 0 1.5px var(--sf-card)",  // clear of the card's border
  };
}

/**
 * A port: a handle on a node's left (inputs) or right (outputs), drawn as
 * its kind's mark. `hidden` keeps the handle (edges need it) but draws
 * nothing, as on a glyph, whose edges meet its outline.
 */
export function Port({
  node,
  port,
  side,
  spec,
  color,
  hidden = false,
  at,
  style,
}) {
  const report = useContext(PortClickContext);
  const isInput = side === "target";
  const shape = (spec && spec.shape) || "dot";
  const invisible = hidden || shape === "none";
  const onClick = (event) => {
    if (invisible || !report) {
      return;
    }
    event.stopPropagation();  // a port's click, not its node's too
    report({ node, port, side: isInput ? "in" : "out" });
  };
  // Where a port sits and which way its edges run are separate (dash-flows
  // tied them): `at` places it on the other side from its direction, as a
  // container's border ports facing inward are.
  const placed = { ...(style || {}) };
  if (at === "left" && !isInput) {
    Object.assign(placed, { left: 0, right: "auto", transform: "translate(-50%, -50%)" });
  }
  if (at === "right" && isInput) {
    Object.assign(placed, { right: 0, left: "auto", transform: "translate(50%, -50%)" });
  }
  return (
    <Handle
      id={port}
      type={side}
      position={isInput ? Position.Left : Position.Right}
      isConnectable={false}
      className={invisible ? "sf-port sf-port-hidden" : "sf-port"}
      style={placed}
      onClick={onClick}
    >
      {invisible ? null : (
        <span className="sf-port-mark" style={markStyle(spec || {}, color)} />
      )}
    </Handle>
  );
}

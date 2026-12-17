import React from "react";
import PropTypes from "prop-types";
import { ReactFlowProvider } from "@xyflow/react";
import Canvas from "../flow/Canvas";

/**
 * A flow canvas: nodes (cards and glyphs) and the edges between their
 * ports, drawn by kind from a vocabulary of node, port, and edge kinds (a
 * preset, extended by the app), on React Flow. Every click and selection is
 * reported as a prop; edges naming ports that don't exist are left out and
 * reported in `problems`.
 *
 * siftflo needs React 19: ask Dash for it before creating the app
 * (siftflo.REACT_VERSION).
 */
export default function Flow({
  id,
  nodes = [],
  edges = [],
  preset = "workflow",
  vocabulary = {},
  measures = {},
  colorMode = "light",
  fitView = true,
  minZoom = 0.05,
  maxZoom = 2,
  controls = true,
  minimap = false,
  background = true,
  nodesDraggable = true,
  selectOnDrag = false,
  onlyRenderVisible = false,
  levelZoom = { compact: 0.55, glyph: 0.3 },
  callouts = [],
  calloutMode = "shown",
  className,
  style,
  setProps,
}) {
  // React Flow's own code is built for React 19; on an older React it would
  // fail obscurely, so say what's wrong instead.
  if (parseInt(React.version, 10) < 19) {
    return (
      <div className="siftflo-needs-react" style={style}>
        siftflo needs React 19; this page runs React {React.version}. Ask
        Dash for React 19 before creating the app (siftflo.REACT_VERSION).
      </div>
    );
  }
  return (
    <ReactFlowProvider>
      <Canvas
        id={typeof id === "object" && id !== null ? JSON.stringify(id) : id}
        nodes={nodes}
        edges={edges}
        preset={preset}
        vocabulary={vocabulary}
        measures={measures}
        colorMode={colorMode}
        fitView={fitView}
        minZoom={minZoom}
        maxZoom={maxZoom}
        controls={controls}
        minimap={minimap}
        background={background}
        nodesDraggable={nodesDraggable}
        selectOnDrag={selectOnDrag}
        onlyRenderVisible={onlyRenderVisible}
        levelZoom={levelZoom}
        callouts={callouts}
        calloutMode={calloutMode}
        className={className}
        style={style}
        setProps={setProps}
      />
    </ReactFlowProvider>
  );
}

const portRow = PropTypes.shape({
  /** The port's id, which edges name as sourcePort or targetPort. */
  id: PropTypes.string.isRequired,
  /** The row's label (its id when not given). */
  label: PropTypes.string,
  /** The row's value: short text. */
  value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
  /** The port's kind, from the vocabulary's ports ("supports", say). */
  kind: PropTypes.string,
});

/** A data color: one, or a pair an edge fades between (from, to). */
const dataColor = PropTypes.oneOfType([
  PropTypes.string,
  PropTypes.arrayOf(PropTypes.string),
]);

Flow.propTypes = {
  /** The component's id, for Dash callbacks. */
  id: PropTypes.oneOfType([PropTypes.string, PropTypes.object]),

  /**
   * The nodes. Each has an `id`; a `kind` from the vocabulary's nodes
   * (which says its shape, family, and icon); a `position` ({x, y}: a
   * card's top-left corner, a glyph's center); a `title`; for cards,
   * `inputs` and `outputs` (rows, each a port) and a `note`; for glyphs, a
   * `value` (the label's second line), an `image` (a picture's address),
   * `labelPosition` ("below" or "right"), and a `stack` (how many alike,
   * drawn as layers, the count added to the title). A `color` (a
   * confidence's, say) rings a glyph and borders a card. A `badge` ({text,
   * color, title}: a count of appraisals, say) sits at the upper right. A
   * card's `level` ("full", "compact", or "glyph") fixes its detail, which
   * zoom sets otherwise. A container (shape "container") holds the nodes
   * naming it as their `parent`, whose positions are relative to it; its
   * `width` and `height` are the app's, and its inputs and outputs are
   * ports on its border, facing both ways. `shape`, `icon`, `picture`,
   * `border`, and `width` override the kind's.
   */
  nodes: PropTypes.arrayOf(
    PropTypes.shape({
      id: PropTypes.string.isRequired,
      kind: PropTypes.string,
      shape: PropTypes.oneOf(["card", "glyph", "container"]),
      position: PropTypes.shape({
        x: PropTypes.number,
        y: PropTypes.number,
      }),
      title: PropTypes.string,
      value: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
      inputs: PropTypes.arrayOf(portRow),
      outputs: PropTypes.arrayOf(portRow),
      note: PropTypes.string,
      image: PropTypes.string,
      icon: PropTypes.oneOfType([PropTypes.string, PropTypes.object]),
      picture: PropTypes.oneOf(["round", "square"]),
      border: PropTypes.oneOf(["solid", "dashed"]),
      width: PropTypes.number,
      labelPosition: PropTypes.oneOf(["below", "right"]),
      color: dataColor,
      stack: PropTypes.number,
      badge: PropTypes.shape({
        text: PropTypes.oneOfType([PropTypes.string, PropTypes.number]),
        color: PropTypes.string,
        title: PropTypes.string,
      }),
      level: PropTypes.oneOf(["full", "compact", "glyph"]),
      parent: PropTypes.string,
      height: PropTypes.number,
    }),
  ),

  /**
   * The edges. Each has a `source` and a `target` (node ids), and may name
   * a `sourcePort` (an output's id; "out", the node itself, by default)
   * and a `targetPort` (an input's id; "in" by default), a `kind` from the
   * vocabulary's edges, a `color` (one, or [from, to], used only when the
   * kind takes color), a `label`, and an `id`.
   */
  edges: PropTypes.arrayOf(
    PropTypes.shape({
      id: PropTypes.string,
      source: PropTypes.string.isRequired,
      target: PropTypes.string.isRequired,
      sourcePort: PropTypes.string,
      targetPort: PropTypes.string,
      kind: PropTypes.string,
      color: dataColor,
      label: PropTypes.string,
    }),
  ),

  /** The vocabulary to start from: "workflow" or "provenance". */
  preset: PropTypes.string,

  /**
   * The app's own kinds, over the preset's: {"nodes": {...}, "ports":
   * {...}, "edges": {...}}, each kind a spec merged over the preset's kind
   * of that name (null removes it). See siftflo.presets.
   */
  vocabulary: PropTypes.object,

  /**
   * Widths, as multiples of their 1x: {"ring": 1.5, "edge": 2.0} (the
   * defaults).
   */
  measures: PropTypes.shape({
    ring: PropTypes.number,
    edge: PropTypes.number,
  }),

  /** "light", "dark", or "system" (the browser's setting, followed live). */
  colorMode: PropTypes.oneOf(["light", "dark", "system"]),

  /** Fit the graph to the frame when first drawn. */
  fitView: PropTypes.bool,

  /** How far out a person can zoom (0.05: a twentieth). */
  minZoom: PropTypes.number,

  /** How far in a person can zoom. */
  maxZoom: PropTypes.number,

  /** Show the zoom controls. */
  controls: PropTypes.bool,

  /** Show the minimap. */
  minimap: PropTypes.bool,

  /** Show the dotted background. */
  background: PropTypes.bool,

  /** Let people drag nodes (positions dragged aren't reported, yet). */
  nodesDraggable: PropTypes.bool,

  /** Select a node by dragging it (off: dragging only moves). */
  selectOnDrag: PropTypes.bool,

  /** Draw only what's in view, for very large graphs. */
  onlyRenderVisible: PropTypes.bool,

  /**
   * The zooms below which cards (and containers) step down a level of
   * detail: {"compact": 0.55, "glyph": 0.3}. False: zoom never changes a
   * level. A node whose level is set (by the app or a person) keeps it.
   */
  levelZoom: PropTypes.oneOfType([
    PropTypes.shape({
      compact: PropTypes.number,
      glyph: PropTypes.number,
    }),
    PropTypes.bool,
  ]),

  /**
   * Notes on the canvas, each {id, text, anchor, kind, author, offset,
   * hidden}: `anchor` is {"node": id}, {"node": id, "port": id}, or
   * {"edge": id}; `kind` is from the vocabulary's callouts (its icon and
   * accent); `offset` ({x, y}) places it from its anchor (where a person
   * dragged it, as `movedCallout` reported); `hidden` shows it as a mark.
   */
  callouts: PropTypes.arrayOf(
    PropTypes.shape({
      id: PropTypes.string.isRequired,
      text: PropTypes.string.isRequired,
      anchor: PropTypes.shape({
        node: PropTypes.string,
        port: PropTypes.string,
        edge: PropTypes.string,
      }).isRequired,
      kind: PropTypes.string,
      author: PropTypes.string,
      offset: PropTypes.shape({ x: PropTypes.number, y: PropTypes.number }),
      hidden: PropTypes.bool,
    }),
  ),

  /**
   * How callouts show: "shown" (open), "hidden" (a note mark at each
   * anchor; a click opens one), "hover" (marks; hovering opens one), or
   * "list" (numbered marks, the notes listed at the canvas's edge).
   */
  calloutMode: PropTypes.oneOf(["shown", "hidden", "hover", "list"]),

  /** CSS classes on the frame, beside "siftflo". */
  className: PropTypes.string,

  /** CSS on the frame (its height, say: 480 px by default). */
  style: PropTypes.object,

  /** The node last clicked: {id, time}. */
  clickedNode: PropTypes.object,

  /** The node last double-clicked: {id, time}. */
  doubleClickedNode: PropTypes.object,

  /** The edge last clicked: {id, time}. */
  clickedEdge: PropTypes.object,

  /** The port last clicked: {node, port, side ("in" or "out"), time}. */
  clickedPort: PropTypes.object,

  /** Where the empty canvas was last clicked, in the nodes' coordinates: {x, y, time}. */
  clickedPane: PropTypes.object,

  /** The level a person last chose for a node: {id, level, time}. */
  changedLevel: PropTypes.object,

  /** The callout last clicked (or its mark): {id, open, time}. */
  clickedCallout: PropTypes.object,

  /** The callout last dragged, and its new offset: {id, offset: {x, y}, time}. */
  movedCallout: PropTypes.object,

  /** The ids of the nodes selected. */
  selectedNodes: PropTypes.arrayOf(PropTypes.string),

  /** The ids of the edges selected. */
  selectedEdges: PropTypes.arrayOf(PropTypes.string),

  /**
   * What siftflo couldn't draw as given, each {problem, detail, ...}: an
   * edge to a missing node or port (left out), a duplicate id (the second
   * left out), an unknown kind or preset (drawn with the default).
   */
  problems: PropTypes.arrayOf(PropTypes.object),

  /** Dash's: how the component reports its props. */
  setProps: PropTypes.func,
};

import React from "react";
import PropTypes from "prop-types";
import { ReactFlowProvider } from "@xyflow/react";
import Canvas from "../flow/Canvas";

/**
 * A flow canvas: a graph of nodes (cards, glyphs, and containers), the
 * edges between their ports, and callouts, drawn by kind from the graph's
 * vocabulary of node, port, edge, and callout kinds, on React Flow. Every
 * click and selection is reported as a prop; what can't be drawn as given
 * (an edge naming a port that doesn't exist, say) is left out and reported
 * in `problems`. In Python, siftflo's `Flow` takes the graph first:
 * `Flow(graph, id=...)`, a FlowGraph or a dict of the same shape.
 *
 * siftflo needs React 19: ask Dash for it before creating the app
 * (siftflo.REACT_VERSION).
 */
export default function Flow({
  id,
  graph = {},
  labels = {},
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
  calloutMode = "shown",
  edgeLabels = "always",
  portLabels = "always",
  reflow = "right",
  reflowGap,
  collapseOnDoubleClick = true,
  statusStyle = "icon",
  highlighted,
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
        graph={graph}
        labels={labels}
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
        calloutMode={calloutMode}
        edgeLabels={edgeLabels}
        portLabels={portLabels}
        reflow={reflow}
        reflowGap={reflowGap}
        collapseOnDoubleClick={collapseOnDoubleClick}
        statusStyle={statusStyle}
        highlighted={highlighted}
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
   * The graph: {nodes, edges, callouts, vocabulary, preset}, as siftflo's
   * Python graph classes (FlowGraph and its subclasses) write it.
   *
   * `nodes`: each has an `id`; a `kind` from the vocabulary's nodes (which
   * says its shape, family, and icon); a `position` ({x, y}: a card's
   * top-left corner, a glyph's center); a `title`; for cards, `inputs` and
   * `outputs` (rows, each a port: {id, label, value, kind}) and a `note`;
   * for glyphs, a `value` (the label's second line), an `image` (a
   * picture's address), `labelPosition` ("below" or "right"), and a
   * `stack` (how many alike, drawn as layers, the count added to the
   * title). A `color` (a confidence's, say) rings a glyph and borders a
   * card. A `badge` ({text, color, title}: a count of appraisals, say) sits
   * at the upper right. A card's `level` ("full", "compact", or "glyph")
   * fixes its detail, which zoom sets otherwise. A container (shape
   * "container") holds the nodes naming it as their `parent`, whose
   * positions are relative to it; its `width` and `height` are the app's,
   * and its inputs and outputs are ports on its border, facing both ways.
   * `shape`, `icon`, `picture`, `border`, and `width` override the kind's.
   * `data` is the app's own: the canvas ignores it and sends it back with
   * the node's clicks. `muted` draws it faint (whole again while hovered or
   * selected; a muted container mutes what's inside), and `className` is
   * added to its element, for what the vocabulary can't say. A `status`
   * (from the vocabulary's statuses: how it's doing) shows at a card's
   * title row's right, or a glyph's lower left; a card's `progress` (0 to
   * 1) as a line along its title row's foot. Its `marks` (names from the
   * vocabulary's marks: new, proposed, ...) show as chips with their words,
   * right-justified above it; a toggle mark it names is on (see below).
   *
   * `edges`: each has a `source` and a `target` (node ids), and may name a
   * `sourcePort` (an output's id; "out", the node itself, by default) and a
   * `targetPort` (an input's id; "in" by default), a `kind` from the
   * vocabulary's edges, a `color` (one, or [from, to], used only when the
   * kind takes color), a `label`, an `id` (by default
   * "source:sourcePort->target:targetPort"), `data` (the app's own),
   * `muted`, `className`, and `marks` (a halo beneath it, its words on
   * hover), as a node's.
   *
   * `callouts`: notes on the canvas, each {id, text, anchor, kind, author,
   * offset, hidden}: `anchor` is {"node": id}, {"node": id, "port": id}, or
   * {"edge": id}; `kind` is from the vocabulary's callouts (its icon and
   * accent); `offset` ({x, y}) places it from its anchor (where a person
   * dragged it, as `movedCallout` reported); `hidden` shows it as a mark.
   *
   * `vocabulary`: {"nodes": {...}, "ports": {...}, "edges": {...},
   * "callouts": {...}, "statuses": {...}, "marks": {...}}, each kind a
   * spec (see siftflo.presets). A status's spec: `icon` (a built-in name
   * or {path}), `label` (its word), and `accent` (a color, only if the app
   * wants one: statuses are ink). A mark's: `label`, `outline` (its chip's
   * border and its edge halo's color; else quiet), `dash` ("dashed"), and
   * `strike` (a line through a card's title, an ✕ across an edge). A mark
   * whose spec says `toggle` (such as "pinned") is a person's to set: every
   * node offers it, as a button in a card's title row (a glyph's at its
   * lower right) with its `icon` (a built-in name, "pin" by default, or
   * {path}), filled while on, outlined and shown on hover while off, its
   * `offer` the button's word while off ("Pin"); a click flips it and
   * reports `toggledMark`. On an edge, it's an ordinary mark. `preset`
   * ("workflow" or "provenance"), if given, is merged under it; without
   * one, the vocabulary is the whole of it, as the graph classes send it.
   */
  graph: PropTypes.shape({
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
        data: PropTypes.any,
        muted: PropTypes.bool,
        className: PropTypes.string,
        status: PropTypes.string,
        progress: PropTypes.number,
        marks: PropTypes.arrayOf(PropTypes.string),
      }),
    ),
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
        data: PropTypes.any,
        muted: PropTypes.bool,
        className: PropTypes.string,
        marks: PropTypes.arrayOf(PropTypes.string),
      }),
    ),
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
    vocabulary: PropTypes.object,
    preset: PropTypes.string,
  }),

  /**
   * The canvas's words, over its English: {"full", "compact", "glyph"}
   * (the level buttons' names), "detail" ("{level} detail", their spoken
   * labels), "note" ("Note: {text}", a note mark's), and "status"
   * ("Status: {label}", a status's).
   */
  labels: PropTypes.shape({
    full: PropTypes.string,
    compact: PropTypes.string,
    glyph: PropTypes.string,
    detail: PropTypes.string,
    note: PropTypes.string,
    status: PropTypes.string,
  }),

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
   * How callouts show: "shown" (open, several on one anchor stacked),
   * "hidden" (a note mark at each anchor, with a count when it has several;
   * a click opens its callouts), "hover" (marks; hovering opens them), or
   * "list" (numbered marks, the notes listed at the canvas's edge).
   */
  calloutMode: PropTypes.oneOf(["shown", "hidden", "hover", "list"]),

  /**
   * How edge labels show: "always", "hover" (while the edge, or a node at
   * either end, is hovered or selected), or "off". Switching redraws
   * nothing.
   */
  edgeLabels: PropTypes.oneOf(["always", "hover", "off"]),

  /**
   * How labels drawn outside a node show (a container's border ports):
   * "always", "hover" (while the node is hovered or selected), or "off".
   * A card's rows are its content, and always show.
   */
  portLabels: PropTypes.oneOf(["always", "hover", "off"]),

  /**
   * Closing a collapsed container's space along the flow: "right" (a
   * left-to-right flow: what lies beyond its right edge moves left), "down"
   * (top to bottom), or "none". The app lays out with containers expanded;
   * everything beyond a collapsed one moves back together, as far as it
   * can without coming closer than `reflowGap` to a node that stayed.
   * Positions depend only on the levels in force (a person's, or the
   * app's), never on the order of collapsing; zoom's levels never move
   * anything. siftflo.reflow works out the same positions in Python.
   */
  reflow: PropTypes.oneOf(["right", "down", "none"]),

  /**
   * The closest a reflowed node comes to one that stayed, in px. By
   * default, the smallest gap along the flow between neighbors in the
   * app's layout.
   */
  reflowGap: PropTypes.number,

  /** Collapse and expand a container by double-clicking it (still
   * reported as doubleClickedNode). */
  collapseOnDoubleClick: PropTypes.bool,

  /**
   * How a node's status shows: "icon" (its icon, in ink, its word on hover;
   * the default), "word", "both", or "none".
   */
  statusStyle: PropTypes.oneOf(["icon", "word", "both", "none"]),

  /**
   * Whose attention is on which nodes, from outside the canvas: node ids
   * (the theme's --sf-highlight, no face: a list entry hovered, say), or
   * groups, most recent first: {ids, color, label, initials, icon, face}
   * (an assistant talking about nodes, a teammate looking at them). Each
   * node shows the ring and glow of the latest group naming it, and
   * everyone looking at it as faces above its upper left (a group with a
   * label, initials, or an icon shows one unless face is false). Whole even
   * when muted. Changing it redraws no node, so a page's own script can set
   * it as the pointer moves (dash_clientside.set_props(id, {highlighted:
   * [...]})). A node hidden in a collapsed container lights the container;
   * ids the graph lacks are ignored. The canvas never sets it (a person's
   * choice is selectedNodes).
   */
  highlighted: PropTypes.arrayOf(
    PropTypes.oneOfType([
      PropTypes.string,
      PropTypes.shape({
        /** The nodes this group is looking at. */
        ids: PropTypes.arrayOf(PropTypes.string),
        /** Its ring's and face's color (any CSS color); the theme's if none. */
        color: PropTypes.string,
        /** Who: the face's tooltip and spoken label. */
        label: PropTypes.string,
        /** The face's text (else the label's first letter). */
        initials: PropTypes.string,
        /** The face's icon instead of initials: a built-in name or {path}. */
        icon: PropTypes.oneOfType([PropTypes.string, PropTypes.object]),
        /** False: the ring alone (the person's own attention, say). */
        face: PropTypes.bool,
      }),
    ]),
  ),

  /** CSS classes on the frame, beside "siftflo". */
  className: PropTypes.string,

  /** CSS on the frame (its height, say: 480 px by default). */
  style: PropTypes.object,

  /** The node last clicked: {id, time}, and its `data` if it has any. */
  clickedNode: PropTypes.object,

  /** The node last double-clicked: {id, time}, and its `data`. */
  doubleClickedNode: PropTypes.object,

  /** The edge last clicked: {id, time}, and its `data`. */
  clickedEdge: PropTypes.object,

  /**
   * The port last clicked: {node, port, side ("in" or "out"), time}, and
   * its node's `data`.
   */
  clickedPort: PropTypes.object,

  /** Where the empty canvas was last clicked, in the nodes' coordinates: {x, y, time}. */
  clickedPane: PropTypes.object,

  /**
   * The level a person last chose for a node: {id, level, moved, time},
   * `moved` holding every node the reflow has moved, {id: {x, y}} (as the
   * app places them: a glyph's center, a card's top-left corner).
   */
  changedLevel: PropTypes.object,

  /**
   * The toggle mark a person last flipped: {id, mark, on, time}, and the
   * node's `data`. The canvas shows the change at once and keeps it until
   * the app sends a different value for that mark on that node (the node's
   * `marks` naming it, or not), so the app needn't send the graph back.
   */
  toggledMark: PropTypes.object,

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
   * left out), an unknown kind or preset (drawn with the default). A
   * FlowGraph's check() gives the same list in Python.
   */
  problems: PropTypes.arrayOf(PropTypes.object),

  /** Dash's: how the component reports its props. */
  setProps: PropTypes.func,
};

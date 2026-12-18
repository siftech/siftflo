// The canvas: React Flow with siftflo's nodes and edges, its frame's theme
// as CSS variables, levels of detail, callouts, and every event reported
// as a Dash prop.

import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  useEdgesState,
  useNodesState,
  useReactFlow,
  useViewportStore,
} from "@xyflow/react";
import CardNode from "./CardNode";
import ContainerNode from "./ContainerNode";
import GlyphNode from "./GlyphNode";
import SiftEdge, { EdgeLitContext } from "./SiftEdge";
import { CalloutLayer } from "./Callouts";
import { buildGraph, checkCallouts } from "./graph";
import { DEFAULT_LEVEL_ZOOM, DEFAULT_MEASURES, sizeVariables } from "./geometry";
import { DEFAULT_LABELS, LabelsContext } from "./labels";
import { StatusStyleContext, ToggleContext } from "./status";
import { AttentionFaces, Highlight, attentionOf } from "./highlight";
import { LevelContext, levelAt } from "./levels";
import { PortClickContext } from "./ports";
import { reflowShifts } from "./reflow";
import { resolveVocabulary } from "./vocabulary";

// Defined once, outside rendering: React Flow warns (and re-mounts every
// node) when these objects change.
const NODE_TYPES = { card: CardNode, glyph: GlyphNode, container: ContainerNode };
const EDGE_TYPES = { siftflo: SiftEdge };
const NO_CALLOUTS = [];
const NO_GRAPH = {};
// The measures that size nodes, as CSS variables on the frame (from
// geometry.json, which Python reads too).
const SIZE_VARIABLES = sizeVariables();
// How edge and port labels show: always, while hovered or selected, or not.
const LABEL_MODES = ["always", "hover", "off"];

/** The page's color scheme, followed live, for colorMode "system". */
function useSystemDark() {
  const query =
    typeof window !== "undefined" && window.matchMedia
      ? window.matchMedia("(prefers-color-scheme: dark)")
      : null;
  const [dark, setDark] = useState(query ? query.matches : false);
  useEffect(() => {
    if (!query) {
      return undefined;
    }
    const changed = (event) => setDark(event.matches);
    query.addEventListener("change", changed);
    return () => query.removeEventListener("change", changed);
  }, [query]);
  return dark;
}

/** setProps, called only when a value changed: Dash re-renders on every call. */
function useReporter(setProps) {
  const last = useRef({});
  return useCallback(
    (values) => {
      if (!setProps) {
        return;
      }
      const changed = {};
      for (const [name, value] of Object.entries(values)) {
        const text = JSON.stringify(value);
        if (last.current[name] !== text) {
          last.current[name] = text;
          changed[name] = value;
        }
      }
      if (Object.keys(changed).length) {
        setProps(changed);
      }
    },
    [setProps],
  );
}

/**
 * The nodes as shown: each card's and container's level (set by a person,
 * else by the app, else by zoom), a collapsed container's children hidden
 * (and its size its card's), glyphs always glyphs.
 */
function applyLevels(nodes, chosen, zoomLevel) {
  const levels = new Map();
  for (const node of nodes) {
    const level =
      node.type === "glyph"
        ? "glyph"
        : chosen[node.id] || node.data.level || zoomLevel;
    levels.set(node.id, level);
  }
  const parents = new Map(nodes.map((node) => [node.id, node.parentId]));
  // Hidden when any container it's inside isn't shown in full.
  const collapsedAbove = (id) => {
    let parent = parents.get(id);
    while (parent !== undefined) {
      if (levels.get(parent) !== "full") {
        return true;
      }
      parent = parents.get(parent);
    }
    return false;
  };
  return nodes.map((node) => {
    const level = levels.get(node.id);
    const shown = { ...node, data: { ...node.data, shownLevel: level } };
    if (node.type === "container" && level !== "full") {
      shown.style = undefined;  // a collapsed container is sized as its card
    }
    if (node.parentId !== undefined && collapsedAbove(node.id)) {
      shown.hidden = true;
    }
    return shown;
  });
}

/**
 * Edges to or from a node hidden inside a collapsed container, drawn to
 * the nearest container shown instead (its `in` or `out`); an edge whose
 * two ends land on the same container is left out while it's collapsed.
 */
function retarget(edges, nodes) {
  const hidden = new Set(nodes.filter((node) => node.hidden).map((node) => node.id));
  if (!hidden.size) {
    return edges;
  }
  const parents = new Map(nodes.map((node) => [node.id, node.parentId]));
  const shown = (id) => {
    let current = id;
    while (hidden.has(current) && parents.get(current) !== undefined) {
      current = parents.get(current);
    }
    return current;
  };
  const drawn = [];
  for (const edge of edges) {
    const source = shown(edge.source);
    const target = shown(edge.target);
    if (source === edge.source && target === edge.target) {
      drawn.push(edge);
      continue;
    }
    if (source === target) {
      continue;  // inside one collapsed container
    }
    drawn.push({
      ...edge,
      source,
      target,
      sourceHandle: source === edge.source ? edge.sourceHandle : "out",
      targetHandle: target === edge.target ? edge.targetHandle : "in",
    });
  }
  return drawn;
}

/**
 * Callouts whose anchor is hidden inside a collapsed container, pointed at
 * the nearest container shown instead (proposal 20), as edges are: a node's
 * or a port's callout goes to the container, an edge's to its container
 * when both its ends are inside it (an edge with one end hidden is drawn to
 * the container, keeping its id, so its callout follows it already).
 * Expanding the container puts them back.
 */
function calloutAnchors(callouts, nodes, edges) {
  const hidden = new Set(nodes.filter((node) => node.hidden).map((node) => node.id));
  if (!hidden.size || !callouts.length) {
    return callouts;
  }
  const parents = new Map(nodes.map((node) => [node.id, node.parentId]));
  const shown = (id) => {
    let current = id;
    while (hidden.has(current) && parents.get(current) !== undefined) {
      current = parents.get(current);
    }
    return current;
  };
  const edgesById = new Map(edges.map((edge) => [edge.id, edge]));
  return callouts.map((callout) => {
    const anchor = callout.anchor || {};
    if (anchor.node !== undefined) {
      const id = String(anchor.node);
      const to = shown(id);
      return to === id ? callout : { ...callout, anchor: { node: to } };
    }
    if (anchor.edge !== undefined) {
      const edge = edgesById.get(String(anchor.edge));
      if (edge && hidden.has(edge.source) && shown(edge.source) === shown(edge.target)) {
        return { ...callout, anchor: { node: shown(edge.source) } };
      }
    }
    return callout;
  });
}

/** The new items, each keeping what React Flow knows of it already: whether
 * it's selected, and (for the same graph from the app) where it was dragged. */
function keepState(shown, fresh, samePositions) {
  const before = new Map(shown.map((item) => [item.id, item]));
  return fresh.map((item) => {
    const old = before.get(item.id);
    if (!old) {
      return item;
    }
    const kept = { ...item };
    if (old.selected) {
      kept.selected = true;
    }
    if (samePositions && old.position) {
      kept.position = old.position;
    }
    return kept;
  });
}

export default function Canvas(props) {
  const {
    setProps,
    colorMode,
    measures: appMeasures,
    className,
    style,
  } = props;
  const report = useReporter(setProps);
  const { screenToFlowPosition } = useReactFlow();
  const systemDark = useSystemDark();
  const dark = colorMode === "dark" || (colorMode === "system" && systemDark);

  // Keyed by content, not identity: a re-render (each report Dash takes
  // back is one) may pass equal objects anew, and rebuilding the graph then
  // would drop the selection and any dragging.
  // The graph is one prop, {nodes, edges, callouts, vocabulary, preset}.
  const appGraph = props.graph || NO_GRAPH;
  const measuresKey = JSON.stringify(appMeasures || {});
  const vocabularyKey = JSON.stringify(appGraph.vocabulary || {});
  const labelsKey = JSON.stringify(props.labels || {});
  const labels = useMemo(
    () => ({ ...DEFAULT_LABELS, ...JSON.parse(labelsKey) }),
    [labelsKey],
  );
  const levelZoomKey = JSON.stringify(
    props.levelZoom === undefined ? DEFAULT_LEVEL_ZOOM : props.levelZoom,
  );
  const measures = useMemo(
    () => ({ ...DEFAULT_MEASURES, ...JSON.parse(measuresKey) }),
    [measuresKey],
  );
  const levelZoom = useMemo(() => JSON.parse(levelZoomKey), [levelZoomKey]);
  const graph = useMemo(() => {
    const problems = [];
    const vocabulary = resolveVocabulary(
      appGraph.preset,
      JSON.parse(vocabularyKey),
      problems,
    );
    const built = buildGraph(
      appGraph.nodes,
      appGraph.edges,
      vocabulary,
      measures,
      problems,
    );
    const callouts = checkCallouts(
      appGraph.callouts || NO_CALLOUTS,
      built.nodes,
      built.edges,
      vocabulary,
      problems,
    );
    // Whether any edge kind shows its labels on hover (proposal 10), so
    // hovering is tracked even when the canvas's own setting isn't "hover".
    const hoverKinds = Object.values(vocabulary.edges).some(
      (spec) => spec.labels === "hover",
    );
    return { ...built, callouts, problems, hoverKinds };
  }, [
    appGraph.nodes,
    appGraph.edges,
    appGraph.callouts,
    appGraph.preset,
    vocabularyKey,
    measures,
  ]);

  // The app's own data on each node, sent back with its clicks (so a
  // callback needn't look the node up again).
  const appData = useMemo(() => {
    const byId = new Map();
    for (const node of graph.nodes) {
      if (node.data.data !== undefined) {
        byId.set(node.id, node.data.data);
      }
    }
    return byId;
  }, [graph]);
  const withData = useCallback(
    (event, id) =>
      appData.has(id) ? { ...event, data: appData.get(id) } : event,
    [appData],
  );

  // Levels: zoom's (only its step, so panning doesn't redraw), and a
  // person's, which a node keeps.
  const zoomLevel = useViewportStore((state) =>
    levelAt(state.transform[2], levelZoom),
  );
  const [chosen, setChosen] = useState({});
  const levelsShown = useMemo(
    () => applyLevels(graph.nodes, chosen, zoomLevel),
    [graph, chosen, zoomLevel],
  );

  // An app's new level for a node wins over a person's choice: a graph
  // with every container's level "full" expands them all.
  const appLevels = useRef(new Map());
  useEffect(() => {
    const before = appLevels.current;
    const changed = graph.nodes
      .filter((node) => before.has(node.id) && before.get(node.id) !== node.data.level)
      .map((node) => node.id);
    appLevels.current = new Map(graph.nodes.map((node) => [node.id, node.data.level]));
    if (changed.length) {
      setChosen((choices) => {
        const kept = { ...choices };
        for (const id of changed) {
          delete kept[id];
        }
        return kept;
      });
    }
  }, [graph]);

  // Reflow: a collapsed container's space closed along the flow, from the
  // app's positions and the levels a person or the app set (zoom's never
  // move anything), as siftflo.reflow works it out in Python.
  const reflow = ["right", "down", "none"].includes(props.reflow) ? props.reflow : "right";
  const reflowGap = typeof props.reflowGap === "number" ? props.reflowGap : null;
  const shifts = useMemo(() => {
    const placed = graph.nodes
      .filter((node) => node.parentId === undefined)
      .map((node) => ({ ...node.data, id: node.id }));
    return reflowShifts(placed, chosen, reflow, reflowGap, measures.ring);
  }, [graph, chosen, reflow, reflowGap, measures]);
  const shownNodes = useMemo(
    () =>
      levelsShown.map((node) => {
        const shift = shifts[node.id];
        if (!shift) {
          return node;
        }
        const position =
          reflow === "right"
            ? { x: node.position.x + shift, y: node.position.y }
            : { x: node.position.x, y: node.position.y + shift };
        return { ...node, position };
      }),
    [levelsShown, shifts, reflow],
  );
  const shownEdges = useMemo(
    () => retarget(graph.edges, levelsShown),
    [graph, levelsShown],
  );
  const shownCallouts = useMemo(
    () => calloutAnchors(graph.callouts, levelsShown, graph.edges),
    [graph, levelsShown],
  );

  // React Flow keeps its own copy, for dragging and selecting; a new graph
  // from the app replaces it, keeping what's selected that's still there
  // (and where nodes were dragged, when only zoom's levels changed).
  const [nodes, setNodes, onNodesChange] = useNodesState(shownNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(shownEdges);
  const appliedGraph = useRef(null);
  const appliedShifts = useRef(null);
  useEffect(() => {
    const sameGraph = appliedGraph.current === graph;
    const shiftsKey = JSON.stringify(shifts);
    const sameShifts = appliedShifts.current === shiftsKey;
    appliedGraph.current = graph;
    appliedShifts.current = shiftsKey;
    setNodes((shown) => keepState(shown, shownNodes, sameGraph && sameShifts));
  }, [graph, shifts, shownNodes, setNodes]);
  useEffect(() => {
    setEdges((shown) => keepState(shown, shownEdges, false));
  }, [shownEdges, setEdges]);

  // Problems are a prop the app can read, and the browser console's.
  useEffect(() => {
    if (graph.problems.length) {
      console.warn("siftflo:", graph.problems);
    }
    report({ problems: graph.problems });
  }, [graph, report]);

  const now = () => Date.now();
  const onPortClick = useCallback(
    (port) =>
      report({ clickedPort: withData({ ...port, time: now() }, port.node) }),
    [report, withData],
  );
  // A person's level, reported once its reflow is worked out: with every
  // node the reflow has moved, where it put them (as the app places them).
  const pendingLevel = useRef(null);
  const chooseLevel = useCallback((id, level) => {
    pendingLevel.current = { id, level };
    setChosen((before) => ({ ...before, [id]: level }));
  }, []);
  useEffect(() => {
    if (!pendingLevel.current) {
      return;
    }
    const { id, level } = pendingLevel.current;
    pendingLevel.current = null;
    const moved = {};
    for (const node of graph.nodes) {
      const shift = shifts[node.id];
      if (!shift) {
        continue;
      }
      const at = node.data.position || { x: 0, y: 0 };
      moved[node.id] =
        reflow === "right" ? { x: at.x + shift, y: at.y } : { x: at.x, y: at.y + shift };
    }
    report({ changedLevel: { id, level, moved, time: now() } });
  }, [shifts, graph, reflow, report]);
  // Toggle marks (a mark whose spec says `toggle`, such as "pinned"): a
  // person flips one on the canvas, drawn at once and reported, without a
  // round trip; their choice holds until the app sends a different value
  // for that mark on that node (as a person's level does).
  const [toggled, setToggled] = useState({});
  const flipMark = useCallback(
    (id, mark, on) => {
      setToggled((before) => ({ ...before, [id]: { ...before[id], [mark]: on } }));
      report({ toggledMark: withData({ id, mark, on, time: now() }, id) });
    },
    [report, withData],
  );
  const toggleState = useMemo(
    () => ({ overrides: toggled, flip: flipMark }),
    [toggled, flipMark],
  );
  const appMarks = useRef(new Map());
  useEffect(() => {
    const before = appMarks.current;
    const named = new Map(
      graph.nodes.map((node) => [node.id, new Set(node.data.marks || [])]),
    );
    appMarks.current = named;
    setToggled((choices) => {
      let changed = false;
      const kept = {};
      for (const [id, marks] of Object.entries(choices)) {
        const current = named.get(id);
        const was = before.get(id);
        const left = {};
        for (const [mark, on] of Object.entries(marks)) {
          // Kept while the app's value is what it was (it hasn't caught up,
          // or doesn't keep it); dropped once the app changes it, or the
          // node is gone.
          if (current && was && current.has(mark) === was.has(mark)) {
            left[mark] = on;
          } else {
            changed = true;
          }
        }
        if (Object.keys(left).length) {
          kept[id] = left;
        }
      }
      return changed ? kept : choices;
    });
  }, [graph]);
  const onNodeClick = useCallback(
    (_event, node) =>
      report({ clickedNode: withData({ id: node.id, time: now() }, node.id) }),
    [report, withData],
  );
  // A container collapses and expands by double-click, too (the
  // double-click is still reported, for an app's own use).
  const collapseOnDoubleClick = props.collapseOnDoubleClick !== false;
  const onNodeDoubleClick = useCallback(
    (_event, node) => {
      report({
        doubleClickedNode: withData({ id: node.id, time: now() }, node.id),
      });
      if (collapseOnDoubleClick && node.type === "container") {
        const shown = (node.data && node.data.shownLevel) || "full";
        chooseLevel(node.id, shown === "full" ? "compact" : "full");
      }
    },
    [report, withData, collapseOnDoubleClick, chooseLevel],
  );
  const onEdgeClick = useCallback(
    (_event, edge) => {
      const clicked = { id: edge.id, time: now() };
      if (edge.data && edge.data.data !== undefined) {
        clicked.data = edge.data.data;
      }
      report({ clickedEdge: clicked });
    },
    [report],
  );
  const onPaneClick = useCallback(
    (event) => {
      // Where on the canvas, in the nodes' coordinates (not the screen's).
      const at = screenToFlowPosition({ x: event.clientX, y: event.clientY });
      report({ clickedPane: { x: at.x, y: at.y, time: now() } });
    },
    [report, screenToFlowPosition],
  );
  const onSelectionChange = useCallback(
    ({ nodes: chosenNodes, edges: chosenEdges }) =>
      report({
        selectedNodes: chosenNodes.map((node) => node.id),
        selectedEdges: chosenEdges.map((edge) => edge.id),
      }),
    [report],
  );

  // Labels on hover: what's hovered, kept only in that mode, so edges
  // don't redraw as the pointer moves otherwise.
  const edgeLabels = LABEL_MODES.includes(props.edgeLabels) ? props.edgeLabels : "always";
  const portLabels = LABEL_MODES.includes(props.portLabels) ? props.portLabels : "always";
  const hoverLabels = edgeLabels === "hover" || graph.hoverKinds;
  const [hovered, setHovered] = useState({ node: null, edge: null });
  const hover = useCallback(
    (change) => setHovered((before) => ({ ...before, ...change })),
    [],
  );
  const onNodeMouseEnter = useCallback(
    (_event, node) => hoverLabels && hover({ node: node.id }),
    [hoverLabels, hover],
  );
  const onNodeMouseLeave = useCallback(
    () => hoverLabels && hover({ node: null }),
    [hoverLabels, hover],
  );
  const onEdgeMouseEnter = useCallback(
    (_event, edge) => hoverLabels && hover({ edge: edge.id }),
    [hoverLabels, hover],
  );
  const onEdgeMouseLeave = useCallback(
    () => hoverLabels && hover({ edge: null }),
    [hoverLabels, hover],
  );
  const lit = useMemo(() => {
    if (!hoverLabels) {
      return null;
    }
    const selected = new Set(
      nodes.filter((node) => node.selected).map((node) => node.id),
    );
    return { ...hovered, selected };
  }, [hoverLabels, hovered, nodes]);

  // Callouts: where people dragged them, and which are open.
  const [offsets, setOffsets] = useState({});
  const [opened, setOpened] = useState(() => new Set());
  const openedNow = useRef(opened);  // read by the toggle, outside rendering
  const moveCallout = useCallback(
    (id, offset) => {
      setOffsets((before) => ({ ...before, [id]: offset }));
      report({ movedCallout: { id, offset, time: now() } });
    },
    [report],
  );
  const toggleCallout = useCallback(
    (id) => {
      const after = new Set(openedNow.current);
      const open = !after.has(id);
      if (open) {
        after.add(id);
      } else {
        after.delete(id);
      }
      openedNow.current = after;
      setOpened(after);
      report({ clickedCallout: { id, open, time: now() } });
    },
    [report],
  );
  const clickCallout = useCallback(
    (id) => report({ clickedCallout: { id, open: true, time: now() } }),
    [report],
  );

  // The frame's own mark, so its highlight rule reaches no other canvas on
  // the page; the ids follow levels (a hidden node lights its container).
  const frame = useId();
  const highlightKey = JSON.stringify(props.highlighted || []);
  // Whose attention is where: each lit node's ring, and its faces.
  const attention = useMemo(
    () => attentionOf(JSON.parse(highlightKey), shownNodes),
    [highlightKey, shownNodes],
  );

  const frameStyle = {
    width: "100%",
    height: 480,
    ...SIZE_VARIABLES,
    ...(style || {}),
  };
  const frameClasses = [
    "siftflo",
    dark ? "sf-dark" : "sf-light",
    `sf-edge-labels-${edgeLabels}`,
    `sf-port-labels-${portLabels}`,
  ];
  if (className) {
    frameClasses.push(className);
  }
  return (
    <LabelsContext.Provider value={labels}>
     <StatusStyleContext.Provider value={props.statusStyle || "icon"}>
      <EdgeLitContext.Provider value={lit}>
        <PortClickContext.Provider value={onPortClick}>
          <ToggleContext.Provider value={toggleState}>
          <LevelContext.Provider value={chooseLevel}>
            <div
              id={props.id}
              className={frameClasses.join(" ")}
              style={frameStyle}
              data-sf-frame={frame}
            >
              <Highlight frame={frame} rings={attention.rings} />
              <ReactFlow
                nodes={nodes}
                edges={edges}
                nodeTypes={NODE_TYPES}
                edgeTypes={EDGE_TYPES}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onNodeClick={onNodeClick}
                onNodeDoubleClick={onNodeDoubleClick}
                onEdgeClick={onEdgeClick}
                onPaneClick={onPaneClick}
                onSelectionChange={onSelectionChange}
                onNodeMouseEnter={onNodeMouseEnter}
                onNodeMouseLeave={onNodeMouseLeave}
                onEdgeMouseEnter={onEdgeMouseEnter}
                onEdgeMouseLeave={onEdgeMouseLeave}
                colorMode={dark ? "dark" : "light"}
                fitView={props.fitView}
                minZoom={props.minZoom}
                maxZoom={props.maxZoom}
                nodesDraggable={props.nodesDraggable}
                nodesConnectable={false}
                selectNodesOnDrag={props.selectOnDrag}
                onlyRenderVisibleElements={props.onlyRenderVisible}
                zoomOnDoubleClick={false}
              >
                {props.background ? (
                  <Background gap={20} size={1} color="var(--sf-dots)" />
                ) : null}
                {props.controls ? <Controls showInteractive={false} /> : null}
                {props.minimap ? <MiniMap pannable zoomable /> : null}
                {attention.faces.size ? <AttentionFaces faces={attention.faces} /> : null}
                {shownCallouts.length ? (
                  <CalloutLayer
                    callouts={shownCallouts}
                    mode={props.calloutMode}
                    edges={edges}
                    offsets={offsets}
                    opened={opened}
                    farOut={zoomLevel === "glyph"}
                    onMove={moveCallout}
                    onToggle={toggleCallout}
                    onClick={clickCallout}
                  />
                ) : null}
              </ReactFlow>
            </div>
          </LevelContext.Provider>
          </ToggleContext.Provider>
        </PortClickContext.Provider>
      </EdgeLitContext.Provider>
     </StatusStyleContext.Provider>
    </LabelsContext.Provider>
  );
}

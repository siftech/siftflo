// The canvas: React Flow with siftflo's nodes and edges, its frame's theme
// as CSS variables, and every event reported as a Dash prop.

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  useEdgesState,
  useNodesState,
  useReactFlow,
} from "@xyflow/react";
import CardNode from "./CardNode";
import GlyphNode from "./GlyphNode";
import SiftEdge from "./SiftEdge";
import { buildGraph } from "./graph";
import { DEFAULT_MEASURES } from "./geometry";
import { PortClickContext } from "./ports";
import { resolveVocabulary } from "./vocabulary";

// Defined once, outside rendering: React Flow warns (and re-mounts every
// node) when these objects change.
const NODE_TYPES = { card: CardNode, glyph: GlyphNode };
const EDGE_TYPES = { siftflo: SiftEdge };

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

/** The new items, each selected if an item with its id was. */
function keepSelected(shown, fresh) {
  const selected = new Set(
    shown.filter((item) => item.selected).map((item) => item.id),
  );
  if (!selected.size) {
    return fresh;
  }
  return fresh.map((item) =>
    selected.has(item.id) ? { ...item, selected: true } : item,
  );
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
  const measuresKey = JSON.stringify(appMeasures || {});
  const vocabularyKey = JSON.stringify(props.vocabulary || {});
  const measures = useMemo(
    () => ({ ...DEFAULT_MEASURES, ...JSON.parse(measuresKey) }),
    [measuresKey],
  );
  const graph = useMemo(() => {
    const problems = [];
    const vocabulary = resolveVocabulary(
      props.preset,
      JSON.parse(vocabularyKey),
      problems,
    );
    const built = buildGraph(
      props.nodes,
      props.edges,
      vocabulary,
      measures,
      problems,
    );
    return { ...built, problems };
  }, [props.nodes, props.edges, props.preset, vocabularyKey, measures]);

  // React Flow keeps its own copy, for dragging and selecting; a new graph
  // from the app replaces it, keeping what's selected that's still there.
  const [nodes, setNodes, onNodesChange] = useNodesState(graph.nodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(graph.edges);
  useEffect(() => {
    setNodes((shown) => keepSelected(shown, graph.nodes));
    setEdges((shown) => keepSelected(shown, graph.edges));
  }, [graph, setNodes, setEdges]);

  // Problems are a prop the app can read, and the browser console's.
  useEffect(() => {
    if (graph.problems.length) {
      console.warn("siftflo:", graph.problems);
    }
    report({ problems: graph.problems });
  }, [graph, report]);

  const now = () => Date.now();
  const onPortClick = useCallback(
    (port) => report({ clickedPort: { ...port, time: now() } }),
    [report],
  );
  const onNodeClick = useCallback(
    (_event, node) => report({ clickedNode: { id: node.id, time: now() } }),
    [report],
  );
  const onNodeDoubleClick = useCallback(
    (_event, node) =>
      report({ doubleClickedNode: { id: node.id, time: now() } }),
    [report],
  );
  const onEdgeClick = useCallback(
    (_event, edge) => report({ clickedEdge: { id: edge.id, time: now() } }),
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
    ({ nodes: chosen, edges: chosenEdges }) =>
      report({
        selectedNodes: chosen.map((node) => node.id),
        selectedEdges: chosenEdges.map((edge) => edge.id),
      }),
    [report],
  );

  const frameStyle = {
    width: "100%",
    height: 480,
    ...(style || {}),
  };
  const frameClasses = ["siftflo", dark ? "sf-dark" : "sf-light"];
  if (className) {
    frameClasses.push(className);
  }
  return (
    <PortClickContext.Provider value={onPortClick}>
      <div
        id={props.id}
        className={frameClasses.join(" ")}
        style={frameStyle}
      >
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
        </ReactFlow>
      </div>
    </PortClickContext.Provider>
  );
}

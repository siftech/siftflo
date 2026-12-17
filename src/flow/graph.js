// The app's nodes and edges, checked and turned into React Flow's.
//
// Every node declares its ports, and an edge naming one that doesn't exist
// is left out and reported (dash-flows sent large graphs into a React update
// loop on such edges). Duplicate ids and unknown kinds are reported too.

import { glyphExtent } from "./geometry";
import { kindSpec } from "./vocabulary";

// Every node has these two ports besides its rows: edges into and out of
// the node as a whole (a glyph's sides, a card's title row).
export const NODE_IN = "in";
export const NODE_OUT = "out";

/** A node's ports: the ids edges may arrive at, and leave from. */
export function portsOf(node) {
  const inputs = (node.inputs || []).map((row) => row.id);
  const outputs = (node.outputs || []).map((row) => row.id);
  return {
    target: new Set([NODE_IN, ...inputs]),
    source: new Set([NODE_OUT, ...outputs]),
  };
}

/**
 * React Flow's nodes and edges for the app's, and the problems found:
 * {nodes, edges, problems}. `measures` sizes glyphs, whose box reaches their
 * ring's outer edge so their edges stop there.
 */
export function buildGraph(appNodes, appEdges, vocabulary, measures, problems) {
  const nodes = [];
  const ports = new Map();
  for (const node of appNodes || []) {
    if (!node || node.id === undefined || node.id === null) {
      problems.push({ problem: "node without an id", detail: "left out" });
      continue;
    }
    const id = String(node.id);
    if (ports.has(id)) {
      problems.push({
        problem: "duplicate node",
        node: id,
        detail: "a second node with this id was left out",
      });
      continue;
    }
    const spec = kindSpec(vocabulary, "nodes", node.kind, problems, {
      node: id,
    });
    const shape = node.shape || spec.shape || "card";
    ports.set(id, portsOf(node));
    const portSpecs = {};
    for (const row of [...(node.inputs || []), ...(node.outputs || [])]) {
      portSpecs[row.id] = kindSpec(vocabulary, "ports", row.kind, problems, {
        node: id,
        port: row.id,
      });
    }
    const data = { ...node, spec, portSpecs, measures };
    const flowNode = {
      id,
      type: shape === "glyph" ? "glyph" : "card",
      position: node.position || { x: 0, y: 0 },
      data,
    };
    if (shape === "glyph") {
      // The box is the glyph out to its ring, centered on the node's
      // position, so a layout computed in Python places glyphs by center.
      const extent = glyphExtent(
        spec.family || "known",
        Boolean(node.image),
        Boolean(node.color),
        measures.ring,
      );
      flowNode.position = {
        x: flowNode.position.x - extent.x,
        y: flowNode.position.y - extent.y,
      };
      data.extent = extent;
    }
    nodes.push(flowNode);
  }

  const edges = [];
  const edgeIds = new Set();
  for (const edge of appEdges || []) {
    if (!edge) {
      continue;
    }
    const source = String(edge.source);
    const target = String(edge.target);
    const sourcePort = edge.sourcePort || NODE_OUT;
    const targetPort = edge.targetPort || NODE_IN;
    const id = String(
      edge.id ?? `${source}:${sourcePort}->${target}:${targetPort}`,
    );
    const missing = missingEnd(ports, source, sourcePort, target, targetPort);
    if (missing) {
      problems.push({ problem: "missing port", edge: id, ...missing });
      continue;
    }
    if (edgeIds.has(id)) {
      problems.push({
        problem: "duplicate edge",
        edge: id,
        detail: "a second edge with this id was left out",
      });
      continue;
    }
    edgeIds.add(id);
    const spec = kindSpec(vocabulary, "edges", edge.kind, problems, {
      edge: id,
    });
    edges.push({
      id,
      source,
      target,
      sourceHandle: sourcePort,
      targetHandle: targetPort,
      type: "siftflo",
      data: { spec, color: edge.color, label: edge.label, measures },
    });
  }
  return { nodes, edges };
}

/** What an edge names that doesn't exist, or null when both ends do. */
function missingEnd(ports, source, sourcePort, target, targetPort) {
  for (const [end, node, port, side] of [
    ["source", source, sourcePort, "source"],
    ["target", target, targetPort, "target"],
  ]) {
    const found = ports.get(node);
    if (!found) {
      return {
        end,
        node,
        port,
        detail: `no node "${node}"; the edge was left out`,
      };
    }
    if (!found[side].has(port)) {
      const kind = side === "source" ? "an output" : "an input";
      return {
        end,
        node,
        port,
        detail: `node "${node}" has no port "${port}" as ${kind}; the edge was left out`,
      };
    }
  }
  return null;
}

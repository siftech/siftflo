// The app's nodes and edges, checked and turned into React Flow's.
//
// Every node declares its ports, and an edge naming one that doesn't exist
// is left out and reported (dash-flows sent large graphs into a React update
// loop on such edges). Duplicate ids, unknown kinds, a missing parent, and a
// callout anchored to nothing are reported too.

import {
  containerHeight,
  GEOMETRY,
  glyphExtent,
  glyphScale,
  STACK_LAYERS_MAX,
  STACK_STEP,
} from "./geometry";
import { kindSpec } from "./vocabulary";

// Every node has these two ports besides its rows: edges into and out of
// the node as a whole (a glyph's sides, a card's title row).
export const NODE_IN = "in";
export const NODE_OUT = "out";

/** A node's shape: its own, else its kind's ("card", "glyph", "container"). */
export function shapeOf(node, spec) {
  return node.shape || spec.shape || "card";
}

/**
 * A node's ports: the ids edges may arrive at, and leave from. A
 * container's border ports face both ways: an input is arrived at from
 * outside and left from inside; an output, arrived at from inside and left
 * from outside.
 */
export function portsOf(node, shape) {
  const inputs = (node.inputs || []).map((row) => row.id);
  const outputs = (node.outputs || []).map((row) => row.id);
  if (shape === "container") {
    return {
      target: new Set([NODE_IN, ...inputs, ...outputs]),
      source: new Set([NODE_OUT, ...outputs, ...inputs]),
    };
  }
  return {
    target: new Set([NODE_IN, ...inputs]),
    source: new Set([NODE_OUT, ...outputs]),
  };
}

/** Parents before their children, as React Flow needs; order kept otherwise. */
function parentsFirst(nodes) {
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const placed = new Set();
  const ordered = [];
  const place = (node, seen) => {
    if (placed.has(node.id) || seen.has(node.id)) {
      return;  // placed already, or a cycle (reported by the caller)
    }
    seen.add(node.id);
    const parent = node.parentId && byId.get(node.parentId);
    if (parent) {
      place(parent, seen);
    }
    placed.add(node.id);
    ordered.push(node);
  };
  for (const node of nodes) {
    place(node, new Set());
  }
  return ordered;
}

/**
 * React Flow's nodes and edges for the app's: {nodes, edges}, with what
 * can't be drawn as given pushed onto `problems`. `measures` sizes glyphs,
 * whose box reaches their ring's outer edge so their edges stop there.
 */
export function buildGraph(appNodes, appEdges, vocabulary, measures, problems) {
  const nodes = [];
  // The toggle marks, offered on every node (Python's toggle_marks).
  const toggleList = toggleSpecs(vocabulary);
  const ports = new Map();
  const shapes = new Map();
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
    const shape = shapeOf(node, spec);
    ports.set(id, portsOf(node, shape));
    shapes.set(id, shape);
    const portSpecs = {};
    for (const row of [...(node.inputs || []), ...(node.outputs || [])]) {
      portSpecs[row.id] = kindSpec(vocabulary, "ports", row.kind, problems, {
        node: id,
        port: row.id,
      });
    }
    const data = {
      ...node,
      spec,
      shape,
      portSpecs,
      measures,
      statusSpec: statusSpec(vocabulary, node.status, problems, { node: id }),
      // A node's marks drawn as chips: its toggle marks are drawn as
      // their buttons instead (toggleList, on when named in its marks).
      markList: markSpecs(vocabulary, node.marks, problems, { node: id }).filter(
        (mark) => !mark.toggle,
      ),
      toggleList,
    };
    checkNodeChoices(node, problems, id);
    const flowNode = {
      id,
      type: shape === "glyph" ? "glyph" : shape === "container" ? "container" : "card",
      position: node.position || { x: 0, y: 0 },
      data,
    };
    if (shape === "container") {
      // A container's size is the app's (its children are laid out in it),
      // but never less than its header and border ports need.
      flowNode.style = {
        width: node.width || spec.width || GEOMETRY.container.width,
        height: containerHeight(data, spec),
      };
    }
    if (shape === "glyph") {
      // The box is the glyph out to its ring (and its stack), centered on
      // the node's position, so a layout computed in Python places glyphs
      // by center.
      const scale = glyphScale(spec, Boolean(node.image));
      const extent = glyphExtent(
        spec.family || "known",
        Boolean(node.image),
        Boolean(node.color),
        measures.ring,
        scale,
      );
      const layers = stackLayers(node.stack);
      data.extent = extent;
      data.layers = layers;
      data.scale = scale;
      const reach = layers * STACK_STEP * scale;
      flowNode.position = {
        x: flowNode.position.x - extent.x - reach,
        y: flowNode.position.y - extent.y - reach,
      };
    }
    if (node.parent !== undefined && node.parent !== null) {
      flowNode.parentId = String(node.parent);
    }
    const classes = classesOf(node);
    if (classes) {
      flowNode.className = classes;
    }
    nodes.push(flowNode);
  }
  // A parent must exist and be a container, or the child is drawn on its own.
  for (const node of nodes) {
    if (node.parentId === undefined) {
      continue;
    }
    if (shapes.get(node.parentId) !== "container") {
      problems.push({
        problem: "missing parent",
        node: node.id,
        parent: node.parentId,
        detail: `no container "${node.parentId}"; drawn on its own`,
      });
      delete node.parentId;
    }
  }
  muteInside(nodes);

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
    const flowEdge = {
      id,
      source,
      target,
      sourceHandle: sourcePort,
      targetHandle: targetPort,
      type: "siftflo",
      data: {
        spec,
        color: edge.color,
        label: edge.label,
        measures,
        data: edge.data,  // the app's own, sent back in clickedEdge
        muted: Boolean(edge.muted),
        markList: markSpecs(vocabulary, edge.marks, problems, { edge: id }),
      },
    };
    const classes = classesOf(edge);
    if (classes) {
      flowEdge.className = classes;
    }
    edges.push(flowEdge);
  }
  // Outlined edges after the rest (a stable sort: otherwise in the app's
  // order), so where one crosses another edge its band hides that edge's
  // line, as a bridge does, rather than being cut by it.
  edges.sort(
    (first, second) =>
      Number(first.data.spec.outline === true) -
      Number(second.data.spec.outline === true),
  );
  markAlternatives(edges);
  // No edge is lifted by hand (0.11.1): React Flow already draws a child one
  // level above its container and an edge at its deeper end's level, so an
  // edge inside a container is above the container and level with its
  // nodes, which are drawn after it: nodes above edges at every depth.
  // (siftflo 0.2.0 to 0.11.0 lifted such edges by one more level, which
  // drew them over the children.)
  return { nodes: parentsFirst(nodes), edges };
}

// A node's own fields that take one of a few names (a kind's are checked
// with the vocabulary, CHOICES): reported for the node, drawn as if unset.
// Python's NODE_CHOICES reports the same.
const NODE_CHOICES = { portSpacing: ["top", "even"] };

function checkNodeChoices(node, problems, id) {
  for (const [field, choices] of Object.entries(NODE_CHOICES)) {
    const value = node[field];
    if (value === undefined || value === null || choices.includes(value)) {
      continue;
    }
    problems.push({
      problem: "unknown choice",
      node: id,
      field,
      value,
      detail: `${field} is one of ${choices.join(", ")}, not "${value}"; drawn as if unset`,
    });
  }
}

/** A node's status's spec (the default's, reporting an unknown one), or
 * null for none. */
function statusSpec(vocabulary, status, problems, where) {
  if (status === undefined || status === null) {
    return null;
  }
  return kindSpec(vocabulary, "statuses", status, problems, where);
}

/** A node's or edge's marks' specs, in the order given; an unknown one is
 * reported and left out. */
function markSpecs(vocabulary, marks, problems, where) {
  const kinds = vocabulary.marks;
  const found = [];
  for (const name of marks || []) {
    if (name in kinds && name !== "default") {
      found.push({ name, ...kinds[name] });
    } else {
      problems.push({
        problem: "unknown kind",
        section: "marks",
        kind: name,
        ...where,
        detail: `no marks kind named "${name}"; left out`,
      });
    }
  }
  return found;
}

/** The vocabulary's toggle marks, in its order: [{name, ...spec}]. */
export function toggleSpecs(vocabulary) {
  return Object.entries(vocabulary.marks || {})
    .filter(([name, spec]) => name !== "default" && spec && spec.toggle)
    .map(([name, spec]) => ({ name, ...spec }));
}

/** A node's or edge's classes: the app's own (`className`), and siftflo's
 * for a muted one. */
function classesOf(item) {
  const classes = [];
  if (item.className) {
    classes.push(String(item.className));
  }
  if (item.muted) {
    classes.push("sf-muted");
  }
  return classes.join(" ");
}

/** A muted container mutes what's inside it, at every depth. */
function muteInside(nodes) {
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const isMuted = (node) => (node.className || "").split(" ").includes("sf-muted");
  for (const node of nodes) {
    let parent = node.parentId && byId.get(node.parentId);
    while (parent && !isMuted(node)) {
      if (isMuted(parent)) {
        node.className = node.className ? `${node.className} sf-muted` : "sf-muted";
      }
      parent = parent.parentId && byId.get(parent.parentId);
    }
  }
}

/** How many layers a stack of `count` draws behind its front: two at most. */
export function stackLayers(count) {
  const number = Number(count) || 0;
  return number > 1 ? Math.min(number - 1, STACK_LAYERS_MAX) : 0;
}

/**
 * Edges of a kind joining as "any one of these" (`join: "any"`) that
 * arrive at the same port, two or more: the last drawn draws the arc across
 * them all ("or", as feature models draw it), so no edge of the group
 * (an outlined band, say) is drawn over it.
 */
function markAlternatives(edges) {
  const groups = new Map();
  for (const edge of edges) {
    if (edge.data.spec.join !== "any") {
      continue;
    }
    const key = `${edge.target}\u0000${edge.targetHandle}`;
    groups.set(key, [...(groups.get(key) || []), edge]);
  }
  for (const group of groups.values()) {
    if (group.length > 1) {
      const last = group[group.length - 1];
      last.data = { ...last.data, orArc: true };
    }
  }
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

/**
 * The app's callouts, checked: each needs an id, text, and an anchor that
 * exists ({node}, {node, port}, or {edge}); the rest are left out and
 * reported. Each gets its kind's spec.
 */
export function checkCallouts(callouts, nodes, edges, vocabulary, problems) {
  const nodeIds = new Set(nodes.map((node) => node.id));
  const edgeIds = new Set(edges.map((edge) => edge.id));
  const checked = [];
  const seen = new Set();
  for (const callout of callouts || []) {
    const id = callout && callout.id !== undefined ? String(callout.id) : null;
    if (id === null || seen.has(id)) {
      problems.push({
        problem: id === null ? "callout without an id" : "duplicate callout",
        callout: id,
        detail: "left out",
      });
      continue;
    }
    const anchor = callout.anchor || {};
    const anchored =
      (anchor.node !== undefined && nodeIds.has(String(anchor.node))) ||
      (anchor.edge !== undefined && edgeIds.has(String(anchor.edge)));
    if (!anchored) {
      problems.push({
        problem: "callout without an anchor",
        callout: id,
        detail: "its anchor names no node or edge drawn; left out",
      });
      continue;
    }
    seen.add(id);
    const spec = kindSpec(vocabulary, "callouts", callout.kind, problems, {
      callout: id,
    });
    checked.push({ ...callout, id, spec });
  }
  return checked;
}

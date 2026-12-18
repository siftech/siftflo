"""Graphs for the canvas, built in Python: nodes, edges, and callouts, against
a vocabulary of kinds, and checked as the canvas would check them.

    from siftflo import Flow, ProvenanceGraph, row

    graph = ProvenanceGraph()
    rate = graph.add_glyph("rate", kind="value", title="energy rate", at=(60, 80))
    graph.add_card(
        "payback",
        kind="claim",
        title="Payback ≤ 10 yr",
        at=(240, 50),
        inputs=[row("supports", "the rate", kind="supports")],
    )
    graph.add_edge(rate, "payback", target_port="supports")
    Flow(graph, id="flow")

A graph class stands for a vocabulary, as networkx has its kinds of graph:
:class:`FlowGraph` knows only the default kinds, :class:`WorkflowGraph` and
:class:`ProvenanceGraph` siftflo's presets. A subclass declares only the
kinds it adds or changes, in its ``vocabulary`` class attribute, merged over
its parent's (as :func:`siftflo.presets.extend` merges them), all the way
down::

    class RatesGraph(ProvenanceGraph):
        vocabulary = {"ports": {"weighs": {"shape": "diamond"}}}

Builders take Python's names (``target_port``, ``label_position``, ``at``)
and write the canvas's (``targetPort``, ``labelPosition``, ``position``).
Each returns the new item's id. A node's or edge's ``data`` is the app's own:
the canvas ignores it and sends it back with the item's clicks.

The builders don't refuse a graph the canvas would draw: an edge to a node
not (yet) added is fine until the graph is shown. :meth:`FlowGraph.check`
lists what the canvas would report in its ``problems``, in the same words.
"""

from __future__ import annotations

import copy
from collections.abc import Iterable, Mapping
from typing import Any, ClassVar

from siftflo import geometry, reflow
from siftflo import legend as legends
from siftflo.presets import Vocabulary, extend, preset

# Every node has these two ports besides its rows: edges into and out of the
# node as a whole (a glyph's sides, a card's title row).
NODE_IN = "in"
NODE_OUT = "out"

SHAPES = ("card", "glyph", "container")

Point = tuple[float, float] | Mapping[str, float]
Color = str | tuple[str, str] | list[str]


# ------------------------------------------------------------------ parts


def row(
    id: str,
    value: str | float | None = None,
    *,
    label: str | None = None,
    kind: str | None = None,
) -> dict[str, Any]:
    """A card's input or output row, its port named `id`: an edge names it
    as its ``target_port`` (an input) or ``source_port`` (an output).

    >>> row("supports", "the rate", kind="supports")
    {'id': 'supports', 'value': 'the rate', 'kind': 'supports'}
    """
    return _present({"id": id, "value": value, "label": label, "kind": kind})


def badge(
    text: str | int,
    *,
    color: str | None = None,
    title: str | None = None,
) -> dict[str, Any]:
    """A node's badge, at its upper right: a count of appraisals, say.

    >>> badge(3, title="three appraisals")
    {'text': 3, 'title': 'three appraisals'}
    """
    return _present({"text": text, "color": color, "title": title})


def attention(
    ids: Iterable[str],
    *,
    color: str | None = None,
    label: str | None = None,
    initials: str | None = None,
    icon: str | Mapping[str, str] | None = None,
    face: bool | None = None,
) -> dict[str, Any]:
    """Someone's attention on nodes, for the canvas's `highlighted` (a list
    of these, most recent first): a ring and glow in `color` on each node,
    and a face above it saying who (`initials`, else the `label`'s first
    letter, or an `icon`), unless `face=False` (a person's own pointing,
    say). A node several look at shows the latest's ring and every face.

    >>> attention(["claim"], color="#2f8f8f", label="Assistant", icon="work")
    {'ids': ['claim'], 'color': '#2f8f8f', 'label': 'Assistant', 'icon': 'work'}
    """
    return _present(
        {
            "ids": [str(node) for node in ids],
            "color": color,
            "label": label,
            "initials": initials,
            "icon": icon,
            "face": face,
        },
    )


def _present(fields: Mapping[str, Any]) -> dict[str, Any]:
    """The fields that were given (None means not given)."""
    return {name: value for name, value in fields.items() if value is not None}


def _position(at: Point) -> dict[str, float]:
    if isinstance(at, Mapping):
        return {"x": at["x"], "y": at["y"]}
    x, y = at
    return {"x": x, "y": y}


def _color(color: Color | None) -> str | list[str] | None:
    """One color, or a pair an edge fades between, as the canvas takes it."""
    if color is None or isinstance(color, str):
        return color
    return list(color)


def edge_id(
    source: str,
    target: str,
    source_port: str | None = None,
    target_port: str | None = None,
) -> str:
    """An edge's id when it's given none, as the canvas makes it:
    "source:sourcePort->target:targetPort".

    >>> edge_id("rate", "payback", target_port="supports")
    'rate:out->payback:supports'
    """
    return f"{source}:{source_port or NODE_OUT}->{target}:{target_port or NODE_IN}"


# ------------------------------------------------------------------ graphs


class FlowGraph:
    """A graph for the canvas: nodes, edges, and callouts, against this
    class's vocabulary (the default kinds alone, here) and any given to the
    instance, merged over it.

    >>> graph = FlowGraph()
    >>> graph.add_card("a", title="A")
    'a'
    >>> graph.add_edge("a", "b")
    'a:out->b:in'
    >>> [problem["problem"] for problem in graph.check()]
    ['missing port']
    """

    # The vocabulary's kinds: a subclass declares its own, which are merged
    # over its parent's when the class is made (so reading it gives the whole).
    vocabulary: ClassVar[Vocabulary] = extend({}, {})

    def __init_subclass__(cls, **options: Any) -> None:
        super().__init_subclass__(**options)
        declared = cls.__dict__.get("vocabulary")
        parent = next(base for base in cls.__mro__[1:] if issubclass(base, FlowGraph))
        cls.vocabulary = extend(parent.vocabulary, declared)

    def __init__(self, *, vocabulary: Vocabulary | None = None) -> None:
        # The instance's own: the class's, with any given merged over it.
        self.vocabulary = extend(type(self).vocabulary, vocabulary)
        self._nodes: list[dict[str, Any]] = []
        self._edges: list[dict[str, Any]] = []
        self._callouts: list[dict[str, Any]] = []

    # -------------------------------------------------------------- reading

    @property
    def nodes(self) -> tuple[dict[str, Any], ...]:
        """The nodes, in the order added, as the canvas takes them."""
        return tuple(self._nodes)

    @property
    def edges(self) -> tuple[dict[str, Any], ...]:
        """The edges, in the order added, as the canvas takes them."""
        return tuple(self._edges)

    @property
    def callouts(self) -> tuple[dict[str, Any], ...]:
        """The callouts, in the order added, as the canvas takes them."""
        return tuple(self._callouts)

    def to_plotly_json(self) -> dict[str, Any]:
        """The graph as the canvas's ``graph`` prop takes it. Dash calls this
        when encoding, so a callback can return the graph itself."""
        return {
            "nodes": copy.deepcopy(self._nodes),
            "edges": copy.deepcopy(self._edges),
            "callouts": copy.deepcopy(self._callouts),
            "vocabulary": copy.deepcopy(self.vocabulary),
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> FlowGraph:
        """A graph of this class from the ``graph`` prop's shape: what a
        callback reads as State, to change and send back. Its vocabulary
        (and any preset it names) is merged over the class's.
        """
        named = value.get("preset")
        vocabulary = (
            extend(preset(named), value.get("vocabulary"))
            if named
            else (value.get("vocabulary"))
        )
        graph = cls(vocabulary=vocabulary)
        graph._nodes = copy.deepcopy(list(value.get("nodes") or []))
        graph._edges = copy.deepcopy(list(value.get("edges") or []))
        graph._callouts = copy.deepcopy(list(value.get("callouts") or []))
        return graph

    # ------------------------------------------------------------- building

    def add_card(
        self,
        id: str,
        *,
        kind: str | None = None,
        title: str | None = None,
        at: Point = (0, 0),
        inputs: Iterable[Mapping[str, Any]] = (),
        outputs: Iterable[Mapping[str, Any]] = (),
        note: str | None = None,
        description: str | None = None,
        title_lines: int | None = None,
        color: str | None = None,
        badge: Mapping[str, Any] | None = None,
        level: str | None = None,
        parent: str | None = None,
        width: float | None = None,
        data: Any = None,
        muted: bool | None = None,
        class_name: str | None = None,
        status: str | None = None,
        progress: float | None = None,
        marks: Iterable[str] = (),
        **extra: Any,
    ) -> str:
        """Add a card: a title row, then rows of inputs (ports on its left)
        and outputs (on its right), from :func:`row`. `at` is its top-left
        corner (relative to its `parent` container, if it has one). `muted`
        draws it faint; `class_name` is added to its element. `status` names
        one of the vocabulary's statuses, shown at its title row's right;
        `progress` (0 to 1) a line along its title row's foot; `marks` names
        the vocabulary's marks, shown as chips above it (a toggle mark it
        names, such as "pinned", is on: its button filled). `description` (what
        it's for) sits beneath its title, `note` after its rows; its title
        wraps to `title_lines` (else its kind's, else one). `extra` passes
        fields the canvas takes under its own names.
        """
        fields = {
            "inputs": [dict(item) for item in inputs] or None,
            "outputs": [dict(item) for item in outputs] or None,
            "note": note,
            "description": description,
            "titleLines": title_lines,
            "badge": dict(badge) if badge else None,
            "level": level,
            "width": width,
            "muted": muted,
            "className": class_name,
            "status": status,
            "progress": progress,
            "marks": list(marks) or None,
        }
        return self._add_node(
            "card", id, kind, title, at, color, parent, data, fields, extra
        )

    def add_glyph(
        self,
        id: str,
        *,
        kind: str | None = None,
        title: str | None = None,
        at: Point = (0, 0),
        value: str | float | None = None,
        image: str | None = None,
        label_position: str | None = None,
        color: str | None = None,
        stack: int | None = None,
        badge: Mapping[str, Any] | None = None,
        parent: str | None = None,
        data: Any = None,
        muted: bool | None = None,
        class_name: str | None = None,
        status: str | None = None,
        marks: Iterable[str] = (),
        description: str | None = None,
        **extra: Any,
    ) -> str:
        """Add a glyph: a small mark, or a picture (`image`), its title and
        `value` beside it ("below" or "right", `label_position`). `at` is its
        center. `stack` draws a few alike as layers. A `status` shows at its
        lower left; `marks` as chips above it (a toggle mark, on, filled at
        its lower right); `description` is its tooltip.
        """
        fields = {
            "description": description,
            "value": value,
            "image": image,
            "labelPosition": label_position,
            "stack": stack,
            "badge": dict(badge) if badge else None,
            "muted": muted,
            "className": class_name,
            "status": status,
            "marks": list(marks) or None,
        }
        return self._add_node(
            "glyph", id, kind, title, at, color, parent, data, fields, extra
        )

    def add_container(
        self,
        id: str,
        *,
        kind: str | None = None,
        title: str | None = None,
        at: Point = (0, 0),
        width: float | None = None,
        height: float | None = None,
        inputs: Iterable[Mapping[str, Any]] = (),
        outputs: Iterable[Mapping[str, Any]] = (),
        color: str | None = None,
        badge: Mapping[str, Any] | None = None,
        level: str | None = None,
        parent: str | None = None,
        data: Any = None,
        muted: bool | None = None,
        class_name: str | None = None,
        status: str | None = None,
        progress: float | None = None,
        marks: Iterable[str] = (),
        description: str | None = None,
        title_lines: int | None = None,
        port_spacing: str | None = None,
        **extra: Any,
    ) -> str:
        """Add a container: nodes naming it as their `parent` sit inside
        it, at positions relative to its top-left corner (`at`), below its
        header (:meth:`header_height`: its title row and its `description`,
        wrapped at its width). Its inputs and outputs are ports on its
        border, facing both ways, run down from the header or spread evenly
        along each side (`port_spacing`, "top" or "even"; else its kind's;
        :meth:`port_positions` says where). Muted, it mutes what's inside it
        too.
        """
        fields = {
            "description": description,
            "titleLines": title_lines,
            "portSpacing": port_spacing,
            "width": width,
            "height": height,
            "inputs": [dict(item) for item in inputs] or None,
            "outputs": [dict(item) for item in outputs] or None,
            "badge": dict(badge) if badge else None,
            "level": level,
            "muted": muted,
            "className": class_name,
            "status": status,
            "progress": progress,
            "marks": list(marks) or None,
        }
        return self._add_node(
            "container", id, kind, title, at, color, parent, data, fields, extra
        )

    def add_edge(
        self,
        source: str,
        target: str,
        *,
        source_port: str | None = None,
        target_port: str | None = None,
        kind: str | None = None,
        color: Color | None = None,
        label: str | None = None,
        id: str | None = None,
        data: Any = None,
        muted: bool | None = None,
        class_name: str | None = None,
        marks: Iterable[str] = (),
        **extra: Any,
    ) -> str:
        """Add an edge from `source` (its output `source_port`, or the node
        itself) to `target` (its input `target_port`, or the node itself).
        `color` is one color or a (from, to) pair to fade between. Without an
        `id`, it gets the one the canvas would give it (:func:`edge_id`).
        """
        edge_key = (
            id if id is not None else edge_id(source, target, source_port, target_port)
        )
        self._edges.append(
            _present(
                {
                    "id": edge_key,
                    "source": source,
                    "target": target,
                    "sourcePort": source_port,
                    "targetPort": target_port,
                    "kind": kind,
                    "color": _color(color),
                    "label": label,
                    "data": data,
                    "muted": muted,
                    "className": class_name,
                    "marks": list(marks) or None,
                    **extra,
                },
            ),
        )
        return edge_key

    def add_callout(
        self,
        id: str,
        text: str,
        *,
        on: str | tuple[str, str],
        kind: str | None = None,
        author: str | None = None,
        offset: Point | None = None,
        hidden: bool | None = None,
        **extra: Any,
    ) -> str:
        """Add a callout, a note on the canvas, `on` a node (its id), a port
        (a (node, port) pair), or an edge (its id: an id that names an edge
        added already is taken as the edge's).
        """
        self._callouts.append(
            _present(
                {
                    "id": id,
                    "text": text,
                    "anchor": self._anchor(on),
                    "kind": kind,
                    "author": author,
                    "offset": _position(offset) if offset is not None else None,
                    "hidden": hidden,
                    **extra,
                },
            ),
        )
        return id

    def _anchor(self, on: str | tuple[str, str]) -> dict[str, str]:
        if isinstance(on, tuple):
            node, port = on
            return {"node": node, "port": port}
        if any(edge.get("id") == on for edge in self._edges) and not any(
            node.get("id") == on for node in self._nodes
        ):
            return {"edge": on}
        return {"node": on}

    def _add_node(
        self,
        shape: str,
        id: str,
        kind: str | None,
        title: str | None,
        at: Point,
        color: str | None,
        parent: str | None,
        data: Any,
        fields: Mapping[str, Any],
        extra: Mapping[str, Any],
    ) -> str:
        node = {
            "id": id,
            "kind": kind,
            "position": _position(at),
            "title": title,
            "color": color,
            "parent": parent,
            "data": data,
            **fields,
            **extra,
        }
        # The kind says the shape; a kind of another shape is a mistake here
        # (the canvas would draw it as its kind says). With no kind, or one
        # the vocabulary doesn't have (check() reports that), the builder's
        # shape is written down.
        nodes = self.vocabulary["nodes"]
        named = kind is not None and kind != "default" and kind in nodes
        kind_shape = (nodes[kind] if named else nodes["default"]).get("shape", "card")
        if named and "shape" not in extra and kind_shape != shape:
            raise ValueError(
                f"node {id!r}: kind {kind!r} is a {kind_shape}; add it with "
                f"add_{kind_shape}(), or pass shape={shape!r} to override it",
            )
        if not named and kind_shape != shape:
            node["shape"] = shape
        self._nodes.append(_present(node))
        return id

    # -------------------------------------------------------------- sizing

    def node(self, id: str) -> dict[str, Any]:
        """The node with this id (the first, if several share it), as the
        canvas takes it; KeyError if there's none."""
        for node in self._nodes:
            if node.get("id") == id:
                return node
        raise KeyError(f"no node {id!r} in this graph")

    def node_size(
        self,
        id: str,
        *,
        level: str | None = None,
        ring: float | None = None,
    ) -> tuple[float, float]:
        """The node's (width, height) as the canvas draws it, at `level`
        (its own, else full): see :mod:`siftflo.geometry`. `ring` is the
        canvas's ring measure, if not its default."""
        return geometry.node_size(
            self.node(id), self.vocabulary, level=level, ring=ring
        )

    def header_height(self, id: str) -> float:
        """An expanded container's header, in px from its top (its title
        row and description, wrapped at its width): place its children
        below it. See :func:`siftflo.geometry.header_height`."""
        return geometry.header_height(self.node(id), self.vocabulary)

    def port_positions(
        self,
        id: str,
        *,
        level: str | None = None,
    ) -> dict[str, tuple[float, float]]:
        """Where each edge meets node `id`, as the canvas draws it at
        `level` (its own, else full): {port: (x, y)} from the node's
        top-left corner, for its rows' ports and its "in" and "out"; a
        card's rows level with each row, a container's border ports down
        its sides, a glyph's at its sides' middle. So an app can lay its
        nodes out level with what they're tied to. See
        :func:`siftflo.geometry.port_positions`."""
        return geometry.port_positions(self.node(id), self.vocabulary, level=level)

    def container_min_height(self, id: str) -> float:
        """The least an expanded container is drawn: its header, then its
        border ports down its busier side. Given less, it's drawn this tall
        (and :meth:`node_size` says so). See
        :func:`siftflo.geometry.container_min_height`."""
        return geometry.container_min_height(self.node(id), self.vocabulary)

    def node_text(self, id: str, *, level: str | None = None) -> dict[str, Any]:
        """The lines the node's title, description, and note are drawn in:
        see :func:`siftflo.geometry.node_text`."""
        return geometry.node_text(self.node(id), self.vocabulary, level=level)

    def label_box(
        self,
        id: str,
        *,
        level: str | None = None,
        ring: float | None = None,
    ) -> dict[str, float] | None:
        """The room a glyph's label takes outside it, from its center:
        see :func:`siftflo.geometry.label_box`."""
        return geometry.label_box(
            self.node(id), self.vocabulary, level=level, ring=ring
        )

    def legend(
        self,
        *,
        size: float = 16,
        color: str = "currentColor",
        in_use: bool = True,
        edge_measure: float | None = None,
        id_prefix: str = "sf-legend",
    ) -> list[dict[str, str]]:
        """The entries of a legend for this graph, for the app's own panel
        beside the canvas: ``{section, name, word, svg, src}`` for each node
        kind, edge kind, status, and mark in use (every one the vocabulary
        has, with ``in_use=False``), drawn as the canvas draws them, ``size``
        px tall, in ``color``. See :mod:`siftflo.legend`."""
        return legends.legend(
            {"nodes": self._nodes, "edges": self._edges},
            self.vocabulary,
            size=size,
            color=color,
            in_use=in_use,
            edge_measure=edge_measure,
            id_prefix=id_prefix,
        )

    def reflowed(
        self,
        levels: Mapping[str, str] | None = None,
        *,
        flow: str = "right",
        gap: float | None = None,
        ring: float | None = None,
    ) -> dict[str, dict[str, float]]:
        """The positions the canvas gives the nodes that move when
        containers are collapsed ({id: level}, over each node's own
        `level`), as {id: {x, y}}: see :mod:`siftflo.reflow`. `flow` and
        `gap` are the canvas's `reflow` and `reflowGap`."""
        return reflow.reflow(
            self._nodes,
            self.vocabulary,
            levels,
            flow=flow,
            gap=gap,
            ring=ring,
        )

    # ------------------------------------------------------------- checking

    def check(self) -> list[dict[str, Any]]:
        """What the canvas couldn't draw as given, as it reports it in its
        ``problems``, in its order and words: an edge to a missing node or
        port, a duplicate id, an unknown kind, a missing parent, a callout
        anchored to nothing. Empty when all is well.
        """
        return check_graph(self.to_plotly_json())


class WorkflowGraph(FlowGraph):
    """A graph in siftflo's workflow vocabulary: cards for tasks, tools,
    and models; glyphs for values and documents."""

    vocabulary = preset("workflow")


class ProvenanceGraph(FlowGraph):
    """A graph in siftflo's provenance vocabulary: glyphs for agents,
    records, and values; cards for activities, assessments, and claims;
    ports marking an argument's bearing by shape."""

    vocabulary = preset("provenance")


# ------------------------------------------------------------------ checks
#
# The canvas's checks (src/flow/graph.js and vocabulary.js), in Python: the
# same problems, in the same order and words. A browser test holds the two
# to the same answers.


def check_graph(graph: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The problems the canvas would report for a ``graph`` prop's value."""
    problems: list[dict[str, Any]] = []
    vocabulary = _resolve_vocabulary(
        graph.get("preset"),
        graph.get("vocabulary"),
        problems,
    )
    ports: dict[str, dict[str, set[str]]] = {}
    shapes: dict[str, str] = {}
    parents: list[tuple[str, str]] = []
    for node in graph.get("nodes") or []:
        if not node or node.get("id") is None:
            problems.append({"problem": "node without an id", "detail": "left out"})
            continue
        node_key = str(node["id"])
        if node_key in ports:
            problems.append(
                {
                    "problem": "duplicate node",
                    "node": node_key,
                    "detail": "a second node with this id was left out",
                },
            )
            continue
        spec = _kind_spec(
            vocabulary, "nodes", node.get("kind"), problems, node=node_key
        )
        shape = node.get("shape") or spec.get("shape") or "card"
        ports[node_key] = _ports_of(node, shape)
        shapes[node_key] = shape
        for port_row in [*(node.get("inputs") or []), *(node.get("outputs") or [])]:
            _kind_spec(
                vocabulary,
                "ports",
                port_row.get("kind"),
                problems,
                node=node_key,
                port=port_row.get("id"),
            )
        if node.get("status") is not None:
            _kind_spec(vocabulary, "statuses", node["status"], problems, node=node_key)
        _check_marks(vocabulary, node.get("marks"), problems, node=node_key)
        _check_node_choices(node, problems, node_key)
        if node.get("parent") is not None:
            parents.append((node_key, str(node["parent"])))
    for node_key, parent in parents:
        if shapes.get(parent) != "container":
            problems.append(
                {
                    "problem": "missing parent",
                    "node": node_key,
                    "parent": parent,
                    "detail": f'no container "{parent}"; drawn on its own',
                },
            )

    edge_keys: set[str] = set()
    for edge in graph.get("edges") or []:
        if not edge:
            continue
        source, target = str(edge.get("source")), str(edge.get("target"))
        source_port = edge.get("sourcePort") or NODE_OUT
        target_port = edge.get("targetPort") or NODE_IN
        edge_key = str(
            edge["id"]
            if edge.get("id") is not None
            else edge_id(source, target, source_port, target_port)
        )
        missing = _missing_end(ports, source, source_port, target, target_port)
        if missing:
            problems.append({"problem": "missing port", "edge": edge_key, **missing})
            continue
        if edge_key in edge_keys:
            problems.append(
                {
                    "problem": "duplicate edge",
                    "edge": edge_key,
                    "detail": "a second edge with this id was left out",
                },
            )
            continue
        edge_keys.add(edge_key)
        _kind_spec(vocabulary, "edges", edge.get("kind"), problems, edge=edge_key)
        _check_marks(vocabulary, edge.get("marks"), problems, edge=edge_key)

    seen: set[str] = set()
    for callout in graph.get("callouts") or []:
        callout_key = (
            str(callout["id"]) if callout and callout.get("id") is not None else None
        )
        if callout_key is None or callout_key in seen:
            problems.append(
                {
                    "problem": (
                        "callout without an id"
                        if callout_key is None
                        else "duplicate callout"
                    ),
                    "callout": callout_key,
                    "detail": "left out",
                },
            )
            continue
        anchor = callout.get("anchor") or {}
        anchored = (
            anchor.get("node") is not None and str(anchor["node"]) in ports
        ) or (anchor.get("edge") is not None and str(anchor["edge"]) in edge_keys)
        if not anchored:
            problems.append(
                {
                    "problem": "callout without an anchor",
                    "callout": callout_key,
                    "detail": "its anchor names no node or edge drawn; left out",
                },
            )
            continue
        seen.add(callout_key)
        _kind_spec(
            vocabulary,
            "callouts",
            callout.get("kind"),
            problems,
            callout=callout_key,
        )
    return problems


def _resolve_vocabulary(
    preset_name: str | None,
    overrides: Vocabulary | None,
    problems: list[dict[str, Any]],
) -> Vocabulary:
    """As the canvas resolves it: the named preset (or workflow's, reporting
    an unknown name) under the given vocabulary; with no preset named, the
    given vocabulary alone. Either way, a kind's field outside its choices
    is reported."""
    if preset_name is None:
        vocabulary = extend({}, overrides)
        _check_choices(vocabulary, problems)
        return vocabulary
    try:
        base = preset(preset_name)
    except KeyError:
        problems.append(
            {
                "problem": "unknown preset",
                "preset": preset_name,
                "detail": f'no preset named "{preset_name}"; drew with "workflow"',
            },
        )
        base = preset("workflow")
    vocabulary = extend(base, overrides)
    _check_choices(vocabulary, problems)
    return vocabulary


# The fields whose values are one of a few names, by section, as the canvas
# checks them (vocabulary.js's CHOICES): a value outside them is reported
# once, for its kind, and drawn as if unset.
CHOICES: dict[str, dict[str, tuple[Any, ...]]] = {
    "nodes": {
        "size": tuple(geometry.GEOMETRY["glyph"]["sizes"]),
        "portSpacing": ("top", "even"),
    },
    "edges": {
        "labels": ("always", "hover", "off"),
        "outline": (True, False),
    },
}


def _is_choice(value: Any, choices: tuple[Any, ...]) -> bool:
    # True and False only as themselves: 1 == True in Python, but the
    # canvas (JavaScript's includes) takes neither 1 nor "true" for true.
    return any(
        (value is choice) if isinstance(choice, bool) else (value == choice)
        for choice in choices
    )


def _choice_word(choice: Any) -> str:
    # As the canvas writes it: true and false in JavaScript's words.
    if isinstance(choice, bool):
        return "true" if choice else "false"
    return str(choice)


def _check_choices(vocabulary: Vocabulary, problems: list[dict[str, Any]]) -> None:
    for section, fields in CHOICES.items():
        for kind, spec in vocabulary[section].items():
            for field, choices in fields.items():
                value = spec.get(field)
                if value is None or _is_choice(value, choices):
                    continue
                words = ", ".join(_choice_word(choice) for choice in choices)
                problems.append(
                    {
                        "problem": "unknown choice",
                        "section": section,
                        "kind": kind,
                        "field": field,
                        "value": value,
                        "detail": (
                            f'{section} kind "{kind}": {field} is one of '
                            f'{words}, not "{value}"; drawn as if unset'
                        ),
                    },
                )


def _kind_spec(
    vocabulary: Vocabulary,
    section: str,
    kind: str | None,
    problems: list[dict[str, Any]],
    **where: Any,
) -> dict[str, Any]:
    # Where it was found, as the canvas reports it (JSON drops what's unset).
    where = {name: value for name, value in where.items() if value is not None}
    kinds = vocabulary[section]
    if kind is None or kind == "default":
        return kinds["default"]
    if kind not in kinds:
        problems.append(
            {
                "problem": "unknown kind",
                "section": section,
                "kind": kind,
                **where,
                "detail": f'no {section} kind named "{kind}"; drew the default',
            },
        )
        return kinds["default"]
    return kinds[kind]


# A node's own fields that take one of a few names (a kind's are checked
# with the vocabulary, CHOICES): reported for the node, drawn as if unset.
NODE_CHOICES: dict[str, tuple[str, ...]] = {"portSpacing": ("top", "even")}


def _check_node_choices(
    node: Mapping[str, Any],
    problems: list[dict[str, Any]],
    node_key: str,
) -> None:
    for field, choices in NODE_CHOICES.items():
        value = node.get(field)
        if value is None or value in choices:
            continue
        problems.append(
            {
                "problem": "unknown choice",
                "node": node_key,
                "field": field,
                "value": value,
                "detail": (
                    f'{field} is one of {", ".join(choices)}, not "{value}"; '
                    "drawn as if unset"
                ),
            },
        )


def _check_marks(
    vocabulary: Vocabulary,
    marks: Iterable[str] | None,
    problems: list[dict[str, Any]],
    **where: Any,
) -> None:
    """An unknown mark, reported as the canvas reports it (and leaves it
    out)."""
    known = vocabulary["marks"]
    for name in marks or []:
        if name in known and name != "default":
            continue
        problems.append(
            {
                "problem": "unknown kind",
                "section": "marks",
                "kind": name,
                **where,
                "detail": f'no marks kind named "{name}"; left out',
            },
        )


def _ports_of(node: Mapping[str, Any], shape: str) -> dict[str, set[str]]:
    """A node's ports: ids edges may arrive at (target) and leave from
    (source). A container's border ports face both ways."""
    inputs = [port_row.get("id") for port_row in node.get("inputs") or []]
    outputs = [port_row.get("id") for port_row in node.get("outputs") or []]
    if shape == "container":
        return {
            "target": {NODE_IN, *inputs, *outputs},
            "source": {NODE_OUT, *outputs, *inputs},
        }
    return {"target": {NODE_IN, *inputs}, "source": {NODE_OUT, *outputs}}


def _missing_end(
    ports: Mapping[str, Mapping[str, set[str]]],
    source: str,
    source_port: str,
    target: str,
    target_port: str,
) -> dict[str, Any] | None:
    for end, node, port, side in (
        ("source", source, source_port, "source"),
        ("target", target, target_port, "target"),
    ):
        found = ports.get(node)
        if found is None:
            return {
                "end": end,
                "node": node,
                "port": port,
                "detail": f'no node "{node}"; the edge was left out',
            }
        if port not in found[side]:
            role = "an output" if side == "source" else "an input"
            return {
                "end": end,
                "node": node,
                "port": port,
                "detail": (
                    f'node "{node}" has no port "{port}" as {role}; '
                    "the edge was left out"
                ),
            }
    return None

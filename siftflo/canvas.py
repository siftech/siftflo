"""The public ``Flow``: Dash's generated component class, taking the graph
first, as Dash's own components take their children.

    Flow(graph, id="flow", style={"height": 500})

The generated class is made by the build (``poetry run poe build``), so the
subclass is made from it when siftflo is imported (see ``siftflo/__init__``),
and this module imports without a build.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def graph_prop(graph: Any) -> dict[str, Any]:
    """The ``graph`` prop's value from a FlowGraph (anything with
    ``to_plotly_json``) or a dict of its shape.

    >>> graph_prop({"nodes": []})
    {'nodes': []}
    """
    if hasattr(graph, "to_plotly_json"):
        return graph.to_plotly_json()
    if isinstance(graph, Mapping):
        return dict(graph)
    raise TypeError(
        "Flow's graph is a FlowGraph (or a dict with nodes, edges, callouts, "
        f"and vocabulary), not {type(graph).__name__}",
    )


def public_flow(generated: type) -> type:
    """The public Flow class, over Dash's generated one."""

    class Flow(generated):
        """A flow canvas showing `graph`: a FlowGraph (or a dict of its
        shape: nodes, edges, callouts, vocabulary). The other props are the
        canvas's: `id`, `labels`, `measures`, `colorMode`, `levelZoom`,
        `calloutMode`, `style`, and the rest (see the component's own
        docstring, below); the events are props callbacks read.
        """

        # Dash records each component class's children props by its name;
        # this one, like the generated class, has none.
        _children_props: list[str] = []

        def __init__(self, graph: Any = None, **props: Any) -> None:
            if graph is not None:
                props["graph"] = graph_prop(graph)
            super().__init__(**props)

    Flow.__module__ = "siftflo"
    Flow.__doc__ = f"{Flow.__doc__}\n{generated.__doc__ or ''}"
    return Flow

"""Build interactive Plotly views of simple graphs."""

from html import escape
from itertools import pairwise
from math import isqrt

import networkx as nx
import plotly.graph_objects as go
from scipy.spatial.distance import pdist

from .construction import edge_order, vertex_order

LAYOUTS = ("Spring", "Circular", "Kamada–Kawai", "Spectral")
SPECTRAL_POSITION_TOLERANCE = 1e-8


def _positions(graph: nx.Graph, layout: str):
    if len(graph) <= 1:
        return dict.fromkeys(graph, (0.0, 0.0))
    if layout == "Spring":
        return nx.spring_layout(graph, seed=42)
    if layout == "Circular":
        return nx.circular_layout(graph)

    place = nx.kamada_kawai_layout if layout == "Kamada–Kawai" else nx.spectral_layout
    components = sorted(sorted(part) for part in nx.connected_components(graph))
    if len(components) == 1:
        return place(graph)

    # Lay out components independently so isolates and disconnected pieces stay visible.
    columns = 1 + isqrt(len(components) - 1)
    positions = {}
    for i, component in enumerate(components):
        local = place(graph.subgraph(component))
        positions.update(
            (v, (3 * (i % columns) + x, -3 * (i // columns) + y))
            for v, (x, y) in local.items()
        )
    return nx.rescale_layout_dict(positions)


def graph_figure(
    graph: nx.Graph,
    layout: str = "Spring",
    *,
    show_labels: bool = True,
    path: list[str] | None = None,
) -> go.Figure:
    """Plot the graph with degree hover labels and optional path highlighting."""
    if layout not in LAYOUTS:
        raise ValueError(f"Unknown layout: {layout!r}.")
    vertices = vertex_order(graph)
    edges = edge_order(graph.edges())
    ordered_graph = nx.Graph()
    ordered_graph.add_nodes_from(vertices)
    ordered_graph.add_edges_from(edges)
    positions = _positions(ordered_graph, layout)
    if layout == "Spectral" and len(vertices) > 1:
        distances = pdist([positions[v] for v in vertices])
        if (distances <= SPECTRAL_POSITION_TOLERANCE).any():
            positions = nx.circular_layout(ordered_graph)

    def lines(pairs: list[tuple[str, str]], color: str, width: float) -> go.Scatter:
        x, y = [], []
        for u, v in pairs:
            x.extend((positions[u][0], positions[v][0], None))
            y.extend((positions[u][1], positions[v][1], None))
        return go.Scatter(
            x=x,
            y=y,
            mode="lines",
            line={"color": color, "width": width},
            hoverinfo="skip",
        )

    figure = go.Figure()
    if vertices:
        figure.add_trace(lines(edges, "rgba(100,116,139,0.55)", 1.3))
        if path and len(path) > 1:
            figure.add_trace(lines(list(pairwise(path)), "#ea580c", 4))
        selected = set(path or ())
        labels = [escape(v) for v in vertices]
        figure.add_trace(
            go.Scatter(
                x=[positions[v][0] for v in vertices],
                y=[positions[v][1] for v in vertices],
                mode="markers+text" if show_labels else "markers",
                text=labels,
                textposition="top center",
                hovertext=labels,
                customdata=[graph.degree(v) for v in vertices],
                hovertemplate="%{hovertext}<br>Degree %{customdata}<extra></extra>",
                marker={
                    "size": 12 if len(vertices) <= 50 else 8,
                    "color": [
                        "#ea580c" if v in selected else "#0e7490" for v in vertices
                    ],
                    "line": {"color": "#ffffff", "width": 1},
                },
            )
        )
    else:
        figure.add_annotation(
            text="This graph has no vertices.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
        )

    figure.update_layout(
        height=460,
        margin={"l": 12, "r": 12, "t": 18, "b": 12},
        showlegend=False,
        dragmode="pan",
        hovermode="closest",
        uirevision=str(hash((layout, tuple(vertices), tuple(edges)))),
        xaxis={"visible": False, "range": [-1.2, 1.2]},
        yaxis={
            "visible": False,
            "range": [-1.2, 1.2],
            "scaleanchor": "x",
            "scaleratio": 1,
        },
    )
    return figure

"""Structural properties, shortest paths, and matrices."""

from dataclasses import dataclass

import networkx as nx
import numpy as np
from numpy.typing import NDArray

from .construction import edge_order, vertex_order


@dataclass(frozen=True, slots=True)
class GraphAnalysis:
    """Structural metrics and ordered vertex and edge collections."""

    vertex_count: int
    edge_count: int
    density: float | None
    minimum_degree: int | None
    maximum_degree: int | None
    average_degree: float | None
    degree_sequence: list[int]
    components: list[list[str]]
    connected: bool | None
    bridges: list[tuple[str, str]]
    articulation_points: list[str]
    diameter: int | None
    radius: int | None
    center: list[str] | None
    bipartite: bool
    planar: bool
    acyclic: bool
    tree: bool
    eulerian_circuit: bool
    eulerian_path: bool
    triangles: int
    average_clustering: float | None


@dataclass(frozen=True, slots=True)
class ShortestPath:
    """A selected pair and its path, with absent path and length if unreachable."""

    source: str
    target: str
    path: list[str] | None
    length: int | None


def analyze_graph(graph: nx.Graph) -> GraphAnalysis:
    """Analyze a simple graph, representing undefined quantities with None."""
    n = graph.number_of_nodes()
    m = graph.number_of_edges()
    degrees = sorted((degree for _, degree in graph.degree()), reverse=True)
    components = sorted(sorted(part) for part in nx.connected_components(graph))
    connected = len(components) == 1 if n else None
    acyclic = nx.is_forest(graph) if n else True

    diameter = radius = center = None
    if connected:
        eccentricities = nx.eccentricity(graph)
        diameter = nx.diameter(graph, e=eccentricities)
        radius = nx.radius(graph, e=eccentricities)
        center = sorted(nx.center(graph, e=eccentricities))

    if m:
        active = graph.subgraph(v for v, degree in graph.degree() if degree)
        eulerian_circuit = nx.is_eulerian(active)
        eulerian_path = nx.has_eulerian_path(active)
    else:
        eulerian_circuit = eulerian_path = bool(n)

    return GraphAnalysis(
        vertex_count=n,
        edge_count=m,
        density=nx.density(graph) if n >= 2 else None,
        minimum_degree=degrees[-1] if n else None,
        maximum_degree=degrees[0] if n else None,
        average_degree=sum(degrees) / n if n else None,
        degree_sequence=degrees,
        components=components,
        connected=connected,
        bridges=edge_order(nx.bridges(graph)),
        articulation_points=sorted(nx.articulation_points(graph)),
        diameter=diameter,
        radius=radius,
        center=center,
        bipartite=nx.is_bipartite(graph),
        planar=nx.check_planarity(graph)[0],
        acyclic=acyclic,
        tree=bool(connected and acyclic),
        eulerian_circuit=eulerian_circuit,
        eulerian_path=eulerian_path,
        triangles=sum(nx.triangles(graph).values()) // 3,
        average_clustering=nx.average_clustering(graph) if n else None,
    )


def shortest_path(graph: nx.Graph, source: str, target: str) -> ShortestPath:
    """Find a shortest path, or raise ValueError for an unknown endpoint."""
    for role, vertex in (("Source", source), ("Target", target)):
        if vertex not in graph:
            raise ValueError(f"{role} vertex {vertex!r} is not in the graph.")
    try:
        path = nx.shortest_path(graph, source=source, target=target)
    except nx.NetworkXNoPath:
        return ShortestPath(source, target, None, None)
    return ShortestPath(source, target, path, len(path) - 1)


def graph_matrices(
    graph: nx.Graph,
) -> tuple[list[str], NDArray[np.int64], NDArray[np.int64]]:
    """Return the vertex order, adjacency matrix, and combinatorial Laplacian."""
    vertices = vertex_order(graph)
    adjacency = nx.to_numpy_array(graph, nodelist=vertices, dtype=np.int64, weight=None)
    laplacian = np.diag(adjacency.sum(axis=1)) - adjacency
    return vertices, adjacency, laplacian

"""Construct bounded, simple graphs with string vertex IDs."""

from collections.abc import Iterable
from math import comb, isfinite

import networkx as nx
import numpy as np

MAX_VERTICES = 200
MAX_EDGES = 5_000
MAX_INPUT_CHARS = 100_000
MAX_SEED = 2**32 - 1

GENERATORS = (
    "Petersen",
    "Path",
    "Cycle",
    "Complete",
    "Star",
    "Complete bipartite",
    "Erdős–Rényi",
)


def _check_size(vertices: int, edges: int) -> None:
    if vertices > MAX_VERTICES:
        raise ValueError(f"Graphs can have at most {MAX_VERTICES} vertices.")
    if edges > MAX_EDGES:
        raise ValueError(f"Graphs can have at most {MAX_EDGES:,} unique edges.")


def vertex_order(graph: nx.Graph) -> list[str]:
    """Return vertex IDs in lexicographic order."""
    return sorted(graph)


def edge_order(edges: Iterable[tuple[str, str]]) -> list[tuple[str, str]]:
    """Sort undirected edges by their lexicographically ordered endpoints."""
    return sorted((u, v) if u <= v else (v, u) for u, v in edges)


def parse_graph(edge_list: str, vertices: str = "") -> nx.Graph:
    """Parse one undirected edge per line and optional whitespace-separated IDs."""
    if len(edge_list) + len(vertices) > MAX_INPUT_CHARS:
        raise ValueError(f"Manual input is limited to {MAX_INPUT_CHARS:,} characters.")
    nodes = set(vertices.split())
    edges: set[tuple[str, str]] = set()
    _check_size(len(nodes), len(edges))
    for line_number, line in enumerate(edge_list.splitlines(), start=1):
        parts = line.split()
        if not parts:
            continue
        if len(parts) != 2:
            raise ValueError(
                f"Line {line_number}: enter exactly two whitespace-separated vertex IDs."
            )
        u, v = parts
        if u == v:
            raise ValueError(
                f"Line {line_number}: self-loop at {u!r}. Use two different vertex IDs."
            )
        nodes.update((u, v))
        edges.add((u, v) if u < v else (v, u))
        _check_size(len(nodes), len(edges))

    graph = nx.Graph()
    graph.add_nodes_from(sorted(nodes))
    graph.add_edges_from(sorted(edges))
    return graph


def _check_integer(name: str, value: int, minimum: int, maximum: int) -> None:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer from {minimum} to {maximum:,}.")


def generate_graph(
    kind: str,
    *,
    n: int = 10,
    left: int = 3,
    right: int = 4,
    p: float = 0.25,
    seed: int = 42,
) -> nx.Graph:
    """Generate a graph after checking its parameters and size.

    For Star, n is the number of leaves. For Complete bipartite, left and
    right are the partition sizes. Both generators allow zero-size parts.
    """
    match kind:
        case "Petersen":
            graph = nx.petersen_graph()
        case "Path" | "Cycle" | "Complete" | "Star" | "Erdős–Rényi":
            minimum = 3 if kind == "Cycle" else 0
            maximum = MAX_VERTICES - 1 if kind == "Star" else MAX_VERTICES
            _check_integer(
                "Leaves" if kind == "Star" else "Vertices", n, minimum, maximum
            )
            match kind:
                case "Path":
                    graph = nx.path_graph(n)
                case "Cycle":
                    graph = nx.cycle_graph(n)
                case "Complete":
                    _check_size(n, comb(n, 2))
                    graph = nx.complete_graph(n)
                case "Star":
                    graph = nx.star_graph(n)
                case "Erdős–Rényi":
                    if (
                        not isinstance(p, (int, float))
                        or isinstance(p, bool)
                        or not isfinite(p)
                        or not 0 <= p <= 1
                    ):
                        raise ValueError("Edge probability must be between 0 and 1.")
                    _check_integer("Seed", seed, 0, MAX_SEED)
                    # G(n,p) conditioned on its binomial edge count is uniform G(n,m).
                    m = int(np.random.default_rng(seed).binomial(comb(n, 2), p))
                    _check_size(n, m)
                    graph = nx.gnm_random_graph(n, m, seed=seed)
        case "Complete bipartite":
            _check_integer("Left partition size", left, 0, MAX_VERTICES)
            _check_integer("Right partition size", right, 0, MAX_VERTICES)
            _check_size(left + right, left * right)
            graph = nx.complete_bipartite_graph(left, right)
        case _:
            raise ValueError(f"Unknown graph generator: {kind!r}.")
    return nx.relabel_nodes(graph, str)

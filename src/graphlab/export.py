"""Serialize a deterministic, strict JSON graph report."""

import json
from dataclasses import asdict

import networkx as nx

from .analysis import GraphAnalysis, ShortestPath
from .construction import edge_order, vertex_order


def export_report(
    graph: nx.Graph, analysis: GraphAnalysis, selection: ShortestPath | None = None
) -> str:
    """Export the graph, structural analysis, and optional shortest-path result."""
    report = {
        "graph": {"vertices": vertex_order(graph), "edges": edge_order(graph.edges())},
        "properties": asdict(analysis),
    }
    if selection is not None:
        report["shortest_path"] = asdict(selection)
    return json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"

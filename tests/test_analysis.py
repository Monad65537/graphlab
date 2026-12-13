import numpy as np
import pytest

from graphlab.analysis import ShortestPath, analyze_graph, graph_matrices, shortest_path
from graphlab.construction import generate_graph, parse_graph


def test_empty_graph():
    graph = parse_graph("")
    result = analyze_graph(graph)
    assert (result.vertex_count, result.edge_count, result.triangles) == (0, 0, 0)
    assert result.components == result.degree_sequence == []
    assert result.connected is result.density is None
    assert (
        result.minimum_degree is result.maximum_degree is result.average_degree is None
    )
    assert (
        result.diameter
        is result.radius
        is result.center
        is result.average_clustering
        is None
    )
    assert result.bipartite and result.planar and result.acyclic
    assert not (result.tree or result.eulerian_circuit or result.eulerian_path)
    order, adjacency, laplacian = graph_matrices(graph)
    assert order == []
    assert adjacency.shape == laplacian.shape == (0, 0)


def test_singleton():
    graph = parse_graph("", "here")
    result = analyze_graph(graph)
    assert (result.diameter, result.radius, result.center) == (0, 0, ["here"])
    assert result.connected and result.tree
    assert result.eulerian_circuit and result.eulerian_path
    assert result.components == [["here"]]
    assert result.degree_sequence == [0]
    assert result.density is None
    assert result.minimum_degree == result.maximum_degree == result.average_degree == 0
    assert result.average_clustering == 0
    assert shortest_path(graph, "here", "here") == ShortestPath(
        "here", "here", ["here"], 0
    )


def test_path_bridges_articulation_and_distances():
    graph = generate_graph("Path", n=4)
    result = analyze_graph(graph)
    assert result.density == 0.5
    assert result.degree_sequence == [2, 2, 1, 1]
    assert (result.minimum_degree, result.maximum_degree, result.average_degree) == (
        1,
        2,
        1.5,
    )
    assert (result.diameter, result.radius, result.center) == (3, 2, ["1", "2"])
    assert result.bridges == [("0", "1"), ("1", "2"), ("2", "3")]
    assert result.articulation_points == ["1", "2"]
    assert result.connected and result.tree and result.acyclic
    assert result.eulerian_path and not result.eulerian_circuit
    assert shortest_path(graph, "3", "0") == ShortestPath(
        "3", "0", ["3", "2", "1", "0"], 3
    )


def test_cycle():
    result = analyze_graph(generate_graph("Cycle", n=4))
    assert (
        result.bipartite
        and result.planar
        and result.eulerian_circuit
        and result.eulerian_path
    )
    assert not result.acyclic and not result.tree
    assert result.bridges == result.articulation_points == []
    assert (result.diameter, result.radius) == (2, 2)
    assert result.triangles == 0


def test_complete_graph():
    result = analyze_graph(generate_graph("Complete", n=5))
    assert result.edge_count == 10 and result.density == 1
    assert result.triangles == 10 and result.average_clustering == 1
    assert not result.planar and not result.bipartite
    assert result.diameter == result.radius == 1
    assert result.eulerian_circuit and result.eulerian_path


def test_complete_bipartite_graph():
    result = analyze_graph(generate_graph("Complete bipartite", left=3, right=3))
    assert result.edge_count == 9 and result.triangles == 0
    assert result.bipartite and not result.planar
    assert result.degree_sequence == [3] * 6
    assert not (result.eulerian_path or result.eulerian_circuit)


def test_petersen_graph():
    result = analyze_graph(generate_graph("Petersen"))
    assert (result.vertex_count, result.edge_count) == (10, 15)
    assert result.degree_sequence == [3] * 10
    assert result.diameter == result.radius == 2
    assert result.center == list(map(str, range(10)))
    assert result.triangles == 0 and result.average_clustering == 0
    assert result.connected and not result.planar and not result.bipartite
    assert result.bridges == result.articulation_points == []


def test_disconnected_with_isolate_and_eulerian_component():
    graph = parse_graph("a b\nb c\nc a", "x")
    result = analyze_graph(graph)
    assert result.components == [["a", "b", "c"], ["x"]]
    assert result.connected is False
    assert result.diameter is result.radius is result.center is None
    assert result.eulerian_path and result.eulerian_circuit
    assert result.triangles == 1 and result.average_clustering == 0.75
    assert shortest_path(graph, "a", "x") == ShortestPath("a", "x", None, None)


def test_eulerian_properties_for_disconnected_active_and_edgeless_graphs():
    disconnected = analyze_graph(parse_graph("a b\nb c\nc a\nx y\ny z\nz x"))
    assert not (disconnected.eulerian_path or disconnected.eulerian_circuit)
    edgeless = analyze_graph(parse_graph("", "a b"))
    assert not edgeless.connected
    assert edgeless.eulerian_circuit and edgeless.eulerian_path


@pytest.mark.parametrize(
    ("source", "target", "role"), [("x", "a", "Source"), ("a", "x", "Target")]
)
def test_shortest_path_rejects_unknown_vertex(source, target, role):
    with pytest.raises(ValueError, match=rf"{role} vertex 'x' is not in the graph"):
        shortest_path(parse_graph("", "a"), source, target)


def test_graph_matrices_have_consistent_vertex_order_and_values():
    order, adjacency, laplacian = graph_matrices(parse_graph("c a\na b", "d"))
    assert order == ["a", "b", "c", "d"]
    np.testing.assert_array_equal(
        adjacency, [[0, 1, 1, 0], [1, 0, 0, 0], [1, 0, 0, 0], [0, 0, 0, 0]]
    )
    np.testing.assert_array_equal(
        laplacian, [[2, -1, -1, 0], [-1, 1, 0, 0], [-1, 0, 1, 0], [0, 0, 0, 0]]
    )
    np.testing.assert_array_equal(laplacian.sum(axis=1), [0, 0, 0, 0])

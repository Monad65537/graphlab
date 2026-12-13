from itertools import combinations

import pytest

from graphlab.construction import MAX_INPUT_CHARS, generate_graph, parse_graph


def test_parse_edges_duplicates_and_isolates():
    graph = parse_graph("\nB A\nA B\nA\tC\n", "X\nY X C")
    assert list(graph) == ["A", "B", "C", "X", "Y"]
    assert list(graph.edges()) == [("A", "B"), ("A", "C")]
    assert graph.degree("X") == graph.degree("Y") == 0


@pytest.mark.parametrize("line", ["A", "A B C", "# not a comment"])
def test_malformed_line_reports_its_number(line):
    with pytest.raises(ValueError, match="Line 3.*exactly two"):
        parse_graph(f"X Y\n\n{line}")


def test_self_loop_reports_vertex():
    with pytest.raises(ValueError, match="Line 1.*self-loop at 'a'"):
        parse_graph("a a")


def test_manual_resource_limits():
    assert len(parse_graph("", " ".join(map(str, range(200))))) == 200
    with pytest.raises(ValueError, match="200 vertices"):
        parse_graph("", " ".join(map(str, range(201))))
    with pytest.raises(ValueError, match="100,000 characters"):
        parse_graph(" " * MAX_INPUT_CHARS, "x")
    edges = [f"{a} {b}" for a, b in combinations(range(101), 2)]
    assert parse_graph("\n".join(edges[:5000])).number_of_edges() == 5000
    with pytest.raises(ValueError, match="5,000 unique edges"):
        parse_graph("\n".join(edges[:5001]))


@pytest.mark.parametrize(
    ("kind", "parameters", "vertices", "edges"),
    [
        ("Path", {"n": 0}, 0, 0),
        ("Cycle", {"n": 3}, 3, 3),
        ("Complete", {"n": 100}, 100, 4950),
        ("Star", {"n": 0}, 1, 0),
        ("Star", {"n": 199}, 200, 199),
        ("Complete bipartite", {"left": 50, "right": 100}, 150, 5000),
        ("Complete bipartite", {"left": 0, "right": 3}, 3, 0),
        ("Petersen", {}, 10, 15),
        ("Erdős–Rényi", {"n": 200, "p": 0}, 200, 0),
        ("Erdős–Rényi", {"n": 3, "p": 1}, 3, 3),
    ],
)
def test_generators(kind, parameters, vertices, edges):
    graph = generate_graph(kind, **parameters)
    assert len(graph) == vertices
    assert graph.number_of_edges() == edges
    assert not graph.is_directed()
    assert all(isinstance(v, str) for v in graph)
    assert all(u != v for u, v in graph.edges())


@pytest.mark.parametrize(
    ("kind", "parameters", "message"),
    [
        ("unknown", {}, "Unknown graph generator"),
        ("Path", {"n": -1}, "integer"),
        ("Path", {"n": True}, "integer"),
        ("Path", {"n": 201}, "200"),
        ("Cycle", {"n": 2}, "integer from 3"),
        ("Complete", {"n": 101}, "5,000"),
        ("Star", {"n": 200}, "199"),
        ("Complete bipartite", {"left": -1}, "Left partition"),
        ("Complete bipartite", {"left": 110, "right": 91}, "200 vertices"),
        ("Complete bipartite", {"left": 51, "right": 100}, "5,000"),
        ("Erdős–Rényi", {"p": float("nan")}, "probability"),
        ("Erdős–Rényi", {"p": 1.1}, "probability"),
        ("Erdős–Rényi", {"seed": -1}, "Seed"),
        ("Erdős–Rényi", {"n": 200, "p": 1}, "5,000"),
    ],
)
def test_generator_validation(kind, parameters, message):
    with pytest.raises(ValueError, match=message):
        generate_graph(kind, **parameters)


def test_random_graph_is_reproducible():
    first = generate_graph("Erdős–Rényi", n=200, p=0.1, seed=123)
    same = generate_graph("Erdős–Rényi", n=200, p=0.1, seed=123)
    different = generate_graph("Erdős–Rényi", n=200, p=0.1, seed=321)
    assert list(first.edges()) == list(same.edges())
    assert set(first.edges()) != set(different.edges())
    assert len(first) == 200
    assert 0 < first.number_of_edges() <= 5000

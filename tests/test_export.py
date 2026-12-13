import json
from dataclasses import replace

import pytest

from graphlab.analysis import analyze_graph, shortest_path
from graphlab.construction import parse_graph
from graphlab.export import export_report


def test_export_order_and_unreachable_selection():
    first = parse_graph("é b\na b", "x")
    second = parse_graph("b a\nb é", "x")
    result = export_report(first, analyze_graph(first), shortest_path(first, "a", "x"))
    assert result == export_report(
        second, analyze_graph(second), shortest_path(second, "a", "x")
    )
    data = json.loads(result)
    assert data["graph"] == {
        "vertices": ["a", "b", "x", "é"],
        "edges": [["a", "b"], ["b", "é"]],
    }
    assert data["properties"]["components"] == [["a", "b", "é"], ["x"]]
    assert data["properties"]["bridges"] == [["a", "b"], ["b", "é"]]
    assert data["properties"]["articulation_points"] == ["b"]
    assert data["properties"]["diameter"] is None
    assert data["shortest_path"] == {
        "source": "a",
        "target": "x",
        "path": None,
        "length": None,
    }


def test_empty_export_and_absent_selection():
    graph = parse_graph("")
    report = json.loads(export_report(graph, analyze_graph(graph)))
    assert report["graph"] == {"vertices": [], "edges": []}
    assert report["properties"]["density"] is None
    assert "shortest_path" not in report


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_export_rejects_non_finite_numbers(value):
    graph = parse_graph("a b")
    invalid_analysis = replace(analyze_graph(graph), density=value)
    with pytest.raises(ValueError, match="Out of range float values"):
        export_report(graph, invalid_analysis)

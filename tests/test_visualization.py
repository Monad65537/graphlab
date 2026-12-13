import math

import pytest
from scipy.spatial.distance import pdist

from graphlab.construction import parse_graph
from graphlab.visualization import LAYOUTS, SPECTRAL_POSITION_TOLERANCE, graph_figure


@pytest.mark.parametrize("layout", LAYOUTS)
def test_layouts_render_and_highlight_a_path(layout):
    graph = parse_graph("a b\nb c", "isolated")
    figure = graph_figure(graph, layout, path=["a", "b", "c"])
    edges, highlighted, vertices = figure.data
    assert len(edges.x) == len(highlighted.x) == 6
    assert list(vertices.text) == ["a", "b", "c", "isolated"]
    assert list(vertices.customdata) == [1, 2, 1, 0]
    assert all(math.isfinite(value) for value in (*vertices.x, *vertices.y))
    assert len(set(zip(vertices.x, vertices.y, strict=True))) == 4
    assert vertices.marker.color[0] != vertices.marker.color[-1]
    assert figure.layout.dragmode == "pan"


@pytest.mark.parametrize("layout", LAYOUTS)
def test_degenerate_graphs_render(layout):
    empty = graph_figure(parse_graph(""), layout)
    assert not empty.data
    assert "no vertices" in empty.layout.annotations[0].text

    singleton = graph_figure(
        parse_graph("", "<a>"), layout, show_labels=False, path=["<a>"]
    )
    assert len(singleton.data) == 2
    assert singleton.data[-1].mode == "markers"
    assert list(singleton.data[-1].hovertext) == ["&lt;a&gt;"]
    assert list(singleton.data[-1].x) == [0]


def test_spring_layout_is_reproducible():
    graph = parse_graph("a b\nb c")
    first = graph_figure(graph).data[-1]
    second = graph_figure(graph).data[-1]
    assert (first.x, first.y) == (second.x, second.y)


@pytest.mark.parametrize(
    "edges",
    [
        pytest.param("a b", id="K2"),
        pytest.param("a b\nc d", id="two-disconnected-edges"),
        pytest.param("\n".join(f"{u} {v}" for u in "abc" for v in "defg"), id="K3-4"),
        pytest.param("\n".join(f"a {v}" for v in "bcdefg"), id="six-leaf-star"),
    ],
)
def test_spectral_positions_are_distinct(edges):
    vertices = graph_figure(parse_graph(edges), "Spectral").data[-1]
    assert all(math.isfinite(value) for value in (*vertices.x, *vertices.y))
    distances = pdist(list(zip(vertices.x, vertices.y, strict=True)))
    assert (distances > SPECTRAL_POSITION_TOLERANCE).all()


def test_spectral_layout_falls_back_for_near_coincidences(monkeypatch):
    monkeypatch.setattr(
        "graphlab.visualization.nx.spectral_layout",
        lambda _: {"a": (0, 0), "b": (SPECTRAL_POSITION_TOLERANCE / 2, 0), "c": (0, 1)},
    )
    graph = parse_graph("a b\nb c")
    spectral = graph_figure(graph, "Spectral").data[-1]
    circular = graph_figure(graph, "Circular").data[-1]
    assert (spectral.x, spectral.y) == (circular.x, circular.y)

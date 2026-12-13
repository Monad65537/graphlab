"""GraphLab's Streamlit interface."""

import pandas as pd
import streamlit as st

from graphlab.analysis import (
    GraphAnalysis,
    analyze_graph,
    graph_matrices,
    shortest_path,
)
from graphlab.construction import (
    GENERATORS,
    MAX_EDGES,
    MAX_INPUT_CHARS,
    MAX_SEED,
    MAX_VERTICES,
    generate_graph,
    parse_graph,
    vertex_order,
)
from graphlab.export import export_report
from graphlab.visualization import LAYOUTS, graph_figure

MATRIX_LIMIT = 50


def display(value: bool | int | float | str | None) -> str:
    """Format a metric for display."""
    if value is None:
        return "N/A"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


def vertex_groups(groups: list[list[str]], label: str) -> None:
    """Display ordered vertex groups without interpreting IDs as Markdown."""
    if not groups:
        st.write("None")
        return
    table = pd.DataFrame(
        {label: [" · ".join(group) for group in groups], "Size": list(map(len, groups))}
    )
    st.dataframe(table, hide_index=True)


def graph_controls() -> tuple[str, bool, bool]:
    """Draw construction and display controls and apply a successful submission."""
    with st.sidebar:
        st.header("Build a graph")
        kind = st.selectbox("Source", (*GENERATORS, "Edge list"))
        with st.form("graph_builder"):
            params = {}
            if kind == "Edge list":
                edge_list = st.text_area(
                    "Edges",
                    placeholder="A B\nB C\nC A",
                    max_chars=MAX_INPUT_CHARS,
                    help="Enter two whitespace-separated vertex IDs per line.",
                )
                vertices = st.text_input(
                    "Additional vertices",
                    placeholder="D E",
                    max_chars=MAX_INPUT_CHARS,
                    help="Separate IDs with whitespace. Vertices can be isolated.",
                )
            elif kind == "Complete bipartite":
                left, right = st.columns(2)
                params["left"] = left.number_input("Left size", 0, MAX_VERTICES, 3)
                params["right"] = right.number_input("Right size", 0, MAX_VERTICES, 4)
            elif kind == "Petersen":
                st.caption("10 vertices and 15 edges")
            else:
                minimum = 3 if kind == "Cycle" else 0
                maximum = MAX_VERTICES - 1 if kind == "Star" else MAX_VERTICES
                label = "Leaves" if kind == "Star" else "Vertices"
                params["n"] = st.number_input(label, minimum, maximum, 10)
                if kind == "Erdős–Rényi":
                    params["p"] = st.number_input(
                        "Edge probability", 0.0, 1.0, 0.25, step=0.01
                    )
                    params["seed"] = st.number_input("Random seed", 0, MAX_SEED, 42)

            if st.form_submit_button("Build graph", type="primary", width="stretch"):
                try:
                    graph = (
                        parse_graph(edge_list, vertices)
                        if kind == "Edge list"
                        else generate_graph(kind, **params)
                    )
                except ValueError as error:
                    st.error("Could not build the graph.")
                    st.text(str(error))
                else:
                    st.session_state.active_graph = (kind, graph)
                    st.session_state.graph_revision += 1
        st.caption(f"Up to {MAX_VERTICES} vertices and {MAX_EDGES:,} edges.")
        st.divider()
        st.header("Visualization")
        layout = st.selectbox("Layout", LAYOUTS)
        show_labels = st.toggle("Show vertex labels", value=True)
        highlight_path = st.toggle("Highlight selected path", value=True)
    return layout, show_labels, highlight_path


def structural_analysis(analysis: GraphAnalysis) -> None:
    """Show structural properties and their underlying vertex collections."""
    left, right = st.columns(2)
    with left:
        st.subheader("Structure")
        structure = {
            "Bipartite": analysis.bipartite,
            "Planar": analysis.planar,
            "Acyclic": analysis.acyclic,
            "Tree": analysis.tree,
            "Eulerian circuit": analysis.eulerian_circuit,
            "Eulerian path (open or closed)": analysis.eulerian_path,
            "Triangles": analysis.triangles,
            "Average clustering": analysis.average_clustering,
        }
        st.dataframe(
            [
                {"Property": name, "Value": display(value)}
                for name, value in structure.items()
            ],
            hide_index=True,
        )
    with right:
        st.subheader("Distance and degree")
        st.dataframe(
            [
                {"Property": name, "Value": display(value)}
                for name, value in {
                    "Connected": analysis.connected,
                    "Diameter": analysis.diameter,
                    "Radius": analysis.radius,
                    "Center": " · ".join(analysis.center) if analysis.center else None,
                    "Minimum degree": analysis.minimum_degree,
                    "Maximum degree": analysis.maximum_degree,
                    "Average degree": analysis.average_degree,
                }.items()
            ],
            hide_index=True,
        )
        with st.expander("Degree sequence"):
            st.text(", ".join(map(str, analysis.degree_sequence)) or "Empty sequence")

    with st.expander(f"Connected components ({len(analysis.components)})"):
        vertex_groups(analysis.components, "Vertices")
    with st.expander(f"Bridges ({len(analysis.bridges)})"):
        if analysis.bridges:
            st.dataframe(
                pd.DataFrame(analysis.bridges, columns=["Vertex 1", "Vertex 2"]),
                hide_index=True,
            )
        else:
            st.write("None")
    with st.expander(f"Articulation points ({len(analysis.articulation_points)})"):
        st.text(" · ".join(analysis.articulation_points) or "None")
    with st.expander("Mathematical conventions"):
        st.markdown(
            "- Diameter, radius, and center require a nonempty connected graph. "
            "Density requires at least two vertices. Connectivity, degree statistics, "
            "and average clustering are undefined for the empty graph.\n"
            "- Each isolate forms its own connected component. Isolates are ignored "
            "for Eulerian walks. A nonempty edgeless graph admits a length-zero path "
            "and circuit. The empty graph admits neither.\n"
            "- The empty graph is bipartite, planar, and acyclic. A tree must be nonempty, "
            "connected, and acyclic."
        )


def main() -> None:
    """Run the GraphLab app."""
    st.set_page_config(page_title="GraphLab", layout="wide")
    if "active_graph" not in st.session_state:
        st.session_state.active_graph = ("Petersen", generate_graph("Petersen"))
    if "graph_revision" not in st.session_state:
        st.session_state.graph_revision = 0

    layout, show_labels, highlight_path = graph_controls()
    name, graph = st.session_state.active_graph
    analysis = analyze_graph(graph)
    vertices = vertex_order(graph)

    st.title("GraphLab")
    st.caption(f"Current graph · {name}")
    metrics = st.columns(4)
    metrics[0].metric("Vertices", analysis.vertex_count)
    metrics[1].metric("Edges", analysis.edge_count)
    metrics[2].metric("Components", len(analysis.components))
    metrics[3].metric("Density", display(analysis.density))
    canvas = st.container(border=True)

    structure_tab, path_tab, matrix_tab = st.tabs(
        ["Structural analysis", "Shortest paths", "Matrices"]
    )
    with structure_tab:
        structural_analysis(analysis)

    selection = None
    with path_tab:
        if vertices:
            revision = st.session_state.graph_revision
            left, right = st.columns(2)
            source = left.selectbox(
                "Source vertex", vertices, index=None, key=f"path_source_{revision}"
            )
            target = right.selectbox(
                "Target vertex", vertices, index=None, key=f"path_target_{revision}"
            )
            if source is None or target is None:
                st.caption("Choose both endpoints to find a shortest path.")
            else:
                selection = shortest_path(graph, source, target)
                if selection.path is None:
                    st.info("No path exists between these vertices.")
                else:
                    st.metric("Length in edges", selection.length)
                    st.text(" → ".join(selection.path))
        else:
            st.info("Add at least one vertex to select path endpoints.")

    with matrix_tab:
        if not vertices:
            st.info("The empty graph has 0 × 0 adjacency and Laplacian matrices.")
        elif len(vertices) > MATRIX_LIMIT:
            st.info(
                f"Matrices are available for graphs with up to {MATRIX_LIMIT} vertices."
            )
        else:
            order, adjacency, laplacian = graph_matrices(graph)
            st.caption("Rows and columns use the same lexicographic vertex order.")
            st.subheader("Adjacency matrix")
            st.dataframe(pd.DataFrame(adjacency, index=order, columns=order))
            st.subheader("Combinatorial Laplacian · L = D − A")
            st.dataframe(pd.DataFrame(laplacian, index=order, columns=order))

    with canvas:
        st.subheader("Graph view")
        st.plotly_chart(
            graph_figure(
                graph,
                layout,
                show_labels=show_labels,
                path=selection.path if highlight_path and selection else None,
            ),
            config={"scrollZoom": True, "displaylogo": False},
            key="graph_view",
            width="stretch",
        )

    st.divider()
    st.download_button(
        "Download JSON report",
        export_report(graph, analysis, selection),
        file_name="graphlab-report.json",
        mime="application/json",
        on_click="ignore",
    )


if __name__ == "__main__":
    main()

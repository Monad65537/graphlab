# GraphLab

GraphLab v0.1.0 is a Streamlit workbench for finite, simple, undirected, unweighted graphs. Build a graph from an edge list or a generator, explore it in four interactive layouts, inspect its structural properties, trace a shortest path, and examine its adjacency and Laplacian matrices. The app opens with the Petersen graph and can export the current analysis as JSON.

The spectral layout switches to a circular layout when two or more vertex positions coincide within numerical tolerance.

![GraphLab showing the default Petersen graph and its headline metrics](docs/petersen.jpg)

## Install and run

Use Python 3.12 or newer. From the repository root:

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\python.exe -m streamlit run app.py
```

**macOS or Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m streamlit run app.py
```

Choose **Edge list** in the sidebar and enter one edge per line. Vertex IDs are case-sensitive and contain no whitespace. For example:

```text
A B
B C
C A
C D
```

Enter `E F` in **Additional vertices** to add two isolates, then select **Build graph**. Blank lines are ignored, repeated edges (including reversed pairs) are merged, and self-loops and malformed lines are rejected. The generators include paths, cycles, complete graphs, stars, complete bipartite graphs, Petersen, and seeded Erdős–Rényi graphs.

## Mathematical conventions

- Undefined values appear as N/A in the app and null in JSON. An empty graph has zero components, undefined connectivity, degree extrema, average degree, and average clustering. It is bipartite, planar, and acyclic, and it is not a tree. Density is undefined below two vertices because there are no possible edges.
- Diameter, radius, and center require a nonempty connected graph. For a singleton, diameter and radius are zero and its lone vertex is the center. Isolates each form their own component.
- An Eulerian path may be open or closed. Isolates do not affect whether a walk can traverse every edge exactly once. For graphs with edges, all non-isolated vertices must lie in one component, with zero odd degrees for a circuit or zero or two for a path. A nonempty edgeless graph admits a length-zero circuit and path. The empty graph has no such walks.
- A shortest path from a vertex to itself has length zero. Vertices in different components have no path. Unknown vertices are rejected by the analysis API.
- Matrices and JSON use lexicographically sorted vertex IDs, and the degree sequence is sorted in descending order. The combinatorial Laplacian is `D - A`.

## Limits and development

Graphs are limited to 200 vertices and 5,000 unique edges. Manual input is limited to 100,000 characters across both fields. Matrices are shown for up to 50 vertices.

Run these commands using the virtual environment's Python:

```sh
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
python -m pip check
```

`app.py` provides the Streamlit interface. `src/graphlab/` contains graph construction, mathematical analysis, Plotly visualization, and JSON export. `tests/` covers these modules and the Streamlit workflow.

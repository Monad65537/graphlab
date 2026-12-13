import json
from pathlib import Path

import streamlit as st
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_streamlit_graph_workflow():
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()
    assert not app.exception
    assert [metric.value for metric in app.metric[:3]] == ["10", "15", "1"]
    assert len(app.get("plotly_chart")) == len(app.get("download_button")) == 1
    assert [tab.label for tab in app.tabs] == [
        "Structural analysis",
        "Shortest paths",
        "Matrices",
    ]

    app.sidebar.selectbox[0].select("Edge list").run()
    app.sidebar.text_area[0].set_value("a b\nb c")
    app.sidebar.text_input[0].set_value("x")
    app.sidebar.button[0].click().run()
    assert not app.exception
    assert [metric.value for metric in app.metric[:3]] == ["4", "2", "2"]

    app.selectbox(key="path_source_1").select("a")
    app.selectbox(key="path_target_1").select("c").run()
    assert not app.exception
    assert app.metric[-1].label == "Length in edges"
    assert app.metric[-1].value == "2"

    app.selectbox(key="path_target_1").select("x").run()
    assert "No path exists between these vertices." in [info.value for info in app.info]

    app.sidebar.text_area[0].set_value("a a")
    app.sidebar.button[0].click().run()
    assert "Could not build the graph." == app.error[0].value
    assert any("self-loop" in item.value for item in app.sidebar.text)
    assert app.metric[0].value == "4"

    app.sidebar.text_area[0].set_value("")
    app.sidebar.text_input[0].set_value("")
    app.sidebar.button[0].click().run()
    assert not app.exception
    assert [metric.value for metric in app.metric[:4]] == ["0", "0", "0", "N/A"]
    assert "Add at least one vertex" in app.info[0].value


def test_rebuilding_graph_resets_path_only_on_success(monkeypatch):
    reports = []
    download_button = st.download_button

    def capture_download(label, data, **kwargs):
        reports.append(json.loads(data))
        return download_button(label, data, **kwargs)

    monkeypatch.setattr(st, "download_button", capture_download)
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()
    app.selectbox(key="path_source_0").select("0")
    app.selectbox(key="path_target_0").select("7").run()
    assert reports[-1]["shortest_path"]["length"] == 2
    assert len(json.loads(app.get("plotly_chart")[0].proto.spec)["data"]) == 3

    app.sidebar.selectbox[0].select("Edge list").run()
    app.sidebar.text_area[0].set_value("0 0")
    app.sidebar.button[0].click().run()
    assert app.error
    assert app.selectbox(key="path_source_0").value == "0"
    assert app.selectbox(key="path_target_0").value == "7"
    assert reports[-1]["shortest_path"]["path"][::2] == ["0", "7"]
    assert len(json.loads(app.get("plotly_chart")[0].proto.spec)["data"]) == 3

    app.sidebar.selectbox[0].select("Petersen").run()
    app.sidebar.button[0].click().run()
    assert not app.exception
    assert app.selectbox(key="path_source_1").value is None
    assert app.selectbox(key="path_target_1").value is None
    assert "Choose both endpoints to find a shortest path." in [
        caption.value for caption in app.caption
    ]
    assert "shortest_path" not in reports[-1]
    assert len(json.loads(app.get("plotly_chart")[0].proto.spec)["data"]) == 2
    assert "path_source_0" not in app.session_state
    assert "path_target_0" not in app.session_state


def test_validation_displays_vertex_id_as_literal_text():
    app = AppTest.from_file(APP_PATH, default_timeout=15).run()
    vertex = "![x](http://example.invalid/p.png)"
    app.sidebar.selectbox[0].select("Edge list").run()
    app.sidebar.text_area[0].set_value(f"{vertex} {vertex}")
    app.sidebar.button[0].click().run()
    assert not app.exception
    assert vertex in app.sidebar.text[-1].value
    assert [error.value for error in app.error] == ["Could not build the graph."]

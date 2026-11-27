"""Session-source integration. AppTest lacks a file chooser, so inject widget values.

Real UploadedFile objects are supplied per AppTest session; all other widgets,
callbacks, parsing, validation, engine calls, and rendering run normally.
"""

import json
from pathlib import Path
from uuid import uuid4

import pytest
import streamlit as st
from streamlit.proto.Common_pb2 import FileURLs
from streamlit.runtime.uploaded_file_manager import UploadedFile, UploadedFileRec
from streamlit.testing.v1 import AppTest

from dataset_upload import MAX_UPLOAD_BYTES


ROOT = Path(__file__).resolve().parents[1]


def record(account_id, history, plan="Custom"):
    return {"account_id": account_id, "account_name": f"Example {account_id}",
            "plan_tier": plan, "weekly_logins": history}


def uploaded(records=None, *, payload=None, name="session-usage.json"):
    if payload is None:
        payload = json.dumps({"accounts": records}).encode("utf-8")
    return UploadedFile(
        UploadedFileRec(str(uuid4()), name, "application/json", payload), FileURLs()
    )


@pytest.fixture
def upload_widget(monkeypatch):
    def value(*args, key, **kwargs):
        return st.session_state.get(f"_test_{key}")

    monkeypatch.setattr(st, "file_uploader", value)


def start(*, sample=True):
    app = AppTest.from_file(ROOT / "app.py", default_timeout=30).run()
    if sample:
        app.button(key="use_sample").click().run()
    return app


def select_upload(app, value):
    if app.session_state.filtered_state.get("dataset_mode") != "upload":
        app.button(key="choose_upload").click().run()
    generation = app.session_state.filtered_state.get("upload_generation", 0)
    app.session_state[f"_test_dataset_upload_{generation}"] = value
    app.run()
    assert not app.exception


def metric_values(app):
    return {item.label: item.value for item in app.metric}


def test_native_source_controls_and_synthetic_warning():
    app = start(sample=False)
    assert not app.get("file_uploader")
    assert app.button(key="use_sample").label == "Use Sample Dataset"
    assert app.button(key="choose_upload").label == "Upload JSON Dataset"
    app.button(key="choose_upload").click().run()
    assert not app.exception
    uploader = app.get("file_uploader")[0].proto
    assert uploader.max_upload_size_mb == 5
    assert list(uploader.type) == [".json"]
    assert not uploader.multiple_files
    assert any("synthetic data only" in item.value for item in app.warning)
    assert any("No dataset selected" in item.value for item in app.caption)
    assert not app.metric
    assert app.button(key="clear_dataset").label == "Change Dataset"
    app.button(key="use_sample").click().run()
    assert metric_values(app)["Total accounts"] == "8"


def test_uploaded_data_updates_every_view_and_resets_filters(upload_widget, caplog):
    app = start()
    app.text_input(key="search").set_value("northwind").run()
    app.multiselect(key="plan_filter").set_value(["Growth"]).run()
    records = [record("U-01", [10] * 4 + [5] * 4), record("U-02", [0, 0], "Pilot")]
    select_upload(app, uploaded(records, name="private-filename.json"))
    actual = metric_values(app)
    assert actual["Total accounts"] == "2"
    assert actual["High Risk"] == "1"
    assert actual["Insufficient History"] == "1"
    assert actual["Inactivity warnings"] == "1"
    assert actual["Healthy"] == "0"
    assert app.text_input(key="search").value == ""
    assert app.multiselect(key="plan_filter").value == []
    assert app.multiselect(key="plan_filter").options == ["Custom", "Pilot"]
    assert app.dataframe[0].value["Account ID"].tolist() == ["U-02", "U-01"]
    assert app.selectbox(key="selected_account_id").value == "U-02"
    assert any("Current data source: uploaded JSON" in item.value for item in app.caption)
    assert any("private-filename.json" == item.value for item in app.text)
    app.selectbox(key="selected_account_id").select("U-01").run()
    assert metric_values(app)["Percentage decline"] == "50.00%"
    assert app.table[0].value["Result"].tolist() == ["Met", "Met", "Met"]
    chart = json.loads(app.get("plotly_chart")[0].proto.spec)
    assert chart["data"][0]["y"] == [10] * 4 + [5] * 4
    assert chart["data"][0]["x"] == list(range(1, 9))
    app.multiselect(key="status_filter").set_value(["High Risk"]).run()
    assert app.dataframe[0].value["Account ID"].tolist() == ["U-01"]
    assert metric_values(app)["Total accounts"] == "2"
    assert "private-filename" not in caplog.text
    assert "Example U-01" not in caplog.text


def test_invalid_replacement_hides_old_results_and_restore_clears_selection(upload_widget, caplog):
    app = start()
    select_upload(app, uploaded([record("U-01", [1] * 8)]))
    select_upload(app, uploaded(payload=b'{"private":', name="private-invalid.json"))
    assert "Invalid JSON" in app.error[0].value
    assert not app.metric and not app.dataframe and not app.get("plotly_chart")
    assert not app.selectbox
    assert "private-invalid" not in caplog.text and '"private"' not in caplog.text
    app.button(key="use_sample").click().run()
    assert not app.exception
    assert not app.error
    assert metric_values(app)["Total accounts"] == "8"
    assert app.session_state["dataset_mode"] == "sample"
    assert app.selectbox(key="selected_account_id").value == "A-05"
    assert any("original sample dataset" in item.value for item in app.caption)


def test_replacement_same_filename_reloads_and_removal_clears_analysis(upload_widget):
    app = start()
    select_upload(app, uploaded([record("same-id", [10] * 8)]))
    assert metric_values(app)["Healthy"] == "1"
    select_upload(app, uploaded([record("same-id", [10] * 4 + [5] * 4)]))
    assert metric_values(app)["High Risk"] == "1"
    select_upload(app, None)
    assert not app.metric and not app.dataframe and not app.get("plotly_chart")
    assert any("No dataset selected" in item.value for item in app.caption)
    app.button(key="use_sample").click().run()
    assert metric_values(app)["Total accounts"] == "8"
    assert app.multiselect(key="plan_filter").options == ["Enterprise", "Growth", "Starter"]


def test_uploads_are_isolated_between_sessions(upload_widget):
    first, second = start(), start()
    select_upload(first, uploaded([record("same-id", [10] * 4 + [5] * 4)]))
    second.run()
    assert metric_values(second)["Total accounts"] == "8"
    select_upload(second, uploaded([record("same-id", [10] * 8)]))
    first.run()
    assert metric_values(first)["High Risk"] == "1"
    assert metric_values(second)["Healthy"] == "1"
    first.button(key="clear_dataset").click().run()
    second.run()
    assert not first.metric
    assert metric_values(second)["Total accounts"] == "1"
    assert metric_values(second)["Healthy"] == "1"


def assert_no_analysis(app):
    assert not app.exception
    assert not app.metric and not app.dataframe and not app.table
    assert not app.get("plotly_chart") and not app.selectbox
    assert not app.text_input and not app.multiselect
    assert not app.get("popover")


def test_initial_screen_never_loads_or_assesses_data(monkeypatch):
    calls = []

    def forbidden(*args, **kwargs):
        calls.append(True)
        raise AssertionError("Data must not be read or assessed before selection")

    monkeypatch.setattr("churn_utils.load_accounts", forbidden)
    monkeypatch.setattr("churn_utils.assess_accounts", forbidden)
    app = start(sample=False)
    app.run()
    assert_no_analysis(app)
    assert not calls and not app.error
    assert app.title[0].value == "Vantage Retain"
    assert any("Understand customer engagement" in item.value for item in app.markdown)
    assert app.session_state.filtered_state.get("dataset_mode") is None


def test_switching_sample_to_upload_immediately_hides_sample_results(upload_widget):
    app = start()
    app.text_input(key="search").set_value("northwind").run()
    app.button(key="choose_upload").click().run()
    assert_no_analysis(app)
    select_upload(app, uploaded(payload=b"{"))
    assert_no_analysis(app)
    assert "Invalid JSON" in app.error[0].value
    select_upload(app, uploaded([record("fresh", [10] * 8)]))
    assert metric_values(app)["Total accounts"] == "1"
    assert app.text_input(key="search").value == ""
    assert app.selectbox(key="selected_account_id").value == "fresh"


@pytest.mark.parametrize("source", ["sample", "valid_upload", "invalid_upload", "waiting_upload"])
def test_change_dataset_returns_to_initial_screen_and_forgets_selection(upload_widget, source):
    app = start(sample=False)
    if source == "sample":
        app.button(key="use_sample").click().run()
    elif source == "waiting_upload":
        app.button(key="choose_upload").click().run()
    else:
        file = uploaded([record("temporary", [10] * 8)]) if source == "valid_upload" else uploaded(payload=b"{")
        select_upload(app, file)
    if app.text_input:
        app.text_input(key="search").set_value("no match").run()
    generation = app.session_state["upload_generation"]
    app.button(key="clear_dataset").click().run()
    app.run()
    assert_no_analysis(app)
    assert not app.error and not app.get("file_uploader")
    assert app.session_state["dataset_mode"] is None
    assert "active_dataset_source" not in app.session_state.filtered_state
    assert app.session_state["upload_generation"] > generation
    app.button(key="choose_upload").click().run()
    assert_no_analysis(app)
    assert not app.error
    app.button(key="use_sample").click().run()
    assert metric_values(app)["Total accounts"] == "8"
    assert app.text_input(key="search").value == ""
    assert app.selectbox(key="selected_account_id").value == "A-05"


def test_new_session_starts_unselected_while_another_has_an_upload(upload_widget):
    first = start(sample=False)
    select_upload(first, uploaded([record("temporary", [10] * 8)]))
    second = start(sample=False)
    assert_no_analysis(second)
    first.run()
    assert metric_values(first)["Total accounts"] == "1"


@pytest.mark.parametrize("file,expected", [
    (uploaded(payload=b" " * (MAX_UPLOAD_BYTES + 1)), "5 MB"),
    (uploaded(payload=json.dumps({"accounts": [{}] * 10001}).encode()), "10,000"),
    (uploaded([record("same", []), record("same", [])]), "duplicate ID"),
    (uploaded([record("bad", [None])]), "non-negative integer"),
    (uploaded(payload=b"\xff"), "UTF-8"),
    (uploaded([record("valid", [])], name="usage.csv"), ".json extension"),
])
def test_upload_rejections_are_clear_without_partial_results(upload_widget, file, expected):
    app = start()
    select_upload(app, file)
    assert expected in app.error[0].value
    assert not app.metric and not app.dataframe


def test_oversized_widget_is_not_read(upload_widget, monkeypatch):
    file = uploaded([record("valid", [])])
    file.size = MAX_UPLOAD_BYTES + 1

    def unexpected_read():
        pytest.fail("Do not read an oversized uploaded file")

    monkeypatch.setattr(file, "getvalue", unexpected_read)
    app = start()
    select_upload(app, file)
    assert "5 MB" in app.error[0].value

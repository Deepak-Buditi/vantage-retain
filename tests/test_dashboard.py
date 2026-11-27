"""Streamlit integration tests using its built-in AppTest; no browser dependency."""

from collections import Counter
import json
from pathlib import Path

import pytest
from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df
from streamlit.testing.v1 import AppTest

from churn_utils import assess_accounts, load_accounts, prioritize_accounts


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def dashboard():
    app = AppTest.from_file(ROOT / "app.py", default_timeout=20).run()
    app.button(key="use_sample").click().run()
    assert not app.exception
    return app


def metrics(app):
    return {metric.label: metric.value for metric in app.metric}


def visible_ids(app):
    return app.dataframe[0].value["Account ID"].tolist()


def chart_spec(app):
    return json.loads(app.get("plotly_chart")[0].proto.spec)


def run_dataset(path):
    app = AppTest.from_string(
        f"from app import main\nmain({str(path)!r})", default_timeout=20
    ).run()
    return app.button(key="use_sample").click().run()


def write_dataset(path, history):
    path.write_text(json.dumps({"accounts": [{
        "account_id": "fixture-01", "account_name": "Fixture Customer",
        "plan_tier": "Growth", "weekly_logins": history,
    }]}), encoding="utf-8")


def test_portfolio_summary_and_priority_table_match_engine(dashboard):
    records = load_accounts(ROOT / "account_usage.json")
    results = prioritize_accounts(assess_accounts(records))
    counts = Counter(result.status for result in results)
    actual = metrics(dashboard)
    assert dashboard.title[0].value == "Vantage Retain"
    assert actual["Total accounts"] == str(len(results))
    for status in ("Healthy", "Watch", "High Risk", "Insufficient History", "Manual Review"):
        assert actual[status] == str(counts[status])
    assert actual["Inactivity warnings"] == str(sum(r.inactivity_warning for r in results))
    assert visible_ids(dashboard) == [r.account_id for r in results]
    assert dashboard.dataframe[0].proto.row_height >= 44
    table = dashboard.dataframe[0].value
    assert table.columns.tolist() == [
        "Account ID", "Customer", "Plan", "History (weeks)", "Baseline avg", "Recent avg",
        "Decline (%)", "Risk status", "Warnings / signals",
    ]
    for row, result in zip(table.to_dict("records"), results):
        assert row["Customer"] == result.account_name
        assert row["History (weeks)"] == result.history_length
        if result.percentage_decline is not None:
            assert row["Decline (%)"] == pytest.approx(result.percentage_decline)
    display = convert_arrow_bytes_to_pandas_df(dashboard.dataframe[0].proto.styler.display_values)
    short_rows = table["Risk status"] == "Insufficient History"
    assert display.loc[short_rows, "Decline (%)"].tolist() == ["N/A", "N/A"]
    assert any("warnings overlap" in caption.value for caption in dashboard.caption)


@pytest.mark.parametrize("query,expected", [
    (" northWIND ", ["A-01"]), ("a-08", ["A-08"]), ("[", []),
])
def test_name_and_id_search_is_literal_case_insensitive(dashboard, query, expected):
    dashboard.text_input(key="search").set_value(query).run()
    assert not dashboard.exception
    assert metrics(dashboard)["Total accounts"] == "8"
    if expected:
        assert visible_ids(dashboard) == expected
        assert dashboard.selectbox(key="selected_account_id").value == expected[0]
    else:
        assert not dashboard.dataframe
        assert not dashboard.selectbox
        assert not dashboard.get("plotly_chart")
        assert any("No customers match" in message.value for message in dashboard.info)


def test_combined_filters_preserve_priority_and_reset_restores_all(dashboard):
    dashboard.multiselect(key="status_filter").set_value(["High Risk", "Watch"])
    dashboard.multiselect(key="plan_filter").set_value(["Enterprise"]).run()
    assert not dashboard.exception
    assert visible_ids(dashboard) == ["A-05", "A-04"]
    assert metrics(dashboard)["High Risk"] == "2"
    assert any("Showing 2 of 8" in item.value for item in dashboard.caption)
    dashboard.text_input(key="search").set_value("no matching customer").run()
    assert not dashboard.dataframe and not dashboard.get("plotly_chart")
    dashboard.button(key="reset_filters").click().run()
    assert not dashboard.exception
    assert len(visible_ids(dashboard)) == 8
    assert dashboard.text_input(key="search").value == ""
    assert dashboard.multiselect(key="status_filter").value == []
    assert dashboard.multiselect(key="plan_filter").value == []
    assert dashboard.selectbox(key="selected_account_id").value == "A-05"


def test_selection_survives_filters_only_while_visible(dashboard):
    dashboard.selectbox(key="selected_account_id").select("A-01").run()
    dashboard.multiselect(key="status_filter").set_value(["High Risk"]).run()
    assert dashboard.selectbox(key="selected_account_id").value == "A-01"
    dashboard.multiselect(key="plan_filter").set_value(["Enterprise"]).run()
    assert not dashboard.exception
    assert dashboard.selectbox(key="selected_account_id").value == "A-05"
    assert metrics(dashboard)["Percentage decline"] == "73.20%"


def test_full_history_chart_and_condition_evidence(dashboard):
    result = next(r for r in assess_accounts(load_accounts(ROOT / "account_usage.json"))
                  if r.account_id == "A-05")
    spec = chart_spec(dashboard)
    assert spec["data"][0]["x"] == list(range(1, 13))
    assert spec["data"][0]["y"] == [35, 33, 36, 34, 32, 30, 20, 15, 10, 7, 5, 4]
    baseline, recent = spec["layout"]["shapes"]
    assert (baseline["x0"], baseline["x1"]) == (4.5, 8.5)
    assert (recent["x0"], recent["x1"]) == (8.5, 12.5)
    assert baseline["fillcolor"] != recent["fillcolor"]
    assert spec["data"][1]["y"] == [result.low_usage_threshold] * 2
    assert spec["data"][1]["x"] == [8.5, 12.5]
    assert any(result.reason == text.value for text in dashboard.markdown)
    assert any(result.recommended_action == message.value for message in dashboard.info)
    evidence = dashboard.table[0].value
    assert evidence.index.tolist() == ["Percentage decline", "Absolute decline", "Low-usage weeks"]
    assert evidence["Actual"].tolist() == ["73.20%", "17.75", "4 / 4"]
    assert evidence["Required"].tolist() == ["≥ 30%", "≥ 2 logins/week", "≥ 3 / 4"]
    assert evidence["Result"].tolist() == ["Met" if met else "Not met"
                                            for met, _ in result.high_risk_conditions]
    assert spec["layout"]["xaxis"]["tickfont"]["size"] >= 14
    assert spec["layout"]["yaxis"]["tickfont"]["size"] >= 14
    assert [item["text"] for item in spec["layout"]["annotations"]] == [
        "Baseline period · weeks 5–8", "Recent period · weeks 9–12",
    ]


@pytest.mark.parametrize("account_id,length", [("A-06", 5), ("A-08", 2)])
def test_short_history_has_na_metrics_without_comparison_regions(dashboard, account_id, length):
    dashboard.selectbox(key="selected_account_id").select(account_id).run()
    assert not dashboard.exception
    actual = metrics(dashboard)
    for label in ("Percentage decline", "Absolute decline", "Low-usage weeks",
                  "Baseline average", "Recent average"):
        assert actual[label] == "N/A"
    spec = chart_spec(dashboard)
    assert spec["data"][0]["x"] == list(range(1, length + 1))
    assert len(spec["data"]) == 1
    assert not spec["layout"].get("shapes")
    assert any("Insufficient history:" in message.value for message in dashboard.info)
    assert any("Not evaluated:" in message.value for message in dashboard.caption)


def test_growth_recovery_and_failed_conditions_are_engine_outputs(dashboard):
    dashboard.selectbox(key="selected_account_id").select("A-03").run()
    assert metrics(dashboard)["Percentage decline"] == "-41.18%"
    dashboard.selectbox(key="selected_account_id").select("A-07").run()
    assert any("Recovery observed" in message.value for message in dashboard.info)
    assert metrics(dashboard)["Percentage decline"] == "5.06%"
    dashboard.selectbox(key="selected_account_id").select("A-04").run()
    assert not dashboard.exception
    evidence = dashboard.table[0].value
    assert evidence["Actual"].tolist() == ["17.44%", "3.75", "0 / 4"]
    assert evidence["Required"].tolist() == ["≥ 30%", "≥ 2 logins/week", "≥ 3 / 4"]
    assert evidence["Result"].tolist() == ["Not met", "Met", "Not met"]


@pytest.mark.parametrize("history,status,inactivity", [
    ([], "Insufficient History", False),
    ([0, 0], "Insufficient History", True),
    ([0] * 8, "Manual Review", True),
    ([0] * 4 + [4, 4, 0, 0], "Manual Review", True),
    ([10] * 4 + [0] * 4, "High Risk", True),
    ([10] * 4 + [20, 20, 0, 0], "Healthy", True),
])
def test_special_displays_with_temporary_data(tmp_path, history, status, inactivity):
    path = tmp_path / "usage.json"
    write_dataset(path, history)
    app = run_dataset(path)
    assert not app.exception
    assert metrics(app)[status] == "1"
    assert metrics(app)["Inactivity warnings"] == str(int(inactivity))
    assert any("Inactivity warning" in item.value for item in app.error) == inactivity
    assert any("verify usage tracking" in item.value for item in app.info) == inactivity
    if not history:
        assert not app.get("plotly_chart")
        assert any("No login history recorded" in item.value for item in app.info)
    if status == "Manual Review":
        assert metrics(app)["Percentage decline"] == "N/A"
        assert metrics(app)["Baseline average"] == "0.00"
        assert any("Zero baseline" in item.value for item in app.warning)
        assert chart_spec(app)["data"][1]["y"] == [0, 0]


@pytest.mark.parametrize("content", [None, "", "{", '{"accounts": []}',
                                     '{"accounts": [{"account_id": "private-id"}]}'])
def test_load_and_validation_errors_stop_cleanly(tmp_path, content):
    path = tmp_path / "usage.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    app = run_dataset(path)
    assert not app.exception
    assert len(app.error) == 1
    assert "Customer data could not be loaded" in app.error[0].value
    assert "private-id" not in app.error[0].value
    assert not app.metric and not app.dataframe and not app.selectbox
    assert app.button(key="retry_loading").label == "Retry loading"


def test_invalid_reload_clears_old_results_and_retry_recovers(tmp_path):
    path = tmp_path / "usage.json"
    write_dataset(path, [10] * 8)
    app = run_dataset(path)
    assert app.dataframe
    path.write_text("{", encoding="utf-8")
    app.run()
    assert not app.exception
    assert app.error and not app.dataframe and not app.metric and not app.get("plotly_chart")
    write_dataset(path, [10] * 4 + [5] * 4)
    app.button(key="retry_loading").click().run()
    assert not app.exception
    assert metrics(app)["High Risk"] == "1"


def test_unexpected_assessment_failure_has_no_private_details(monkeypatch, caplog):
    def fail(_path):
        raise RuntimeError("private account or payload")

    monkeypatch.setattr("churn_utils.load_accounts", fail)
    app = AppTest.from_file(ROOT / "app.py", default_timeout=20).run()
    app.button(key="use_sample").click().run()
    assert not app.exception
    assert "temporarily unavailable" in app.error[0].value
    assert "private account" not in app.error[0].value
    assert "private account" not in caplog.text
    assert not app.dataframe


def test_app_resolves_bundled_files_independently_of_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(ROOT / "app.py", default_timeout=20).run()
    app.button(key="use_sample").click().run()
    assert not app.exception
    assert metrics(app)["Total accounts"] == "8"

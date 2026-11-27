"""Business-rule and validation examples independent of the dashboard."""

import copy
import json
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from churn_utils import (
    DataLoadError,
    DataValidationError,
    assess_account,
    assess_accounts,
    compute_trend_pct,
    flag_at_risk,
    load_accounts,
    prioritize_accounts,
    validate_accounts,
)


DATASET = Path(__file__).resolve().parents[1] / "account_usage.json"


def account(history, account_id="test-01", plan="Growth"):
    return {
        "account_id": account_id,
        "account_name": "Example Customer",
        "plan_tier": plan,
        "weekly_logins": history,
    }


@pytest.mark.parametrize("root", [None, [], "accounts", 12, True])
def test_invalid_root(root):
    with pytest.raises(DataValidationError, match="dataset: expected an object"):
        validate_accounts(root)


@pytest.mark.parametrize("root", [{}, {"accounts": None}, {"accounts": []},
                                       {"accounts": {}}, {"accounts": "records"}])
def test_missing_empty_or_wrong_accounts(root):
    with pytest.raises(DataValidationError, match="accounts: expected a nonempty list"):
        validate_accounts(root)


@pytest.mark.parametrize("record", [None, [], "private customer text", 5])
def test_non_object_record(record):
    with pytest.raises(DataValidationError, match=r"accounts\[0\]: expected an account object"):
        validate_accounts({"accounts": [record]})


@pytest.mark.parametrize("field", ["account_id", "account_name", "plan_tier"])
@pytest.mark.parametrize("value", [None, "", " \t", 42, True, []])
def test_required_text_fields(field, value):
    record = account([])
    record[field] = value
    with pytest.raises(DataValidationError, match=field):
        assess_account(record)


@pytest.mark.parametrize("field", ["account_id", "account_name", "plan_tier", "weekly_logins"])
def test_missing_fields(field):
    record = account([])
    del record[field]
    with pytest.raises(DataValidationError, match=field):
        validate_accounts({"accounts": [record]})


@pytest.mark.parametrize("account_id", [" A-01", "A-01 ", "\tA-01"])
def test_id_whitespace_is_rejected(account_id):
    with pytest.raises(DataValidationError, match="surrounding whitespace"):
        assess_account(account([], account_id))


def test_duplicate_ids_and_errors_do_not_echo_customer_data():
    records = [account([], "private-id"), account([1], "private-id")]
    with pytest.raises(DataValidationError) as caught:
        assess_accounts(records)
    assert str(caught.value) == "accounts[1].account_id: duplicate ID."
    assert "private-id" not in str(caught.value)
    assert "Example Customer" not in str(caught.value)


@pytest.mark.parametrize("history", [None, "1,2", {}, (1, 2), 0])
def test_history_must_be_a_list(history):
    with pytest.raises(DataValidationError, match="weekly_logins: expected a list"):
        assess_account(account(history))


@pytest.mark.parametrize("value", [None, -1, 1.5, 1.0, "2", True, False, {}, [],
                                  float("nan"), float("inf")])
def test_invalid_counts_including_old_observations(value):
    record = account([value] + [10] * 8)
    with pytest.raises(DataValidationError, match=r"accounts\[0\].weekly_logins\[0\]"):
        assess_account(record)
    with pytest.raises(DataValidationError, match=r"weekly_logins\[0\]"):
        compute_trend_pct(record["weekly_logins"])


def test_validation_normalizes_display_text_and_copies_without_mutation():
    record = account([0, 2])
    record.update(account_name="  Example Customer  ", plan_tier=" Growth ", extra="ignored")
    root = {"accounts": [record], "metadata": "ignored"}
    original = copy.deepcopy(root)
    normalized = validate_accounts(root)
    assert normalized == [account([0, 2])]
    normalized[0]["weekly_logins"].append(3)
    assert root == original


def test_batch_is_fully_validated_before_any_assessment(monkeypatch):
    def unexpected_assessment(_account):
        pytest.fail("Assessment ran before the full dataset was validated")

    monkeypatch.setattr("churn_utils._assess_validated", unexpected_assessment)
    with pytest.raises(DataValidationError, match=r"accounts\[1\].weekly_logins\[0\]"):
        assess_accounts([account([10] * 8), account([None], "second")])


def test_load_valid_utf8_json(tmp_path):
    record = account([0, 1])
    record["account_name"] = "Caf\u00e9 Retail"
    path = tmp_path / "usage.json"
    path.write_text(json.dumps({"accounts": [record]}, ensure_ascii=False), encoding="utf-8")
    assert load_accounts(path) == [record]


@pytest.mark.parametrize("text", ["", " ", "{", '{"accounts": [}',
                                 '{"accounts": [], "extra": NaN}',
                                 '{"accounts": [], "extra": Infinity}'])
def test_malformed_or_nonstandard_json(tmp_path, text):
    path = tmp_path / "invalid.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(DataLoadError, match="Invalid JSON"):
        load_accounts(path)


def test_load_valid_json_with_invalid_schema(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text('{"accounts": []}', encoding="utf-8")
    with pytest.raises(DataValidationError, match="nonempty list"):
        load_accounts(path)


def test_load_missing_unreadable_and_invalid_encoding(tmp_path, monkeypatch):
    with pytest.raises(DataLoadError, match="Cannot read the dataset"):
        load_accounts(tmp_path / "missing.json")
    with pytest.raises(DataLoadError, match="Cannot read the dataset"):
        load_accounts(tmp_path)
    path = tmp_path / "invalid-encoding.json"
    path.write_bytes(b"\xff\xfe")
    with pytest.raises(DataLoadError, match="UTF-8"):
        load_accounts(path)

    def deny_read(*args, **kwargs):
        raise PermissionError("private path")

    monkeypatch.setattr("builtins.open", deny_read)
    with pytest.raises(DataLoadError) as caught:
        load_accounts(path)
    assert "private path" not in str(caught.value)


@pytest.mark.parametrize("length", [0, 1, 2, 5, 7])
def test_short_history_has_no_standard_metrics(length):
    result = assess_account(account([10] * length))
    assert result.status == "Insufficient History"
    assert result.history_length == length
    assert not result.inactivity_warning
    assert not result.recovery_observed
    for field in ("baseline_average", "recent_average", "absolute_decline",
                  "percentage_decline", "low_usage_threshold", "low_usage_weeks"):
        assert getattr(result, field) is None
    assert f"Only {length} completed weeks" in result.reason
    assert result.recommended_action == "Monitor customer onboarding."
    assert compute_trend_pct([10] * length) is None


@pytest.mark.parametrize(
    "history,status,decline,absolute,low_weeks",
    [
        ([10] * 8, "Healthy", 0, 0, 0),
        ([10] * 4 + [12] * 4, "Healthy", -20, -2, 0),
        ([20] * 4 + [17] * 4, "Watch", 15, 3, 0),
        ([100] * 4 + [85, 85, 85, 86], "Healthy", 14.75, 14.75, 0),
        ([100] * 4 + [85, 85, 85, 84], "Watch", 15.25, 15.25, 0),
        ([10] * 4 + [7] * 4, "High Risk", 30, 3, 4),
        ([100] * 4 + [70, 70, 70, 71], "Watch", 29.75, 29.75, 3),
        ([100] * 4 + [70, 70, 70, 69], "High Risk", 30.25, 30.25, 4),
        ([10] * 4 + [10, 10, 10, 0], "Watch", 25, 2.5, 1),
        ([10] * 4 + [0, 0, 8, 8], "Watch", 60, 6, 2),
        ([10] * 4 + [0, 0, 7, 8], "High Risk", 62.5, 6.25, 3),
        ([20] * 4 + [14, 14, 14, 18], "Watch", 25, 5, 3),
        ([2] * 4 + [1] * 4, "Watch", 50, 1, 4),
        ([5] * 4 + [3] * 4, "High Risk", 40, 2, 4),
        ([5] * 4 + [3, 3, 3, 4], "Watch", 35, 1.75, 3),
        ([10] * 4 + [0] * 4, "High Risk", 100, 10, 4),
        ([1] * 4 + [0] * 4, "Watch", 100, 1, 4),
    ],
)
def test_classification_and_exact_boundaries(history, status, decline, absolute, low_weeks):
    result = assess_account(account(history))
    assert result.status == status
    assert result.percentage_decline == pytest.approx(decline)
    assert result.absolute_decline == pytest.approx(absolute)
    assert result.low_usage_weeks == low_weeks
    assert compute_trend_pct(history) == pytest.approx(decline)
    assert flag_at_risk(account(history)) == (status == "High Risk")
    assert f"Percentage decline {decline:.2f}%" in result.reason
    assert f"absolute decline {absolute:.2f}" in result.reason
    assert f"{low_weeks}/4 recent weeks" in result.reason


def test_exact_low_usage_cutoff_avoids_float_drift():
    # 90 * 0.70 is 62.99999999999999 in binary floating point.
    result = assess_account(account([90] * 4 + [63] * 4))
    assert result.low_usage_threshold == 63
    assert result.low_usage_weeks == 4
    assert result.percentage_decline == 30
    assert result.status == "High Risk"


@pytest.mark.parametrize(
    "history,unmet",
    [
        ([20] * 4 + [14, 14, 14, 18], "percentage decline >= 30%"),
        ([2] * 4 + [1] * 4, "absolute decline >= 2"),
        ([10] * 4 + [0, 0, 8, 8], "low-usage weeks >= 3"),
    ],
)
def test_each_high_risk_condition_fails_independently(history, unmet):
    result = assess_account(account(history))
    assert result.status == "Watch"
    assert f"High Risk conditions not met: {unmet}." in result.reason


@pytest.mark.parametrize("recent", [[0, 0, 0, 0], [1, 2, 3, 4], [4, 4, 0, 0]])
def test_zero_baseline_is_manual_review(recent):
    history = [0] * 4 + recent
    result = assess_account(account(history))
    assert result.status == "Manual Review"
    assert result.baseline_average == 0
    assert result.recent_average == pytest.approx(sum(recent) / 4)
    assert result.absolute_decline == pytest.approx(-sum(recent) / 4)
    assert result.percentage_decline is None
    assert result.low_usage_threshold == 0
    assert result.low_usage_weeks == recent.count(0)
    assert result.inactivity_warning == (recent[-2:] == [0, 0])
    assert not result.recovery_observed
    assert "percentage decline is undefined" in result.reason
    assert ("Activity has resumed" in result.reason) == (sum(recent) > 0)
    assert ("No activity was recorded" in result.reason) == (sum(recent) == 0)
    assert compute_trend_pct(history) is None


@pytest.mark.parametrize(
    "history,status",
    [
        ([0, 0], "Insufficient History"),
        ([0] * 8, "Manual Review"),
        ([10] * 4 + [0] * 4, "High Risk"),
        ([1] * 4 + [0] * 4, "Watch"),
        ([10] * 4 + [20, 20, 0, 0], "Healthy"),
    ],
)
def test_inactivity_is_independent_of_every_status(history, status):
    result = assess_account(account(history))
    assert result.status == status
    assert result.inactivity_warning
    assert "latest 2 weeks both recorded zero logins" in result.reason
    assert "Contact the customer and verify usage tracking." in result.recommended_action


@pytest.mark.parametrize("history", [[], [0], [0, 1], [1, 0], [0, 0, 1]])
def test_inactivity_needs_two_latest_zeros(history):
    assert not assess_account(account(history)).inactivity_warning


@pytest.mark.parametrize(
    "history,status,recovery",
    [
        ([10] * 4 + [3, 3, 5, 5], "High Risk", True),
        ([10] * 4 + [7, 7, 8, 8], "Watch", True),
        ([10] * 4 + [9, 9, 10, 10], "Healthy", True),
        ([10] * 4 + [5] * 4, "High Risk", False),
        ([10] * 4 + [5, 5, 3, 3], "High Risk", False),
        ([10] * 4 + [9, 9, 11, 11], "Healthy", False),
        ([10] * 4 + [11, 11, 12, 12], "Healthy", False),
        ([0] * 4 + [0, 0, 2, 2], "Manual Review", False),
        ([10, 3, 3, 5, 5], "Insufficient History", False),
    ],
)
def test_recovery_requires_overall_decline_and_does_not_clear_status(history, status, recovery):
    result = assess_account(account(history))
    assert result.status == status
    assert result.recovery_observed == recovery
    assert ("Recovery observed" in result.reason) == recovery
    assert ("Continue monitoring before removing the warning." in result.recommended_action) == recovery


@pytest.mark.parametrize(
    "history,action",
    [
        ([10] * 8, "Continue regular monitoring."),
        ([10] * 4 + [8] * 4, "Check customer engagement and investigate the decline."),
        ([10] * 4 + [5] * 4, "Prioritize customer outreach."),
        ([10], "Monitor customer onboarding."),
        ([0] * 4 + [1] * 4, "Investigate usage history manually."),
    ],
)
def test_base_recommended_actions(history, action):
    assert assess_account(account(history)).recommended_action == action


def test_old_weeks_and_plan_do_not_change_risk_and_inputs_are_not_mutated():
    short = account([10] * 4 + [5] * 4)
    longer = account([999, 0, 1000] + short["weekly_logins"], plan="Enterprise")
    original = copy.deepcopy(longer)
    base_result = assess_account(short)
    long_result = assess_account(longer)
    assert long_result == replace(base_result, plan_tier="Enterprise", history_length=11)
    assert longer == original
    assert "Healthy does not guarantee" in assess_account(account([10] * 8)).reason


def test_priority_order_including_overlapping_warnings_and_unavailable_metrics():
    records = [
        account([10] * 8, "healthy"),
        account([10] * 4 + [5] * 4, "high-50"),
        account([10] * 4 + [3] * 4, "high-70"),
        account([10] * 4 + [0] * 4, "inactive-high"),
        account([1] * 4 + [0] * 4, "inactive-watch"),
        account([10] * 4 + [20, 20, 0, 0], "inactive-healthy"),
        account([0] * 8, "inactive-manual"),
        account([0, 0], "inactive-short"),
        account([10] * 4 + [8] * 4, "watch-b"),
        account([10] * 4 + [8] * 4, "watch-a"),
        account([10] * 4 + [7, 8, 7, 8], "watch-25"),
        account([0] * 4 + [1] * 4, "manual"),
        account([1], "short"),
    ]
    assessed = assess_accounts(records)
    original = assessed.copy()
    ordered = prioritize_accounts(assessed)
    assert [result.account_id for result in ordered] == [
        "inactive-high", "inactive-watch", "inactive-healthy", "inactive-manual",
        "inactive-short", "high-70", "high-50", "watch-25", "watch-a", "watch-b",
        "manual", "short", "healthy",
    ]
    assert assessed == original
    assert prioritize_accounts(list(reversed(assessed))) == ordered
    assert prioritize_accounts([]) == []


EXPECTED_SAMPLE = [
    ("A-01", "Northwind Traders", "High Risk", 26.75, 10.5, 60.7477, 16.25, 4),
    ("A-02", "Bluepeak Corp", "Healthy", 20.75, 21.75, -4.8193, -1, 0),
    ("A-03", "Solace Digital", "Healthy", 17, 24, -41.1765, -7, 0),
    ("A-04", "Harborview Inc", "Watch", 21.5, 17.75, 17.4419, 3.75, 0),
    ("A-05", "Cascade Meridian", "High Risk", 24.25, 6.5, 73.1959, 17.75, 4),
    ("A-06", "Fresh Startup Co", "Insufficient History", None, None, None, None, None),
    ("A-07", "Choppy Retail Co", "Healthy", 19.75, 18.75, 5.0633, 1, 0),
    ("A-08", "New Signup LLC", "Insufficient History", None, None, None, None, None),
]


@pytest.mark.parametrize("expected", EXPECTED_SAMPLE, ids=[row[0] for row in EXPECTED_SAMPLE])
def test_sample_account_matches_every_documented_value(expected):
    account_id, name, status, baseline, recent, decline, absolute, low_weeks = expected
    results = {result.account_id: result for result in assess_accounts(load_accounts(DATASET))}
    result = results[account_id]
    assert result.account_name == name
    assert result.status == status
    assert result.low_usage_weeks == low_weeks
    for field, value in (
        ("baseline_average", baseline), ("recent_average", recent),
        ("percentage_decline", decline), ("absolute_decline", absolute),
    ):
        actual = getattr(result, field)
        if value is None:
            assert actual is None
        else:
            # TASKS.md records percentages rounded to four decimal places.
            assert actual == pytest.approx(value, abs=0.00005)
    assert not result.inactivity_warning
    assert result.recovery_observed == (account_id == "A-07")
    assert result.reason and result.recommended_action
    json.dumps(asdict(result), allow_nan=False)


def test_sample_totals_order_and_read_only_loading():
    original_bytes = DATASET.read_bytes()
    records = load_accounts(DATASET)
    original_records = copy.deepcopy(records)
    results = assess_accounts(records)
    assert Counter(result.status for result in results) == {
        "Healthy": 3, "Watch": 1, "High Risk": 2, "Insufficient History": 2,
    }
    assert sum(result.inactivity_warning for result in results) == 0
    assert [result.account_id for result in prioritize_accounts(results)] == [
        "A-05", "A-01", "A-04", "A-06", "A-08", "A-07", "A-02", "A-03",
    ]
    assert records == original_records
    assert DATASET.read_bytes() == original_bytes

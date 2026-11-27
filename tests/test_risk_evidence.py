"""The dashboard receives the very same condition results used by the engine."""

import pytest

from churn_utils import assess_account


@pytest.mark.parametrize(
    "history,status,conditions",
    [
        ([90] * 4 + [63] * 4, "High Risk", [True, True, True]),
        ([20] * 4 + [14, 14, 14, 18], "Watch", [False, True, True]),
        ([2] * 4 + [1] * 4, "Watch", [True, False, True]),
        ([10] * 4 + [0, 0, 8, 8], "Watch", [True, True, False]),
        ([10] * 8, "Healthy", [False, False, False]),
        ([10] * 4 + [12] * 4, "Healthy", [False, False, False]),
        ([0] * 8, "Manual Review", []),
        ([0, 0], "Insufficient History", []),
    ],
)
def test_engine_exposes_exact_condition_results_without_new_rules(history, status, conditions):
    result = assess_account({
        "account_id": "example", "account_name": "Example", "plan_tier": "Growth",
        "weekly_logins": history,
    })
    assert result.status == status
    assert [met for met, _ in result.high_risk_conditions] == conditions
    if conditions:
        assert [label for _, label in result.high_risk_conditions] == [
            "percentage decline >= 30%", "absolute decline >= 2", "low-usage weeks >= 3",
        ]

"""Validated loading and explainable V1 churn-risk rules, with no UI dependencies.

Positive percentage decline means falling usage. Histories are assumed to
contain consecutive, completed weeks, ordered oldest to newest.
"""

import json
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Literal, TypedDict


class DataLoadError(ValueError):
    """A file could not be read as a UTF-8 JSON document."""


class DataValidationError(ValueError):
    """Parsed data does not meet the account schema."""


class Account(TypedDict):
    account_id: str
    account_name: str
    plan_tier: str
    weekly_logins: list[int]


RiskStatus = Literal[
    "Healthy", "Watch", "High Risk", "Insufficient History", "Manual Review"
]


@dataclass(frozen=True, init=False)
class RiskRules:
    """Fixed V1 defaults; user-configurable thresholds are outside this phase."""

    minimum_history: int = 8
    baseline_window: int = 4
    recent_window: int = 4
    watch_threshold_pct: int = 15
    high_risk_threshold_pct: int = 30
    low_usage_threshold_pct: int = 70
    sustained_low_weeks: int = 3
    minimum_absolute_decline: int = 2
    inactivity_weeks: int = 2


RULES = RiskRules()


@dataclass(frozen=True)
class RiskAssessment:
    account_id: str
    account_name: str
    plan_tier: str
    history_length: int
    baseline_average: float | None
    recent_average: float | None
    absolute_decline: float | None
    percentage_decline: float | None
    low_usage_threshold: float | None
    low_usage_weeks: int | None
    status: RiskStatus
    inactivity_warning: bool
    recovery_observed: bool
    reason: str
    recommended_action: str
    # (met, description) pairs from the exact comparisons used to classify.
    high_risk_conditions: tuple[tuple[bool, str], ...] = ()


def _validate_history(value: object, location: str) -> list[int]:
    if not isinstance(value, list):
        raise DataValidationError(f"{location}: expected a list of login counts.")
    for index, count in enumerate(value):
        # bool is a subclass of int, but is not a valid login observation.
        if type(count) is not int or count < 0:
            raise DataValidationError(
                f"{location}[{index}]: expected a non-negative integer (not boolean)."
            )
    return value.copy()


def _validate_account(value: object, index: int) -> Account:
    location = f"accounts[{index}]"
    if not isinstance(value, dict):
        raise DataValidationError(f"{location}: expected an account object.")
    for field in ("account_id", "account_name", "plan_tier"):
        text = value.get(field)
        if not isinstance(text, str) or not text.strip():
            raise DataValidationError(f"{location}.{field}: expected a nonblank string.")
    account_id = value["account_id"]
    if account_id != account_id.strip():
        raise DataValidationError(
            f"{location}.account_id: surrounding whitespace is not allowed."
        )
    return Account(
        account_id=account_id,
        account_name=value["account_name"].strip(),
        plan_tier=value["plan_tier"].strip(),
        weekly_logins=_validate_history(
            value.get("weekly_logins"), f"{location}.weekly_logins"
        ),
    )


def validate_accounts(data: object) -> list[Account]:
    """Validate a parsed JSON root and return independent, normalized records.

    Unknown fields are ignored. Fail on the first invalid record, using only
    its zero-based index and field in the error; never return partial results.
    """
    if not isinstance(data, dict):
        raise DataValidationError("dataset: expected an object containing accounts.")
    records = data.get("accounts")
    if not isinstance(records, list) or not records:
        raise DataValidationError("accounts: expected a nonempty list.")
    accounts = []
    seen_ids = set()
    for index, record in enumerate(records):
        account = _validate_account(record, index)
        if account["account_id"] in seen_ids:
            raise DataValidationError(f"accounts[{index}].account_id: duplicate ID.")
        seen_ids.add(account["account_id"])
        accounts.append(account)
    return accounts


def _reject_json_constant(_value: str) -> None:
    # Python's JSON decoder otherwise accepts nonstandard NaN/Infinity tokens.
    raise DataLoadError("Invalid JSON: NaN and Infinity are not permitted.")


def load_accounts(path: str | Path) -> list[Account]:
    """Read UTF-8 JSON and validate every account before returning any data."""
    try:
        with open(path, encoding="utf-8") as source:
            data = json.load(source, parse_constant=_reject_json_constant)
    except json.JSONDecodeError as error:
        raise DataLoadError(
            f"Invalid JSON at line {error.lineno}, column {error.colno}."
        ) from None
    except UnicodeDecodeError:
        raise DataLoadError("The dataset must be UTF-8 encoded JSON.") from None
    except OSError:
        raise DataLoadError(
            "Cannot read the dataset. Check that the file exists and is readable."
        ) from None
    return validate_accounts(data)


def _window_averages(history: list[int]) -> tuple[Fraction, Fraction]:
    """Called only after confirming eight weeks; older observations are ignored."""
    baseline = history[-RULES.minimum_history:-RULES.recent_window]
    recent = history[-RULES.recent_window:]
    # Exact fractions prevent a 70% boundary from drifting below an integer.
    return (
        Fraction(sum(baseline), RULES.baseline_window),
        Fraction(sum(recent), RULES.recent_window),
    )


def compute_trend_pct(weekly_logins: list[int]) -> float | None:
    """Return positive percentage DECLINE, or None for short/zero-baseline data.

    This deliberately replaces the starter's negative-decline convention and
    arbitrary window parameter. Use assess_account for a complete assessment.
    """
    history = _validate_history(weekly_logins, "weekly_logins")
    if len(history) < RULES.minimum_history:
        return None
    baseline, recent = _window_averages(history)
    if baseline == 0:
        return None
    return float((baseline - recent) / baseline * 100)


def _classify(
    decline: Fraction, absolute: Fraction, low_weeks: int
) -> tuple[RiskStatus, str, tuple[tuple[bool, str], ...]]:
    conditions = (
        (decline >= RULES.high_risk_threshold_pct,
         f"percentage decline >= {RULES.high_risk_threshold_pct}%"),
        (absolute >= RULES.minimum_absolute_decline,
         f"absolute decline >= {RULES.minimum_absolute_decline}"),
        (low_weeks >= RULES.sustained_low_weeks,
         f"low-usage weeks >= {RULES.sustained_low_weeks}"),
    )
    if all(met for met, _ in conditions):
        return "High Risk", "All High Risk conditions met: " + "; ".join(
            label for _, label in conditions
        ) + ".", conditions
    if decline >= RULES.watch_threshold_pct:
        unmet = "; ".join(label for met, label in conditions if not met)
        return "Watch", (
            f"Decline meets the {RULES.watch_threshold_pct}% Watch threshold. "
            f"High Risk conditions not met: {unmet}."
        ), conditions
    return "Healthy", (
        f"Decline is below {RULES.watch_threshold_pct}%; no significant decline "
        "under these rules. Healthy does not guarantee customer satisfaction."
    ), conditions


def _recommended_action(status: RiskStatus, inactivity: bool, recovery: bool) -> str:
    actions = {
        "Healthy": "Continue regular monitoring.",
        "Watch": "Check customer engagement and investigate the decline.",
        "High Risk": "Prioritize customer outreach.",
        "Insufficient History": "Monitor customer onboarding.",
        "Manual Review": "Investigate usage history manually.",
    }
    action = actions[status]
    if inactivity:
        action += " Contact the customer and verify usage tracking."
    if recovery:
        action += " Continue monitoring before removing the warning."
    return action


def _assess_validated(account: Account) -> RiskAssessment:
    history = account["weekly_logins"]
    inactivity = len(history) >= RULES.inactivity_weeks and all(
        count == 0 for count in history[-RULES.inactivity_weeks:]
    )
    baseline = recent = absolute = decline = low_threshold = None
    low_weeks = None
    recovery = False
    high_risk_conditions = ()

    if len(history) < RULES.minimum_history:
        status = "Insufficient History"
        reason = (
            f"Only {len(history)} completed weeks are available; "
            f"{RULES.minimum_history} are required for standard assessment."
        )
    else:
        baseline, recent = _window_averages(history)
        absolute = baseline - recent
        low_threshold = baseline * Fraction(RULES.low_usage_threshold_pct, 100)
        low_weeks = sum(count <= low_threshold for count in history[-RULES.recent_window:])
        evidence = (
            f"Baseline average {float(baseline):.2f}; recent average {float(recent):.2f}; "
            f"absolute decline {float(absolute):.2f}. "
            f"{low_weeks}/{RULES.recent_window} recent weeks at or below "
            f"{float(low_threshold):.2f} logins ({RULES.low_usage_threshold_pct}% of baseline). "
        )
        if baseline == 0:
            status = "Manual Review"
            activity = (
                "Activity has resumed during the recent period."
                if recent > 0 else "No activity was recorded in either comparison period."
            )
            reason = evidence + "Baseline is zero; percentage decline is undefined. " + activity
        else:
            decline = absolute / baseline * 100
            status, classification_reason, high_risk_conditions = _classify(
                decline, absolute, low_weeks
            )
            reason = evidence + f"Percentage decline {float(decline):.2f}%. " + classification_reason
            earlier_recent = Fraction(sum(history[-4:-2]), 2)
            latest_recent = Fraction(sum(history[-2:]), 2)
            recovery = decline > 0 and latest_recent > earlier_recent
            if recovery:
                reason += (
                    f" Recovery observed: the latest two-week average "
                    f"({float(latest_recent):.2f}) exceeds the preceding two-week average "
                    f"({float(earlier_recent):.2f}); the risk status still applies."
                )

    if inactivity:
        reason += (
            f" Inactivity warning: the latest {RULES.inactivity_weeks} weeks "
            "both recorded zero logins, independently of the risk status."
        )

    return RiskAssessment(
        account_id=account["account_id"],
        account_name=account["account_name"],
        plan_tier=account["plan_tier"],
        history_length=len(history),
        baseline_average=float(baseline) if baseline is not None else None,
        recent_average=float(recent) if recent is not None else None,
        absolute_decline=float(absolute) if absolute is not None else None,
        percentage_decline=float(decline) if decline is not None else None,
        low_usage_threshold=float(low_threshold) if low_threshold is not None else None,
        low_usage_weeks=low_weeks,
        status=status,
        inactivity_warning=inactivity,
        recovery_observed=recovery,
        reason=reason,
        recommended_action=_recommended_action(status, inactivity, recovery),
        high_risk_conditions=high_risk_conditions,
    )


def assess_account(account: object) -> RiskAssessment:
    """Validate and assess one account without mutating its input."""
    return _assess_validated(_validate_account(account, 0))


def assess_accounts(accounts: object) -> list[RiskAssessment]:
    """Validate a complete account list, then assess it in source order."""
    validated = validate_accounts({"accounts": accounts})
    return [_assess_validated(account) for account in validated]


def flag_at_risk(account: object) -> bool:
    """Convenience helper: True only for High Risk under all three V1 conditions.

    Inactivity is separate; use assess_account to avoid losing that warning.
    The starter's configurable window and negative threshold are removed.
    """
    return assess_account(account).status == "High Risk"


def prioritize_accounts(assessments: list[RiskAssessment]) -> list[RiskAssessment]:
    """Return a new, deterministically ordered list using the agreed priorities."""
    remaining_ranks = {
        "Watch": 1, "Manual Review": 2, "Insufficient History": 3, "Healthy": 4
    }

    def priority_key(result: RiskAssessment) -> tuple:
        urgent = result.inactivity_warning or result.status == "High Risk"
        return (
            0 if urgent else remaining_ranks[result.status],
            not result.inactivity_warning if urgent else False,
            result.status != "High Risk" if urgent else False,
            result.percentage_decline is None,
            -result.percentage_decline if result.percentage_decline is not None else 0,
            result.account_id,
        )

    return sorted(assessments, key=priority_key)

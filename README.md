# Vantage Retain

An explainable, rule-based customer disengagement detector. The validated
JSON loader and pure Python risk engine are implemented. The Streamlit
dashboard, uploads, exports, and Azure deployment are not implemented yet.

## Environment and tests

Use **Python 3.12**; this phase is verified on Windows with Python 3.12.3.
From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pip check
```

Activation is optional: these commands use the environment's interpreter
directly, so no PowerShell execution-policy change is needed. If activated,
`python -m pytest` runs the same suite. On macOS/Linux, use
`.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.

`requirements.txt` pins the three direct application dependencies, Streamlit,
Pandas, and Plotly. `requirements-dev.txt` includes those plus Pytest. These
are direct-dependency pins, not a complete transitive dependency lockfile.
The engine itself imports only the standard library and needs no API keys,
network access, model, or database. `.venv` is local and ignored by Git.

## Use the engine

Run this Python code from the repository root (or pass an absolute data path):

```python
from dataclasses import asdict
from churn_utils import load_accounts, assess_accounts, prioritize_accounts

accounts = load_accounts("account_usage.json")
assessments = assess_accounts(accounts)
for result in prioritize_accounts(assessments):
    print(result.account_name, result.status, result.percentage_decline)
    print(result.reason)
    print(result.recommended_action)

# Ordinary dictionaries are ready for a future Pandas table or JSON report.
rows = [asdict(result) for result in assessments]
```

| Function | Contract |
|---|---|
| `load_accounts(path)` | Read UTF-8 JSON, validate all accounts, return normalized copies |
| `validate_accounts(data)` | Validate a parsed JSON root without filesystem access |
| `assess_account(account)` | Validate one account and return a `RiskAssessment` |
| `assess_accounts(accounts)` | Validate the entire list first, then return assessments in source order |
| `prioritize_accounts(assessments)` | Return a new sorted list without changing the input |
| `compute_trend_pct(weekly_logins)` | Return positive percentage decline, or `None` if unavailable |
| `flag_at_risk(account)` | Return whether all High Risk conditions hold; warnings remain separate |

The last two functions retain the starter's names, with corrected behavior.
`compute_trend_pct` now uses **positive decline**, the opposite of the starter's
sign convention. Both helpers use the fixed V1 rules; their old `window` and
negative-threshold parameters have been removed. Prefer the full assessment
API so short history, manual review, and inactivity are not lost in a boolean.

Catch `DataLoadError` for unreadable files, malformed JSON, or invalid UTF-8;
catch `DataValidationError` for schema and value problems. Both subclass
`ValueError`. Errors do not echo customer names, IDs, paths, or payloads.
No partial batch results are returned when any record fails validation.

## Input contract

The root must be an object containing a nonempty `accounts` list. Each account
must contain nonblank string `account_id`, `account_name`, and `plan_tier`
fields and a list `weekly_logins`.

- IDs are case-sensitive, unique, and must not have surrounding whitespace.
- Names and plans are trimmed for display. Unknown fields are ignored.
- Counts must be non-negative integers. Booleans, nulls, strings, floats
  (including `1.0`), and negative values are rejected, even in older weeks.
- Histories may be empty. The dataset itself may not be empty.
- Histories are preserved in source order. Missing values are never filled.
- Error locations use zero-based record/observation indices.
- Nonstandard JSON `NaN` and `Infinity` tokens are rejected.

The loader returns copied records and histories. Assessment and sorting do
not mutate caller data or write to the source file.

## How assessment works

First check whether the latest two observations are both zero. This warning
is independent of status, including for new accounts and zero baselines.

Fewer than eight weeks means **Insufficient History**. Otherwise compare the
previous four weeks (`history[-8:-4]`) with the latest four (`history[-4:]`).
Older weeks are validated but excluded from risk calculations.

- Absolute decline = baseline average - recent average.
- Percentage decline = absolute decline / baseline average * 100.
- Count recent weeks at or below 70% of the baseline average.

A zero baseline gives **Manual Review** with no percentage decline. For a
positive baseline, **High Risk** requires decline >= 30%, absolute decline
>= 2, and at least three low-usage weeks. Otherwise decline >= 15% gives
**Watch**, and lower decline gives **Healthy**. Plan tier has no effect.

`RULES` is an immutable standard-library configuration record with fixed V1
defaults. Fractions keep internal threshold comparisons exact; returned
metrics are floats, and explanation text rounds them for readability.
Unavailable metrics are `None` and should be displayed as N/A in a future UI.
Zero-baseline accounts still have computable averages, absolute decline, and
low-usage metrics; only percentage decline is undefined.

Recovery means a positive baseline, an overall decline, and a higher average
in the last two weeks than in the preceding two recent weeks. It is an uptick
indicator and never removes the underlying status or inactivity warning.
Resumed activity after a zero baseline is described separately in the reason.

Priority ordering follows the agreed contract:

1. High Risk or inactivity-warning accounts first. Within this group,
   inactivity comes first, then High Risk.
2. Remaining accounts: Watch, Manual Review, Insufficient History, Healthy.
3. Break remaining ties by descending percentage decline, unavailable values
   last, then account ID for stable ordering.

Every assessment includes evidence and the status's recommended action.
Inactivity adds an instruction to contact the customer and verify tracking;
recovery adds continued monitoring advice.

## Bundled-data expectations

| Customer | Status | Decline | Recovery |
|---|---|---:|---|
| Northwind Traders | High Risk | 60.7477% | No |
| Bluepeak Corp | Healthy | -4.8193% | No |
| Solace Digital | Healthy | -41.1765% | No |
| Harborview Inc | Watch | 17.4419% | No |
| Cascade Meridian | High Risk | 73.1959% | No |
| Fresh Startup Co | Insufficient History | N/A | No |
| Choppy Retail Co | Healthy | 5.0633% | Yes |
| New Signup LLC | Insufficient History | N/A | No |

No bundled account has an inactivity warning. Totals are 3 Healthy, 1 Watch,
2 High Risk, 2 Insufficient History, and 0 Manual Review. Tests verify all
documented averages, declines, low-week counts, statuses, and priority order.

## Limits and remaining work

Login counts show engagement, not confirmed churn. Holidays and tracking
issues can affect the results. There are no dates to verify consecutive
weeks or freshness, no renewal dates, and no confirmed churn outcomes to
validate the thresholds. Stable low usage and gradual decline may escape
the rules. Healthy does not guarantee satisfaction; recovery does not prove
retention. Real customer use requires additional security controls.

See `SOLUTION_DESIGN.md` for the design and `TASKS.md` for verified progress.
There is currently no `app.py` or application startup command. Frontend work,
operational logging, public-demo data verification, and deployment remain
separate tasks.

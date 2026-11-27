# Vantage Retain implementation plan

## Current scope and completed setup

`SOLUTION_DESIGN.md` defines the intended V1 behavior. Initial planning is
complete. The user has now authorized steps 1-3, focused automated tests,
and the proposed validation, priority, and recovery contracts below.
The validated loader and core risk engine are implemented and verified.
The frontend and Azure deployment remain outside the current phase.

- [x] Read every existing project file: `SOLUTION_DESIGN.md`,
  `account_usage.json`, and `churn_utils.py`.
- [x] Review the starter against the design and check supplied-data outcomes
  with a temporary, read-only Python calculation.
- [x] Create `AGENTS.md`, this implementation plan, and `.gitignore`.

The repository initially contained only those three supplied files, apart
from Git metadata. This phase adds the test suite, pinned dependency files,
README, and an ignored local `.venv`, and improves `churn_utils.py`.
There is still no dashboard or deployment configuration.

### Verification recorded for the engine phase

- Python 3.12.3; Streamlit 1.47.1, Pandas 2.2.3, Plotly 7.2.0, Pytest 9.2.0.
- `.venv/Scripts/python.exe -m pytest`: **131 passed** (full existing suite).
- `.venv/Scripts/python.exe -m pip check`: **No broken requirements found**.
- Dependency imports and basic Pandas/Plotly smoke checks passed; the pinned
  requirement files resolve against the installed environment.
- All eight supplied accounts match every expected metric and status below.
- The engine also ran with `python -S`, with third-party packages unavailable.
- Dataset SHA-256 before and after implementation is unchanged:
  `2ffb9482e5101e1c346a856ae6474a4ff6a721d7fae83bb574a5e3011ce65b7b`.
- Step 4 checks completed as part of the requested focused engine tests;
  later frontend, deployment, and optional-feature checks remain pending.

## Original starter-code findings

This table records the initial review. Engine-related gaps are now addressed
by the completed tasks below; product/UI gaps remain future work.

| Area | Original behavior | Required change |
|---|---|---|
| JSON loading | `load_accounts` returns `data.get("accounts", [])` without validation | Validate root and account schema; distinguish missing/empty datasets from valid input |
| Errors | File, JSON, shape, and arithmetic errors propagate directly | Provide actionable validation/load errors and handle them at the UI boundary |
| History length | Computes averages over whatever slices exist | Require eight observations before standard assessment |
| Partial windows | Fresh Startup Co is flagged from a one-week baseline | Return Insufficient History for its five observations |
| Empty windows | New Signup LLC and an empty history raise `ZeroDivisionError` | Handle short/empty histories without computing standard trend metrics |
| Zero baseline | Returns `0.0`, even when activity resumes | Return Manual Review with undefined percentage decline and an explanation |
| Sign convention | Negative trend means decline; flag threshold defaults to -30% | Adopt positive percentage decline consistently, updating callers and tests together |
| Risk result | Returns a single boolean | Return all five design statuses, metrics, warning flags, reasons, and actions |
| High Risk | Checks percentage change alone | Also require minimum absolute decline and sustained low usage |
| Inactivity/recovery | Neither is represented | Add independent inactivity and an explicitly defined recovery indicator |
| Validation | No duplicate-ID, field, history, or login-value checks | Reject invalid records instead of coercing missing values to zero |
| Parameters | Arbitrary `window` values can give empty or unequal slices | Keep V1 windows fixed at four; validate configuration if customization is later enabled |
| Product layers | No dashboard, prioritization, charts, tests, or operations documentation | Deliver these in the staged plan below |

The existing JSON loader and adjacent-window calculation are useful starting
points. Preserve their simple structure where appropriate, but do not preserve
incorrect behavior or the ambiguous boolean assessment contract. There are no
in-repository callers of these helpers beyond the starter's own function call.

## Verified sample-data expectations

Values below use only the latest eight weeks. Percentages are rounded here
for readability; the implementation must compare unrounded values.

| ID | Customer | Baseline avg | Recent avg | Decline % | Absolute decline | Low weeks | Expected status |
|---|---|---:|---:|---:|---:|---:|---|
| A-01 | Northwind Traders | 26.75 | 10.50 | 60.7477 | 16.25 | 4 | High Risk |
| A-02 | Bluepeak Corp | 20.75 | 21.75 | -4.8193 | -1.00 | 0 | Healthy |
| A-03 | Solace Digital | 17.00 | 24.00 | -41.1765 | -7.00 | 0 | Healthy |
| A-04 | Harborview Inc | 21.50 | 17.75 | 17.4419 | 3.75 | 0 | Watch |
| A-05 | Cascade Meridian | 24.25 | 6.50 | 73.1959 | 17.75 | 4 | High Risk |
| A-06 | Fresh Startup Co | N/A | N/A | N/A | N/A | N/A | Insufficient History |
| A-07 | Choppy Retail Co | 19.75 | 18.75 | 5.0633 | 1.00 | 0 | Healthy |
| A-08 | New Signup LLC | N/A | N/A | N/A | N/A | N/A | Insufficient History |

Expected dashboard totals: **8 accounts: 3 Healthy, 1 Watch, 2 High Risk,
2 Insufficient History, 0 Manual Review, and 0 inactivity warnings**.

Actual engine results match these values. Under the finalized recovery
contract, Choppy Retail Co also has `recovery_observed=True` (19 versus 18.5
logins across the two recent halves) while remaining Healthy. All other
recovery flags are false. Actual priority order is A-05, A-01, A-04, A-06,
A-08, A-07, A-02, A-03.

The sample does not exercise zero baselines, inactivity, invalid data, exact
thresholds, or all sustained-decline boundaries. Additional test fixtures are
required; the supplied dataset alone is not adequate verification.

## Implementation sequence

### 1. Establish contracts and minimal runtime setup

Design references: sections 2-7, 12.

- [x] Select and document a supported Python version. Record tested versions
  of Streamlit, Pandas, and Plotly in `requirements.txt`, and Pytest in
  `requirements-dev.txt`. Do not add other direct dependencies without need.
- [x] Keep `churn_utils.py` as the reusable engine and use
  `tests/test_churn_utils.py` for core automated coverage. Adding `app.py`
  is deferred to step 5, as requested for this implementation phase.
- [x] Define one standard-library configuration representation with the exact
  design defaults: 8 history weeks, 4+4 windows, 15% Watch, 30% High Risk,
  70% low-usage cutoff, 3 low weeks, absolute decline 2, inactivity 2 weeks.
- [x] Define an assessment record containing account identity and plan,
  history length, baseline/recent averages, absolute/percentage decline,
  low-usage cutoff/count, status, inactivity, recovery, reason, and action.
  Use `None` for unavailable metrics and render it as N/A, never zero or NaN.
- [x] Record the decisions below before coding their behavior. The user
  explicitly accepted these V1 refinements for this implementation phase.

Finalized validation contract: the JSON root is an object with a nonempty
`accounts` list. Each record has nonblank string `account_id`, `account_name`,
and `plan_tier`, plus a list `weekly_logins`. Reject surrounding whitespace in
IDs rather than silently changing identity; require unique IDs. Other text
may be trimmed for display. Accept extra fields without using them. Validate
the entire dataset and reject it on error rather than silently dropping rows.
Error messages identify a record index and field without echoing customer data.

Finalized priority ordering: first accounts with High Risk or an inactivity
warning, then Watch, Manual Review, Insufficient History, and Healthy.
Within the first group, inactivity precedes no inactivity, then High Risk
precedes other statuses. Within remaining ties, sort by descending percentage
decline with unavailable values last, then account ID for determinism.
This prioritizes inactivity even on short-history or zero-baseline accounts.

Finalized recovery indicator: for a valid eight-week assessment with a positive
baseline and an overall decline, show recovery when the average of the last
two weeks exceeds the average of the preceding two recent weeks. This is an
observed uptick only; it never clears risk or inactivity. Document this choice
because the design requests recovery visibility without supplying a formula.

Acceptance: contracts and conventions are recorded, dependencies remain
minimal, and the engine can be imported without UI initialization.

### 2. Implement validated loading

Design references: sections 2, 5, 6, 10, 12. Depends on step 1.

- [x] Separate UTF-8 file/JSON loading from validation of parsed data.
- [x] Handle missing/unreadable files, malformed or empty JSON, wrong root
  types, absent/empty accounts, non-object records, and missing/wrong fields.
- [x] Reject duplicate IDs and null, boolean, negative, fractional, or string
  login observations. Validate old observations too, not just the last eight.
- [x] Accept empty histories and valid zero counts. Do not pad, interpolate,
  or coerce missing values. Preserve the supplied chronological order.
- [x] Add focused Pytest cases for these conditions and useful error messages.

Acceptance: invalid input fails clearly before analysis; the original eight
accounts load unchanged; an empty history remains valid account data.

### 3. Implement the pure risk engine and explanations

Design references: sections 3-5, 7, 9. Depends on steps 1-2.

- [x] Compute independent inactivity whenever at least two observations exist.
- [x] Apply insufficient-history precedence before attempting any averages.
- [x] Compute full baseline and recent windows; return Manual Review for zero
  baseline with percentage decline unset. Explain resumed activity separately
  from continued inactivity.
- [x] For a positive baseline, calculate decline metrics and inclusive
  low-usage counts, then apply High Risk, Watch, and Healthy in that order.
- [x] Add the documented recovery indicator without altering classification.
- [x] Generate explanations showing relevant thresholds and actual evidence,
  including which High Risk conditions were not met for Watch accounts.
- [x] Map each status to the design's next action; add inactivity outreach
  and recovery monitoring advice without hiding the underlying assessment.
- [x] Test every assessment branch before connecting the UI.

Acceptance: all sample expectations match; short history and zero baselines
are safe; risk calculations have no Streamlit/Pandas/Plotly dependency.

### 4. Complete rule and boundary verification

Design reference: section 11. Depends on step 3.

- [x] Test stable/increasing, moderate/severe decline, a temporary drop,
  sustained decline, recovery, and small absolute changes at low usage.
- [x] Test lengths 0, 1, 2, 5, 7, 8, and greater than 8; prove older valid
  weeks do not change the latest-eight-week calculation.
- [x] Test zero baseline with resumed activity, all-zero history, and positive
  baseline with zero recent usage, including low baselines that fail the
  minimum absolute-decline requirement.
- [x] Test exactly 15% and 30% decline and values on both sides, absolute
  decline exactly 2 and just below, counts exactly on the 70% cutoff, and
  two versus three versus four low-usage weeks.
- [x] Test each High Risk condition failing independently while the others
  pass; test inactivity alongside every status where feasible.
- [x] Assert exact statuses/counts and approximate numeric metrics with
  `pytest.approx`; verify explanations and actions agree with the metrics.
- [x] Add the eight supplied accounts as regression expectations; verify that
  plan tier does not affect classification and inputs are not mutated.
- [x] Run `python -m pytest` and resolve failures before dashboard integration.

Acceptance: all tests pass and independently cover the rules, not just the
sample data or implementation details.

### 5. Build the Streamlit dashboard

Design references: sections 6, 8, 9. Depends on step 4.

- [ ] Load the bundled JSON through the validated loader and build a Pandas
  table from engine assessments. Keep business rules out of the UI.
- [ ] Show total accounts, all five status counts, and a separate inactivity
  warning count. Warning counts overlap statuses and must be labeled as such.
- [ ] Implement the documented priority order and show name, ID, plan,
  baseline/recent averages, percentage decline, status, and warning indicators.
- [ ] Let the user select an account and view its complete history in Plotly,
  with baseline/recent periods and low-usage threshold identified when valid.
- [ ] Use relative week numbers, not invented calendar dates. For histories
  shorter than eight weeks, do not imply a valid standard comparison period.
- [ ] Show explanations, sustained low-usage counts, inactivity/recovery,
  and recommended actions. Display unavailable metrics as N/A.
- [ ] Handle load/validation failures with a useful Streamlit message and
  stop analysis cleanly instead of showing stale results or a traceback.
- [ ] Manually verify counts, ordering, account selection, chart windows,
  explanations, and representative error states; rerun core tests if changed.

Acceptance: the bundled dataset produces the documented totals and every
account has an understandable individual assessment.

### 6. Document and verify operation

Design references: sections 10-14. Depends on step 5.

The engine-phase README already covers environment setup, tests, engine API,
and the rules. The application startup and end-to-end checks below remain
pending because no frontend has been implemented.

- [ ] Write `README.md` covering environment creation, dependency installation,
  `python -m streamlit run app.py`, and `python -m pytest`.
- [x] Document input schema, rules/sign convention, sample outcomes, priority
  and recovery decisions, and known limitations.
- [ ] Add minimal operational logging without account details or raw payloads.
- [ ] Verify a clean environment can install recorded dependencies, run tests,
  launch the app, and reload the bundled dataset after restart.
- [ ] Check that only synthetic data is used for any public demonstration and
  that no secrets or customer-specific logs are committed.

Acceptance: a new developer can reproduce the local demo using only the
documented stack and bundled JSON, without API credentials or services.

### 7. Prepare the eventual Azure demonstration

Design references: sections 7, 11, 12. Depends on step 6.

- [ ] Document deployment of the same single Streamlit application to one
  Azure service, its startup command, port configuration, and restart behavior.
- [ ] Prepare only deployment configuration actually required by the selected
  service; do not add an Azure SDK or mandatory API integration to the app.
- [ ] When deployment is requested and target/access are available, deploy and
  verify loading, counts, charts, error behavior, and restart recovery there.

Acceptance: a deployed demo, if requested, matches the locally verified
behavior. Provisioning, spending, and public deployment are outside this
initial planning task; lack of an Azure target does not block local completion.

## Optional work after the core is complete

Design reference: section 8. These items are not core acceptance requirements.

- [ ] Add bounded JSON uploads using the same validator; document concrete
  file-size/record limits, keep data temporary, and test rejection/reset paths.
- [ ] Add search/filter controls with clearly labeled filtered versus total
  counts and an understandable empty-results state.
- [ ] Add CSV export with formula-safe text fields and tests for malicious
  leading characters, quoting, and unavailable values.
- [ ] Add configurable thresholds only with coherent bounds and tests;
  preserve V1 defaults and keep window/minimum-history relationships valid.
- [ ] Add historical replay using prefixes of history only, so each simulated
  assessment cannot see later weeks; report relative week indices.

## Limitations to retain in the product documentation

Login counts cannot distinguish disengagement from holidays, tracking errors,
or other causes. The data has no calendar dates, renewal dates, or confirmed
churn outcomes; missing weeks and freshness cannot be verified. Averaging
and sustained-decline rules can delay warnings, gradual decline can escape
thresholds, and stable low usage can remain Healthy. Thresholds need business
validation. Recovery is descriptive, not proof of retention. Real customer
use requires authentication, authorization, and secure storage beyond this demo.

Do not implement future databases, CRM integrations, notifications, scheduled
ingestion, ML, or external APIs as part of this plan's V1 application work.

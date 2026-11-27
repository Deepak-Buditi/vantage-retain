# Repository guidance

## Purpose and scope

Vantage Retain is an explainable, rule-based early-warning dashboard for
customer disengagement. It does not estimate churn probability or establish
that a customer will leave.

- Read `SOLUTION_DESIGN.md` before changing business behavior. It is the
  authoritative V1 design; `TASKS.md` maps it to implementation steps.
- The initial setup delivers only this file, `TASKS.md`, and `.gitignore`.
  Application implementation starts only when the user requests it.
- Preserve the supplied design, dataset, and starter code during planning.
- Use Python, Streamlit, Pandas, Plotly, and Pytest. Use the Python standard
  library for JSON, validation helpers, configuration, and logging.
- Do not add machine learning, external APIs, databases, background services,
  or unnecessary dependencies. Future ideas in the design are not V1 scope.

## Implementation structure

The planned structure extends the existing `churn_utils.py`; the other files
listed below will be added during implementation:

- `churn_utils.py`: improve the starter loader and implement validation,
  pure usage calculations, classification, explanations, and recommendations.
- `app.py`: Streamlit presentation, Pandas result tables, and Plotly charts.
- `tests/test_churn_utils.py`: Pytest coverage of validation and business rules.
- `requirements.txt` and `requirements-dev.txt`: minimal, recorded dependency
  versions, with Pytest kept in development dependencies.
- `README.md`: installation, execution, testing, rules, and limitations.

Keep the engine independent of Streamlit, Pandas, Plotly, and filesystem
side effects apart from the explicit loader. Prefer simple functions and
standard-library data structures over additional layers or frameworks.

## Business rules that must be preserved

1. Input histories run oldest to newest. Assume completed consecutive weeks;
   the source has no dates with which to verify that assumption.
2. Validate input before analysis. Missing data is never zero activity.
3. Determine inactivity independently: the latest two available weeks must
   both be zero. Fewer than two observations cannot establish this warning.
4. Fewer than eight observations, including an empty history, means
   `Insufficient History`. Do not classify partial comparison windows.
5. Use only the latest eight observations for standard assessment:
   `history[-8:-4]` is baseline and `history[-4:]` is recent usage.
6. A zero baseline means `Manual Review`; percentage decline is unavailable,
   not zero. Inactivity can still apply.
7. Absolute decline is baseline average minus recent average. Percentage
   decline is absolute decline divided by baseline average times 100.
   Positive percentages mean decline; negative percentages mean growth.
8. A low-usage week is at or below 70% of baseline average. Count these weeks
   in the latest four observations.
9. `High Risk` requires percentage decline >= 30%, absolute decline >= 2,
   and at least three low-usage weeks. All three conditions are required.
10. Otherwise, decline >= 15% means `Watch`; lower decline means `Healthy`.
    Compare unrounded metrics; round only for display.
11. Subscription plan does not influence classification. Inactivity and
    recovery indicators must not overwrite the standard risk status.
12. Explain results with the actual metrics and rule conditions. Make clear
    that Healthy is not a guarantee of customer satisfaction.

Recovery detection and priority tie-breaking follow the finalized contracts
in `SOLUTION_DESIGN.md` and `TASKS.md`. Preserve the existing tested behavior;
presentation and deployment changes must not introduce different rules.

## Data handling and security

- Validate the JSON root, accounts list, account fields, unique IDs, and
  every login observation, including observations outside the analysis window.
- Reject null, negative, fractional, string, and boolean login counts.
  Python booleans must not pass an integer check.
- Accept an empty history as insufficient history; reject an empty dataset.
- Show useful validation errors without displaying raw payloads or stack
  traces in the dashboard. Avoid customer information in operational logs.
- Keep secrets, local credentials, and temporary customer uploads out of Git.
  Use only synthetic data for a public demo; verify provenance before release.
- If uploads are added, enforce size and record limits and keep data temporary.
- If CSV export is added, neutralize spreadsheet formulas in text fields.
- Do not send customer data to external services. Real customer use requires
  security controls beyond the demonstration application.

## Verification and completion

- Implement the engine and its meaningful Pytest coverage before the UI.
- Cover exact boundaries, invalid input, history lengths, zero baseline,
  inactivity, sustained decline, and all supplied account expectations.
- Once tests exist, run `python -m pytest`. Once the app exists, manually
  verify it with `python -m streamlit run app.py`.
- For UI changes, check metrics, sorting, explanations, charts, and graceful
  error handling; use real engine outputs rather than duplicated UI rules.
- Do not introduce test frameworks, browser automation, or infrastructure
  solely for this small application without a demonstrated need.
- Update `TASKS.md` as work is completed and document relevant decisions and
  limitations. Report what changed, validation performed, and any remaining
  work without claiming planned checks have already run.


## Engineering Guidelines

- Keep the code simple, readable and easy to explain.
- Use descriptive function and variable names.
- Add short comments explaining important business decisions.
- Avoid unnecessary abstractions and complex design patterns.
- Never hardcode results for the supplied customer accounts.
- Test each module before integrating it with other modules.
- Preserve the original seed dataset.
- Do not modify business rules without explicit approval.
- Do not claim functionality that has not been implemented.
- Prioritize a working, tested and deployed application
  over optional features.

# Vantage Retain — Solution Design

**Vantage Retail Systems · Churn Risk Flagging · V1**
Condensed design for a one-to-two-page review; setup and operations are in README.md.

## 1. Purpose and scope

Help Customer Success identify disengagement early from weekly login history,
understand the evidence, and prioritize outreach. This is an explainable,
rule-based warning system, not a churn probability model. Python 3.12,
Streamlit, Pandas, Plotly, and Pytest provide a single small application.
There is no ML, external API, database, or automated customer decision-making.

## 2. Input contract

UTF-8 JSON contains a nonempty `accounts` list. Each record requires a unique,
case-sensitive `account_id`, nonblank `account_name` and `plan_tier`, and a
`weekly_logins` list. IDs cannot have surrounding whitespace; display names
and plans are trimmed. Extra fields are ignored. Validate the entire dataset
before assessment, including older observations; reject duplicate IDs and
null, boolean, negative, floating-point, or string login counts. Never replace
missing values with zero. Empty histories are valid; empty/malformed datasets
produce actionable errors without partial results.

Histories are oldest to newest and assumed consecutive, completed weeks.
Zero means recorded inactivity. Without dates, freshness and missing weeks
cannot be independently verified. Subscription plan is informational only.

## 3. Risk rules and edge cases

Require **eight weeks** for standard assessment. Use only the latest eight:
the previous four (`history[-8:-4]`) form the baseline, and the latest four
(`history[-4:]`) form the recent period. Compare their average weekly logins:

- **Absolute decline:** baseline average minus recent average.
- **Percentage decline:** absolute decline / baseline average × 100.
  Positive means decline; negative means growth.
- **Low usage:** a recent week at or below 70% of baseline average.
  Sustained low usage means at least three of the recent four weeks.

| Status | Rule, in decision order | Customer Success action |
|---|---|---|
| Insufficient History | Fewer than eight weeks, including empty history | Monitor onboarding |
| Manual Review | Full history but baseline average is zero | Investigate usage manually |
| High Risk | Decline ≥30%, absolute decline ≥2, and ≥3 low-usage weeks; all required | Prioritize outreach |
| Watch | Decline ≥15% without all High Risk conditions | Investigate engagement decline |
| Healthy | Decline <15%, including stable/growing usage | Continue monitoring |

Boundaries are inclusive. Compare exact internal values; round only for
display. Short histories have no standard metrics. A zero baseline has no
percentage decline, even when activity resumes; other computable metrics
remain available. Positive baseline with zero recent usage gives 100%
decline, but still must satisfy every High Risk condition.

**Inactivity:** the latest two observations are both zero. This independent
warning also applies to short histories and zero baselines; fewer than two
observations cannot establish it. Recommend contact and tracking verification.

**Recovery:** with a full assessment, positive baseline, and overall decline,
the latest two-week average exceeds the preceding two-week average within
the recent period. Continue monitoring. Recovery and inactivity never replace
or clear the calculated status; recovery is not proof of retention.

## 4. Customer workflow

Prioritize accounts with High Risk or inactivity, with inactivity first and
then High Risk within that group. Remaining groups are Watch, Manual Review,
Insufficient History, and Healthy. Break remaining ties by descending
percentage decline, unavailable declines last, then account ID.

Show portfolio totals for all statuses plus a separate, overlapping inactivity
count. Search and status/plan filters narrow the priority list, not portfolio
totals. Selecting an account shows complete history using relative week
numbers, valid comparison periods, the low-usage cutoff, metrics, condition
outcomes, explanations, warnings, and the recommended action. N/A never means
zero. Healthy does not guarantee satisfaction.

## 5. Architecture and implementation

`JSON → validation → pure risk engine → assessments → dashboard`

`churn_utils.py` owns validation, exact calculations, classification, condition
evidence, recommendations, and priority ordering. `app.py` handles Streamlit
interactions; `dashboard_view.py` handles Pandas tables and Plotly charts.
The UI consumes engine outputs without repeating rules. The light, wide
layout emphasizes legibility, clear status text, and separate evidence rows.
Streamlit simplifies delivery at the cost of UI flexibility; JSON avoids
infrastructure but offers no persistent risk history.

## 6. Security, reliability, and deployment

Validate inputs, avoid customer payloads in logs, retain CORS/XSRF protection,
disable static file serving and telemetry, and suppress browser exception
details. No credentials are required. Keep secrets, environments, logs, and
build artifacts out of Git; package only approved runtime files. Data loads
relative to `app.py` when selected, and is revalidated on interactions. Failed loads
show a clear error without stale assessments.

New sessions start without data or analytics. Users explicitly choose the
bundled sample or upload JSON. Uploads use the same validator
and engine, with limits of 5 MB (5,242,880 bytes) and 10,000 accounts. Uploaded
data stays in session memory without disk storage or shared caches. Source
changes reset filters; removal clears analysis and Change Dataset returns to
the initial unselected screen. Display the
active source and warn that public-demo uploads must contain synthetic data only.

Target one Azure App Service Linux application using Python 3.12, source-build
installation from pinned runtime requirements, and headless Streamlit on
`0.0.0.0:8000`. Azure deployment has not been performed. Public demonstrations
require confirmed synthetic data; real customer use requires authentication,
authorization, HTTPS, and appropriate access/storage controls.

## 7. Verification, trade-offs, and limitations

Pytest covers invalid input, exact boundaries, independent High Risk conditions,
short/zero histories, inactivity, recovery, prioritization, and UI interactions.
Expected sample results: Northwind Traders and Cascade Meridian High Risk;
Harborview Inc Watch; Bluepeak Corp, Solace Digital, and Choppy Retail Co
Healthy; Fresh Startup Co and New Signup LLC Insufficient History. There are
no inactivity warnings; Choppy shows recovery. Actual checks and remaining
browser/Linux/Azure verification are recorded in TASKS.md.

Averages and sustained-decline checks reduce temporary-drop warnings but can
delay detection. Absolute decline protects low-volume accounts from exaggerated
percentage warnings. Login counts cannot explain holidays, seasonality,
tracking failures, or intent. Gradual decline and stable low activity can
escape thresholds; no dates, renewal information, or confirmed churn outcomes
are available. Thresholds require business validation. Custom exports,
threshold controls, replay, CRM integration, and richer data are future work.

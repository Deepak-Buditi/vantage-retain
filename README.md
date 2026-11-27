# Vantage Retain

An explainable, rule-based customer disengagement dashboard. The validated
JSON loader, pure Python risk engine, and Streamlit frontend are implemented.
Azure App Service deployment preparation is complete locally; no Azure
resources have been created and no deployment has been performed. Session-only
JSON uploads are supported. Configurable thresholds, historical replay, and custom CSV export remain
outside the current scope.

## Environment and tests

Use **Python 3.12**. Checks recorded here ran on Windows with Python 3.12.3;
Linux/Oryx execution is a remaining release check.
From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pip check
```

On Linux, use a new Linux environment; never copy the Windows `.venv`:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest
python -m pip check
```

Production installs only `requirements.txt`. Its complete direct runtime
dependencies are Streamlit 1.47.1, Pandas 2.2.3, and Plotly 7.2.0; Pytest is
development-only. Their transitive dependencies are resolved by pip on the
target OS. No Gunicorn, Flask, Azure SDK, or additional framework is needed.

Activation is optional: these commands use the environment's interpreter
directly, so no PowerShell execution-policy change is needed. If activated,
`python -m pytest` runs the same suite. On macOS/Linux, use
`.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.

`requirements.txt` pins the three direct application dependencies, Streamlit,
Pandas, and Plotly. `requirements-dev.txt` includes those plus Pytest. These
are direct-dependency pins, not a complete transitive dependency lockfile.
The engine itself imports only the standard library and needs no API keys,
network access, model, or database. `.venv` is local and ignored by Git.

## Run the dashboard

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`).
Stop the server with Ctrl+C. With the environment activated, the equivalent
command is `python -m streamlit run app.py`.

For the deployment startup check, activate the environment and run exactly:

```bash
python -m streamlit run app.py --server.address=0.0.0.0 --server.port=8000 --server.headless=true
```

Use `http://localhost:8000` locally. `0.0.0.0` is the listening address, not a
browser destination. This command must start in the extracted project root;
the JSON and stylesheet paths themselves are resolved relative to `app.py`.

The dashboard opens with its title, a short description, and two explicit
choices: **Use Sample Dataset** and **Upload JSON Dataset**. Neither is selected
automatically. No data is loaded or assessed, and no metrics, customer tables,
charts, or classifications appear until you select a source with valid data.
The sample path is resolved relative to `app.py`, not the working directory.
Start from the repository root to load the project theme and upload limit in
`.streamlit/config.toml` as well.

### Upload a dataset

This public demo is intended for **synthetic data only**. Do not upload real
customer or confidential information. The dashboard displays this warning.

1. Click **Use Sample Dataset** to analyze the bundled eight accounts, or click
   **Upload JSON Dataset** and select a UTF-8 `.json` file. Choosing upload
   clears any previous analysis immediately; results appear only after the
   file passes validation.
2. The limits are **5 MB (5,242,880 bytes)** and **10,000 account records**,
   inclusive. Files must follow the input contract below. For example:

   ```json
   {"accounts": [{"account_id": "demo-01", "account_name": "Example Company", "plan_tier": "Demo", "weekly_logins": [10, 10, 10, 10, 5, 5, 5, 5]}]}
   ```

3. The current source and uploaded filename appear above the portfolio.
   The existing validator checks every account before the unchanged engine
   assesses it. Metrics, table, filter options, customer views, charts,
   explanations, and actions all use the selected dataset.
4. Invalid files show a clear error and no partial or previous results.
   Choose another file or explicitly click **Use Sample Dataset**.
   Removing the file clears the analysis and waits for another upload.
5. Click **Change Dataset** to clear the selected source and return to the
   initial selection screen. No dataset is selected automatically afterward.
   Changing sources clears search, filters, and customer selection to avoid
   stale selections. The sample and upload buttons also allow direct switching.

Uploaded bytes are held in server memory by Streamlit for the user's session;
they are not saved to disk, cached across users, or included in application
logs. The filename is displayed as text, never used as a filesystem path.
Session data is temporary: a new session or server restart starts unselected.
There is no durable upload storage or guarantee of retention across refreshes.
The original sample file is never overwritten. Streamlit's upload-size setting
and application byte/record checks both enforce limits; deployment must retain
the supplied `.streamlit/config.toml`.

- Portfolio cards show total accounts, all five classifications, and the
  independent inactivity-warning count. These totals remain portfolio-wide.
- Search by name or ID, combine status and plan filters, or reset filters.
  The list reports the number visible out of the full portfolio and retains
  the engine's priority ordering. An empty result has no stale customer view.
- Select a visible customer for the complete Plotly usage history, relative
  week numbers, baseline/recent shading, and the engine's low-usage threshold.
  Short histories have no comparison shading; empty histories show a message.
- Metrics display unavailable values as N/A. Status badges, warning messages,
  recovery indicators, condition results, explanations, and actions use
  the engine's assessment; the UI does not calculate risk.
- Open **How risk is assessed** in the header for the methodology and limitations.
- Load and validation errors stop the assessment and offer a retry. No
  partial or stale account results are displayed after a failed reload.

`app.py` handles the Streamlit layout and interactions. `dashboard_view.py`
contains formatting, filtering, Pandas table styling, and Plotly presentation.
`assets/dashboard.css` and `.streamlit/config.toml` provide the light/navy
theme. No new dependencies were added for the frontend.

The readability pass targets 94% of desktop width, a compact portfolio summary,
34px title, 24-26px section headings, 18px prose, 15px supporting text, and
30-34px metric values. The native theme root is 19px so Streamlit's canvas
table cells render at approximately 16.6px; rows are 48px high. This preserves
native table sorting and resizing without trying to resize canvas text with
CSS. The stylesheet uses named component hooks and app-owned container keys,
without generated CSS class names, positional selectors, or new frameworks.

Customer metrics now appear in one row above a prominent recommended action.
The classification section shows separate Actual / Required / Result rows
from the existing assessment, with the complete reason retained under
**Full engine explanation**. Chart ticks are 15px, axis titles 16px, and the
baseline/recent periods have explicit week-range labels. The tested engine
and dataset were not changed during this presentation pass.

## Frontend verification

The complete suite passes **207 tests**: the unchanged 131 core-engine tests,
24 original Streamlit AppTest cases, 8 engine condition-evidence cases,
25 upload parser/limit cases, and 19 source-selection/upload dashboard cases.
The tests exercise summary counts, priority order, filters/reset, selection
persistence, N/A display, chart data and period boundaries, special states,
failure/retry behavior, and file resolution from another working directory.
Temporary test datasets cover empty history, zero baseline, and inactivity;
the original dataset is unchanged.

A local headless Streamlit process was started successfully: its health
endpoint returned `200 / ok` and its root page returned HTTP 200. The process
was stopped after the check. `pip check` reported no broken requirements.

These checks do not include a real-browser visual review, mobile layout,
keyboard traversal, or mouse hover/zoom verification. Browser-control tools
were unavailable in this session. Plotly specifications and Streamlit widget
interactions were verified programmatically; visual browser QA remains pending.
After the readability pass, the full suite again passed all 163 cases and an
additional AppTest walkthrough selected every account to check its displayed
metrics and condition results. The native theme loaded successfully, and a
fresh local server again passed the health and root-page HTTP checks. Actual
pixel sizing and layout at 100% browser zoom still require browser review.

## Prepare and deploy to Azure App Service

These instructions target the **built-in Linux / Python 3.12 runtime**, not a
custom container. Azure commands below are for a later authorized deployment
to an existing app; none were executed during preparation.

### Build a source-only package

From the repository root, with the Python environment active:

```bash
python scripts/package_app.py
python -m zipfile -l dist/vantage-retain.zip
```

The package contains exactly eight runtime files, at the archive root:

```text
app.py
churn_utils.py
dashboard_view.py
dataset_upload.py
account_usage.json
requirements.txt
assets/dashboard.css
.streamlit/config.toml
```

The explicit allowlist includes the hidden theme/security config and excludes
`.git`, environments, secrets, credentials, tests, logs, and temporary files.
`dist/` is ignored. Rebuild after any runtime change. The script packages the
current working files, so it also works before they have been committed.
For a later Git-based deployment, review and commit the application files
first; the current frontend includes files not yet tracked in Git. No commit
was created as part of this preparation.

### Configure an existing Azure app

1. Verify Python 3.12 availability in the target subscription/environment:
   `az webapp list-runtimes --os linux --output table`. Select **Linux**,
   **Code**, and **Python 3.12**. Set the startup command to the exact command
   above. Do not rely on Flask/Django autodetection for Streamlit.
2. Set `SCM_DO_BUILD_DURING_DEPLOYMENT=true` so Azure installs the runtime
   requirements on Linux. Keep `requirements.txt` at the package root.
   Oryx may run the built app from `APP_PATH` under `/tmp`; do not hardcode
   `/home/site/wwwroot` in application paths.

   These settings follow [Microsoft's Python runtime and build guidance](https://learn.microsoft.com/en-us/azure/app-service/configure-language-python).
3. Leave `WEBSITE_RUN_FROM_PACKAGE` unset. Python ZIP deployment requires
   source-build automation rather than the read-only run-from-package mode.
   [Microsoft's Python ZIP limitation](https://learn.microsoft.com/en-us/azure/app-service/deploy-run-package).
4. Set `STREAMLIT_BROWSER_SERVER_ADDRESS` to the app's actual public hostname
   without a URL scheme and `STREAMLIT_BROWSER_SERVER_PORT=443`. Keep CORS and
   XSRF enabled. For a custom domain, use that hostname and verify its origin
   is allowed; do not resolve origin errors by disabling protections.
   Streamlit supports these environment overrides through its
   [configuration conventions](https://docs.streamlit.io/develop/concepts/configuration/options).
5. Enable HTTPS Only and an appropriate minimum TLS version; use Always On
   if the selected plan supports it. Begin with one application instance.
   Before scaling, verify session affinity and a shared cookie secret stored
   in App Service settings, never in source. See [App Service configuration](https://learn.microsoft.com/en-us/azure/app-service/configure-common).
6. Streamlit needs WebSockets. Linux App Service enables them automatically;
   the Windows `webSocketsEnabled` switch does not apply. The startup listener
   uses port 8000; confirm the target built-in runtime routes to that port.
   `WEBSITES_PORT` is a custom-container setting, not needed for this route.
   [App Service Linux FAQ](https://learn.microsoft.com/en-us/troubleshoot/azure/app-service/faqs-app-service-linux-new).
7. Require access controls for real customer data. Until data provenance is
   confirmed, do not expose the supplied dataset as an anonymous public demo.

After configuration, the following Bash commands deploy to the **existing**
app. Replace the placeholders and sign in with an appropriately scoped Azure
identity only when deployment is authorized:

```bash
resource_group="your-existing-resource-group"
app_name="your-existing-app-name"
az webapp config set --resource-group "$resource_group" --name "$app_name" --linux-fx-version "PYTHON|3.12" --startup-file "python -m streamlit run app.py --server.address=0.0.0.0 --server.port=8000 --server.headless=true"
az webapp config appsettings set --resource-group "$resource_group" --name "$app_name" --settings SCM_DO_BUILD_DURING_DEPLOYMENT=true
az webapp deploy --resource-group "$resource_group" --name "$app_name" --src-path dist/vantage-retain.zip --type zip
```

The ZIP deployment command and remote build behavior are documented in the
[Microsoft Python deployment quickstart](https://learn.microsoft.com/en-us/azure/app-service/quickstart-python).

### Verify after a future deployment

- Inspect deployment/build logs for successful installation and the correct
  startup command. A default Azure landing page is not application success.
- Check HTTPS, the root page, and `/_stcore/health`; configure that path in
  App Service Health check if appropriate. This is process health, not proof
  that the JSON is valid or the dashboard rendered. [Health check guidance](https://learn.microsoft.com/en-us/azure/app-service/monitor-instances-health-check).
- Verify a real browser's WebSocket connection and all eight customer views,
  filters, reset, selection, metrics, chart hover/zoom, evidence, and actions.
- Restart the app, reconnect, and confirm the initial screen has no selection.
  Explicitly choose the sample and verify the same eight results. Per-browser
  selections are temporary; they are not saved.
- Retain the previous reviewed source ZIP for rollback. Redeploy that package
  and repeat validation if a release fails; no rollback was needed or tested
  against Azure in this preparation.

## Basic security and reliability review

| Check | Actual result / remaining limit |
|---|---|
| Input and failures | Full-dataset validation, no partial results, safe load errors, generic operational logs; verified by tests |
| Browser protections | CORS/XSRF explicitly enabled; static file serving and telemetry disabled; detailed browser exceptions suppressed |
| Data access | No authentication/authorization is implemented in the app; target access controls are required before real customer use |
| File paths | JSON and CSS use `Path(__file__).resolve().parent`; test from another working directory passes |
| Runtime dependencies | Manifest covers every direct third-party application import; `pip check` passes |
| Repository hygiene | Current tracked/nonignored source and the existing commit history checked for excluded paths and common credential patterns; none found |
| Deployment package | Eight approved runtime files only, ZIP integrity checked; no environment, secrets, logs, or tests included |
| Startup/restart | Exact requested command passed twice from an independently extracted ZIP; HTTP health/page checks and live WebSocket rendering returned correct portfolio counts |
| Persistence | Uploads remain in session memory; no user-data writes, shared data cache, or external storage; new sessions start with no selection |
| Limits | No comprehensive secret scanner, CVE audit, penetration test, load test, Linux/Oryx run, Azure deployment, or real-browser visual review was performed |

`pip check` verifies installed dependency consistency, not security advisories.
The pinned direct requirements are not a complete transitive lockfile; Linux
builds must be revalidated with the resolved versions before release. Pattern
checks cannot guarantee the absence of every possible secret. Azure publish
profiles, private keys, local secrets, environments, caches, archives, and
temporary files are excluded by `.gitignore` and/or the package allowlist.

Latest verification results: **207 tests passed**, `pip check` reported **No
broken requirements found**, and all eight classifications remain correct.
The startup/restart checks used Windows Python 3.12.3, the current environment's
dependencies, and the extracted runtime package; they were not fresh Linux
installations. No Linux runner, browser-control tool, or Azure target was
available. Confirm synthetic data provenance and complete Linux/Azure/browser
validation before treating this as a verified public deployment.

Upload coverage includes 25 parser/limit cases and 19 dashboard cases, including
the initial no-load/no-assessment state, explicit sample selection, waiting for
upload, replacement, invalid files, removal, reset from every source state,
switching, and separate sessions. AppTest
cannot drive the native file chooser in this Streamlit version: upload tests
inject real `UploadedFile` values into the widget boundary, then exercise the
actual parser, engine, other controls, and dashboard rendering. Native uploader
configuration is tested separately. A live local HTTP/WebSocket probe verified
the initial unselected screen, explicit sample selection (eight accounts),
switching to upload with no results, a valid native upload (one High Risk
account), invalid replacement hiding analytics, and Change Dataset returning
to the initial screen. Reopening upload showed no previously selected file.
XSRF remained enabled; health and root returned HTTP 200. Captured logs
contained neither the test customer name nor filename. The probe server was
stopped afterward.
Browser file selection, drag/drop, and visual behavior remain manual QA;
protocol checks do not claim browser coverage.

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
Unavailable metrics are `None` and are displayed as N/A in the dashboard.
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
`high_risk_conditions` exposes `(met, description)` pairs from the exact
comparisons already used in classification, so the UI can display each
condition without reimplementing it. The tuple is empty for insufficient
history or a zero baseline, where standard classification is not evaluated.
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
Linux/Azure verification, visual browser QA, and public-demo data provenance
remain open. Dataset-load and unexpected assessment failures log only generic
operational messages, with no customer payloads or tracebacks.

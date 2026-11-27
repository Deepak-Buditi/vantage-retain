# Vantage Retain implementation plan

## Current scope and completed setup

`SOLUTION_DESIGN.md` defines the intended V1 behavior. Initial planning is
complete. The validated loader and core risk engine are implemented and
verified using the finalized contracts below. The user has now authorized
step 5 and search/status/plan filtering. The Streamlit frontend is implemented
and verified programmatically; real-browser visual QA remains pending.
Azure App Service preparation is now authorized and complete locally; actual
Azure resource creation/deployment and other optional features remain outside
this phase. Bounded session-only JSON uploads are now authorized and implemented.
Explicit data selection now replaces automatic sample loading: new sessions
start without a dataset or analytics.
Linux/Azure and visual browser validation are still pending.

- [x] Read every existing project file: `SOLUTION_DESIGN.md`,
  `account_usage.json`, and `churn_utils.py`.
- [x] Review the starter against the design and check supplied-data outcomes
  with a temporary, read-only Python calculation.
- [x] Create `AGENTS.md`, this implementation plan, and `.gitignore`.

The repository initially contained only those three supplied files, apart
from Git metadata. This phase adds the test suite, pinned dependency files,
README, and an ignored local `.venv`, and improves `churn_utils.py`.
Step 5 adds the dashboard, presentation helpers, theme, and frontend tests.
Deployment preparation adds a source-only package builder and documented
Linux/Python 3.12 App Service settings; no Azure resources were created.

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
  subsequent frontend verification is recorded separately below.

### Verification recorded for the frontend phase

- Full suite: **163 passed** (131 unchanged engine tests, 24 Streamlit AppTest
  cases, and 8 engine condition-evidence cases).
- The original engine test file and bundled dataset are unchanged. Existing
  risk calculations, classifications, priority rules, and recommendations
  are unchanged; assessments now also expose the existing High Risk condition
  results so the frontend never repeats classification logic.
- Verified portfolio counts, prioritized table values, N/A formatting,
  combined search/status/plan filters, reset, empty results, selection
  persistence, complete chart histories, comparison boundaries, and threshold
  values using Streamlit's built-in AppTest and emitted Plotly specifications.
- Temporary datasets verified empty/short history, zero baseline, inactivity,
  load/validation errors, stale-result clearing, and retry recovery.
- A local Streamlit process started successfully; health returned HTTP 200
  with `ok`, and the root page returned HTTP 200. The owned process was stopped.
- `pip check` passed. No dependency versions or dependencies were changed.
- No browser-control tool was available. Pixel-level appearance, mobile
  layout, keyboard traversal, and actual Plotly mouse interaction have not
  been manually verified. The manual browser task below remains unchecked.

## Presentation readability pass

The subsequent readability redesign changes only presentation, frontend test
assertions for the new evidence layout, and documentation. The risk engine,
original dataset, and original core test file retain their pre-redesign hashes.

- [x] Replace the desktop width cap with a 94% wide layout, reduce excess
  spacing, and use dark text on white/light-grey backgrounds.
- [x] Configure a 34px title, 24-26px section headings, 18px prose, 15px
  supporting text, and 30-34px metric values. Use the supported native theme
  scale for inputs, selectors, and the canvas table (0.875 × 19 = 16.625px).
- [x] Compact secondary portfolio metrics into one horizontal summary row;
  place methodology in a header popover and Reset alongside the filters.
- [x] Keep the native sortable/resizable priority table, with 48px rows,
  readable status text, and consistent red/amber/green/neutral colors.
- [x] Display the five customer metrics together, make the recommended
  action prominent, and replace the default classification paragraph with
  an Actual / Required / Result evidence table. Results come directly from
  the existing engine; the complete explanation remains in an expander.
- [x] Use 15px chart ticks, 16px axis titles, 14px legend text, explicit
  baseline/recent week-range labels, and the actual low-usage cutoff label.
- [x] Run the complete suite after the redesign: **163 passed**. Update only
  frontend assertions affected by replacing evidence markup with a table;
  preserve all core risk tests and business expectations.
- [x] Select all eight accounts through AppTest and verify displayed metrics,
  engine explanations, and condition outcomes. Results remain 2 High Risk,
  1 Watch, 3 Healthy, and 2 Insufficient History. Inactivity remains absent;
  Choppy Retail Co retains its recovery indicator and Healthy status.
- [x] Verify the native theme configuration loads and the local Streamlit
  process serves health `200 / ok` and root HTTP 200; stop the test server.
- [ ] Visually review the redesigned dashboard at 100% browser zoom across
  desktop/mobile sizes, including contrast, actual rendered sizing, keyboard
  navigation, and chart interaction. No browser-control tool was available;
  this remains manual QA, not a claimed result of AppTest or HTTP checks.

## Azure deployment preparation review

- [x] Review runtime dependencies: the three direct imports are covered by
  `requirements.txt`; no Azure SDK, web framework, or dependency was added.
- [x] Run the full existing Pytest suite: **163 passed** on Windows/Python
  3.12.3. Run `pip check`: **No broken requirements found**.
- [x] Verify existing frontend behavior through the 24 AppTest cases and
  confirm all eight bundled-account expectations through the engine suite.
  Browser layout and mouse interaction remain a separate manual check.
- [x] Preserve the risk engine and original dataset byte-for-byte; verify
  the dataset and stylesheet resolve relative to the application file.
- [x] Build and inspect `dist/vantage-retain.zip` using the explicit seven-file
  allowlist in `scripts/package_app.py`, including `.streamlit/config.toml`.
- [x] Run the exact requested startup command against the extracted archive
  twice on port 8000. Health `200 / ok`, HTTP page `200`, and a live WebSocket
  app-render check all pass, including the correct counts after restart.
  This reused the current Windows dependencies, not a fresh Linux environment.
- [x] Review current tracked/nonignored source and the one existing commit
  for excluded file paths and common credential patterns: none found. Check
  ignore rules for secrets, environments, publish profiles, keys, and temp
  files. No new Git commit was created; the archive excludes such files.
- [x] Complete the basic security/reliability review: retain CORS/XSRF,
  disable static serving/telemetry, suppress browser exception details, and
  log generic load/validation failures without customer payloads.
- [x] Document installation, startup, testing, packaging, Azure configuration,
  remote source-build requirements, verification, and limitations in README.
- [x] Condense SOLUTION_DESIGN.md to a roughly 920-word one-to-two-page review
  scope while preserving all finalized rules and important trade-offs.
- [ ] Run a fresh Linux/Python 3.12 dependency install and repeat tests,
  startup, and restart checks. Docker is unavailable and WSL is not installed
  on this workstation; no Linux execution is claimed.
- [ ] Confirm the supplied data is synthetic and appropriate for public
  demonstration; configure target authentication/access controls as needed.
- [ ] Perform an authorized Azure deployment and verify Oryx build, runtime
  availability, HTTPS, WebSocket behavior, logs, and restart recovery there.

No resources were created, no Azure settings were changed, and nothing was
uploaded. A dependency vulnerability audit and comprehensive secret scan were
not performed; `pip check` and pattern checks do not provide those guarantees.

## Session-only JSON dataset uploads

Historical upload-phase verification; the initial sample default and restore
flow below are superseded by the explicit-selection behavior recorded next.

- [x] Default to the bundled sample; add a native single-file JSON uploader,
  current-source indicator, restore button, and synthetic-data-only warning.
- [x] Enforce inclusive limits of 5 MB (5,242,880 bytes) and 10,000 accounts.
  Configure Streamlit's upload limit and independently check bytes/records
  before analysis in `dataset_upload.py`.
- [x] Decode UTF-8 JSON and reuse `validate_accounts` and the existing risk
  engine. Reject malformed, excessive, or invalid data with useful messages;
  never display partial or stale results after a failed replacement.
- [x] Drive totals, priority tables, filter options, customer selection,
  charts, evidence, and actions from the active dataset. Reset selections
  when switching sources; removal or restore returns to the original sample.
- [x] Keep uploaded bytes in Streamlit session memory, with no disk writes,
  shared data cache, customer logs, or new dependencies. Never use uploaded
  filenames as paths. Verify independent sessions through AppTest.
- [x] Add 25 parser/limit cases and 12 dashboard cases. Full suite:
  **200 passed** on Windows/Python 3.12.3, including all previous 163 cases
  and all eight sample-account expectations. Risk engine and original dataset
  remain byte-for-byte unchanged.
- [x] Update README with usage, schema example, limits, session lifetime,
  privacy behavior, and verification limitations. Include `dataset_upload.py`
  in the runtime package allowlist.
- [x] Rebuild and validate the eight-file runtime ZIP. Run `pip check`:
  **No broken requirements found**.
- [x] Start the local server on port 8000: health **200 / ok**, root **200**.
  Verify a native HTTP upload with XSRF enabled and live WebSocket renders:
  eight sample accounts -> one synthetic High Risk account with 50% decline
  -> restore callback returns eight sample accounts and a fresh uploader.
  Captured server logs contain neither the test customer name nor filename.
  Stop the probe server; no upload file was written to disk.
- [ ] Perform real-browser upload/drag-drop, rejection, replacement, restore,
  and separate-browser-session checks. AppTest supplies real UploadedFile
  objects at the widget boundary because its native file chooser is unsupported;
  it verifies downstream behavior. The separate live protocol probe above
  verifies a native upload/restore flow, not browser file-picker behavior.

## Explicit data selection before analysis

- [x] Open with title, description, synthetic-data warning, and two explicit
  buttons: Use Sample Dataset and Upload JSON Dataset. Neither is preselected.
  Do not load or assess any dataset before selection; verify this with spies.
- [x] Show analytics only after sample selection or successful upload
  validation. While awaiting an upload, show no metric cards, tables, charts,
  customer filters, classifications, or methodology popover.
- [x] Clear old results immediately when changing to upload, replacing a file
  with invalid JSON, or removing a file. Never fall back to sample implicitly.
- [x] Add a prominent Change Dataset button that returns to the initial
  screen from sample, valid upload, invalid upload, and waiting-upload states.
  Discard the old uploader selection and reset filters/customer selection.
- [x] Preserve temporary session isolation, existing limits/validation,
  professional dashboard presentation, and all risk-engine behavior.
- [x] Adapt existing dashboard tests to explicitly select sample data and add
  seven selection/reset cases. Complete suite: **207 passed** on Windows with
  Python 3.12.3; all eight sample-account results remain correct.
- [x] Update README and design notes for explicit selection, clearing,
  switching, removal, and session lifetime.
- [x] Verify the running server through native HTTP uploads and WebSocket
  renders: initial unselected -> sample eight -> upload waiting -> valid upload
  one High Risk -> invalid replacement with no analytics -> Change Dataset
  unselected -> fresh upload waiting. Health **200 / ok**, root **200**;
  XSRF remained enabled and captured logs excluded the test customer name and
  filename. Stop the test server afterward.
- [x] Rebuild and validate the eight-file runtime ZIP with the updated app;
  no Azure deployment was performed.
- [ ] Complete real-browser file-picker, drag/drop, visual, and keyboard QA.
  AppTest checks behavior and chart specifications, not pixel-level rendering.

## Original starter-code findings (historical)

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

Design references: sections 2, 3, 5, 6 of the condensed design.

- [x] Select and document a supported Python version. Record tested versions
  of Streamlit, Pandas, and Plotly in `requirements.txt`, and Pytest in
  `requirements-dev.txt`. Do not add other direct dependencies without need.
- [x] Keep `churn_utils.py` as the reusable engine and use
  `tests/test_churn_utils.py` for core automated coverage. `app.py` was added
  in step 5 after the engine phase was complete.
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

Design references: sections 2, 6. Depends on step 1.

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

Design references: sections 3, 4. Depends on steps 1-2.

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

Design reference: section 7. Depends on step 3.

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

Design references: sections 4, 5. Depends on step 4.

- [x] Load the bundled JSON through the validated loader and build a Pandas
  table from engine assessments. Keep business rules out of the UI.
- [x] Show total accounts, all five status counts, and a separate inactivity
  warning count. Warning counts overlap statuses and must be labeled as such.
- [x] Implement the documented priority order and show name, ID, plan,
  baseline/recent averages, percentage decline, status, and warning indicators.
- [x] Let the user select an account and view its complete history in Plotly,
  with baseline/recent periods and low-usage threshold identified when valid.
- [x] Use relative week numbers, not invented calendar dates. For histories
  shorter than eight weeks, do not imply a valid standard comparison period.
- [x] Show explanations, sustained low-usage counts, inactivity/recovery,
  and recommended actions. Display unavailable metrics as N/A.
- [x] Handle load/validation failures with a useful Streamlit message and
  stop analysis cleanly instead of showing stale results or a traceback.
- [x] Verify counts, ordering, filters, account selection, chart specifications,
  explanations, and error states through Streamlit AppTest; run the full suite
  and a local server health/page-response check.
- [ ] Complete a real-browser review of layout, mobile responsiveness,
  keyboard access, chart hover/zoom, and representative customer/error states.
  Programmatic checks passed; manual visual verification remains pending.

Acceptance: the bundled dataset produces the documented totals and every
account has an understandable individual assessment.

### 6. Document and verify operation

Design references: sections 6, 7. Depends on step 5.

The README covers environment setup, tests, engine API, rules, dashboard
startup, and the frontend verification limits. A local server smoke check
passed; a new clean-environment lifecycle check remains pending below.

- [x] Write `README.md` covering environment creation, dependency installation,
  `python -m streamlit run app.py`, and `python -m pytest`.
- [x] Document input schema, rules/sign convention, sample outcomes, priority
  and recovery decisions, and known limitations.
- [x] Add minimal operational logging without account details or raw payloads.
- [ ] Verify a clean environment can install recorded dependencies, run tests,
  launch the app, and reload the bundled dataset after restart.
- [x] Check that no secrets, environments, temporary artifacts, or
  customer-specific logs are tracked or included in the deployment archive.
- [ ] Confirm synthetic-data provenance before any public demonstration.

Acceptance: a new developer can reproduce the local demo using only the
documented stack and bundled JSON, without API credentials or services.

### 7. Prepare the eventual Azure demonstration

Design reference: section 6. Depends on step 6.

- [x] Document deployment of the same single Streamlit application to one
  Azure service, its startup command, port configuration, and restart behavior.
- [x] Prepare only deployment configuration actually required by the selected
  service; do not add an Azure SDK or mandatory API integration to the app.
- [ ] When deployment is requested and target/access are available, deploy and
  verify loading, counts, charts, error behavior, and restart recovery there.

Acceptance: a deployed demo, if requested, matches the locally verified
behavior. Provisioning, spending, and public deployment are outside this
initial planning task; lack of an Azure target does not block local completion.

## Optional work after the core is complete

Design references: sections 1, 7. These items are not core acceptance requirements.

- [x] Add bounded JSON uploads using the same validator; document concrete
  file-size/record limits, keep data temporary, and test rejection/reset paths.
- [x] Add search/filter controls with clearly labeled filtered versus total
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

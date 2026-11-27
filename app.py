"""Vantage Retain dashboard: presentation and interaction, not risk calculation."""

from collections import Counter
import logging
from pathlib import Path

import streamlit as st

from churn_utils import (
    RULES, DataLoadError, DataValidationError, RiskAssessment,
    assess_accounts, load_accounts, prioritize_accounts,
)
from dashboard_view import (
    STATUS_COLORS, condition_evidence, customer_table, filter_assessments, format_metric,
    style_customer_table, usage_chart,
)
from dataset_upload import MAX_UPLOAD_BYTES, parse_uploaded_accounts


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "account_usage.json"
LOGGER = logging.getLogger(__name__)


def render_methodology() -> None:
    with st.popover("How risk is assessed", use_container_width=True):
        st.markdown(
            f"Each account is compared with its own usage. After **{RULES.minimum_history} "
            f"completed weeks**, the previous **{RULES.baseline_window} weeks** form the "
            f"baseline and the latest **{RULES.recent_window} weeks** form the recent period. "
            "Older weeks remain visible on the chart."
        )
        st.markdown(
            "**Percentage decline** = (baseline average − recent average) / baseline average × 100. "
            "**Absolute decline** = baseline average − recent average. "
            "Positive decline means falling usage; negative decline means growth."
        )
        st.markdown(
            f"- **High Risk:** decline ≥ {RULES.high_risk_threshold_pct}%, absolute decline "
            f"≥ {RULES.minimum_absolute_decline}, and at least {RULES.sustained_low_weeks} "
            f"recent weeks at or below {RULES.low_usage_threshold_pct}% of baseline. All are required.\n"
            f"- **Watch:** decline ≥ {RULES.watch_threshold_pct}% without all High Risk conditions.\n"
            f"- **Healthy:** decline below {RULES.watch_threshold_pct}%.\n"
            f"- **Insufficient History:** fewer than {RULES.minimum_history} weeks.\n"
            "- **Manual Review:** the baseline average is zero; percentage decline is undefined."
        )
        st.markdown(
            f"**Inactivity** means the latest {RULES.inactivity_weeks} weeks both recorded zero "
            "logins, regardless of status. **Recovery** means the last two-week average is "
            "higher than the preceding two-week average within a valid assessment that "
            "still shows an overall decline. Neither indicator changes the risk status."
        )
        st.caption(
            "Priority: inactivity and High Risk first, then Watch, Manual Review, "
            "Insufficient History, and Healthy. Within the first group, inactivity comes "
            "first, then High Risk. Remaining ties use decline severity, unavailable "
            "declines last, then account ID. Plans do not affect risk. "
            "Weeks are assumed consecutive and completed; dates and freshness cannot "
            "be verified. Login activity indicates engagement, not confirmed churn."
        )


def render_summary(results: list[RiskAssessment]) -> None:
    counts = Counter(result.status for result in results)
    st.subheader("Portfolio overview")
    metrics = [
        ("Total accounts", len(results), "kpi_total"),
        ("High Risk", counts["High Risk"], "kpi_high"),
        ("Watch", counts["Watch"], "kpi_watch"),
        ("Inactivity warnings", sum(r.inactivity_warning for r in results), "kpi_inactivity"),
    ]
    for column, (label, value, key) in zip(st.columns(4), metrics):
        with column.container(key=key):
            st.metric(label, value)
    with st.container(key="secondary_summary"):
        for column, status in zip(
            st.columns(3), ("Healthy", "Insufficient History", "Manual Review")
        ):
            column.metric(status, counts[status])
    st.caption(
        "Portfolio totals stay unchanged by filters. Inactivity warnings overlap "
        "risk classifications; they are not an additional status."
    )


def reset_filters() -> None:
    st.session_state["search"] = ""
    st.session_state["status_filter"] = []
    st.session_state["plan_filter"] = []
    st.session_state.pop("selected_account_id", None)


def select_data_source(mode: str | None = None) -> None:
    """Discard the previous selection and uploader when choosing or clearing a source."""
    generation = st.session_state.get("upload_generation", 0)
    st.session_state.pop(f"dataset_upload_{generation}", None)
    st.session_state["upload_generation"] = generation + 1
    st.session_state["dataset_mode"] = mode
    st.session_state.pop("active_dataset_source", None)
    reset_filters()


def render_data_source(data_path: str | Path):
    st.warning("Public demo: use synthetic data only. Do not upload real customer or confidential data.")
    st.subheader("Select a data source")
    sample_column, upload_column, clear_column = st.columns(3)
    sample_column.button(
        "Use Sample Dataset", key="use_sample", use_container_width=True,
        on_click=select_data_source, args=("sample",),
    )
    upload_column.button(
        "Upload JSON Dataset", key="choose_upload", use_container_width=True,
        on_click=select_data_source, args=("upload",),
    )
    mode = st.session_state.get("dataset_mode")
    if mode is None:
        st.caption("No dataset selected. Choose a source to begin your analysis.")
        return None

    clear_column.button(
        "Change Dataset", key="clear_dataset", type="primary", use_container_width=True,
        on_click=select_data_source,
        help="Clear this session's selection and return to the initial screen.",
    )
    if mode == "sample":
        st.caption("Current data source: original sample dataset (account_usage.json)")
        return load_accounts(data_path)

    generation = st.session_state.get("upload_generation", 0)
    uploaded = st.file_uploader(
        "Upload a JSON dataset", type=["json"], accept_multiple_files=False,
        key=f"dataset_upload_{generation}",
        help="UTF-8 JSON; maximum 5 MB (5,242,880 bytes) and 10,000 accounts.",
    )
    st.caption(
        "Uploads stay in memory for your session only. They are not saved to disk "
        "or shared with other sessions. Removing the file clears the analysis."
    )
    source = ("upload", uploaded.file_id) if uploaded is not None else None
    if st.session_state.get("active_dataset_source") != source:
        reset_filters()
        st.session_state["active_dataset_source"] = source
    if uploaded is None:
        st.caption("No dataset selected. Upload a valid JSON file to begin your analysis.")
        return None

    st.caption("Current data source: uploaded JSON (this session only)")
    st.text(uploaded.name)
    if uploaded.size > MAX_UPLOAD_BYTES:
        raise DataValidationError("Upload exceeds the 5 MB limit (5,242,880 bytes).")
    return parse_uploaded_accounts(uploaded.getvalue(), uploaded.name)


def render_filters(results: list[RiskAssessment]) -> list[RiskAssessment]:
    search_column, status_column, plan_column, reset_column = st.columns(
        [2, 1.5, 1.5, 0.8], vertical_alignment="bottom"
    )
    search = search_column.text_input(
        "Search customers", placeholder="Customer name or account ID", key="search"
    )
    statuses = status_column.multiselect(
        "Risk status", options=list(STATUS_COLORS), placeholder="All statuses", key="status_filter"
    )
    plans = plan_column.multiselect(
        "Subscription plan", options=sorted({r.plan_tier for r in results}),
        placeholder="All plans", key="plan_filter",
    )
    reset_column.button(
        "Reset filters", key="reset_filters", on_click=reset_filters, use_container_width=True
    )
    return filter_assessments(results, search, statuses, plans)


def render_customer_detail(result: RiskAssessment, history: list[int]) -> None:
    name_column, status_column = st.columns([3, 1], vertical_alignment="center")
    name_column.subheader(result.account_name)
    badge_colors = {"High Risk": "red", "Watch": "orange", "Healthy": "green"}
    with status_column:
        st.badge(result.status, color=badge_colors.get(result.status, "gray"))
    st.caption(f"{result.account_id} • {result.plan_tier} plan • {result.history_length} weeks recorded")

    if result.status == "Insufficient History":
        st.info(
            "Insufficient history: standard comparison metrics are unavailable. "
            "The history chart still shows every recorded week."
        )
    elif result.status == "Manual Review":
        st.warning(
            "Zero baseline: percentage decline is undefined. Review the recorded "
            "activity manually; it must not be interpreted as a 0% decline."
        )
    if result.inactivity_warning:
        st.error("Inactivity warning • The latest two weeks recorded zero logins. Outreach is recommended.")
    if result.recovery_observed:
        st.info("Recovery observed • Recent usage has picked up. The current risk status still applies.")

    columns = st.columns(5)
    columns[0].metric("Percentage decline", format_metric(result.percentage_decline, "%"))
    columns[1].metric("Absolute decline", format_metric(result.absolute_decline), help="Average weekly logins lost")
    columns[2].metric(
        "Low-usage weeks",
        "N/A" if result.low_usage_weeks is None else f"{result.low_usage_weeks} / {RULES.recent_window}",
    )
    columns[3].metric("Baseline average", format_metric(result.baseline_average))
    columns[4].metric("Recent average", format_metric(result.recent_average))
    st.caption("Positive decline means lower usage; negative decline means growth. N/A means not assessable.")

    with st.container(key="next_action"):
        st.markdown("**Recommended next action**")
        st.info(result.recommended_action)

    trend_column, explanation_column = st.columns([1.4, 1], gap="medium")
    with trend_column:
        with st.container():
            st.subheader("Weekly engagement")
            if history:
                st.plotly_chart(
                    usage_chart(history, result), use_container_width=True, theme=None,
                    key=f"usage_{result.account_id}",
                    config={"displaylogo": False, "scrollZoom": False},
                )
                st.caption(
                    "Relative weeks, not calendar dates. Blue shading: baseline. "
                    "Green shading: recent. Dashed line: low-usage threshold. "
                    "Comparison markers require a full baseline."
                )
            else:
                st.info("No login history recorded for this account.")
    with explanation_column:
        with st.container(key="evidence"):
            st.subheader("Why this classification")
            if result.high_risk_conditions:
                st.table(condition_evidence(result))
                st.markdown(
                    f"**Low-usage cutoff:** {format_metric(result.low_usage_threshold)} "
                    f"logins/week ({RULES.low_usage_threshold_pct}% of baseline)."
                )
                st.caption(
                    f"High Risk requires all three conditions. Watch starts at "
                    f"{RULES.watch_threshold_pct}% decline. Results use exact engine values; "
                    "displayed numbers are rounded."
                )
            else:
                st.caption("Not evaluated: a full comparison with a positive baseline is required.")
                st.markdown(
                    f"**History available:** {result.history_length} weeks. "
                    f"**Required:** {RULES.minimum_history} completed weeks."
                )
            if result.status == "Healthy":
                st.caption("Healthy means no significant decline under these rules, not guaranteed satisfaction.")
            with st.expander("Full engine explanation"):
                st.write(result.reason)


def main(data_path: str | Path = DATA_PATH) -> None:
    st.set_page_config(page_title="Vantage Retain", page_icon="📊", layout="wide")
    st.html(f"<style>{(ROOT / 'assets' / 'dashboard.css').read_text(encoding='utf-8')}</style>")
    with st.container(key="dashboard"):
        render_dashboard(data_path)


def render_dashboard(data_path: str | Path) -> None:
    title_column, methodology_column = st.columns([3, 1], vertical_alignment="center")
    title_column.title("Vantage Retain")
    st.write("Understand customer engagement, review risk evidence, and prioritize outreach.")

    # Uploaded bytes belong to the session's widget; parsed data is local to this rerun.
    try:
        accounts = render_data_source(data_path)
        if accounts is None:
            return
        results = prioritize_accounts(assess_accounts(accounts))
    except (DataLoadError, DataValidationError) as error:
        LOGGER.warning("Dashboard dataset load or validation failed.")
        st.error(f"Customer data could not be loaded. {error}")
        st.caption(
            "Choose a valid JSON file, use the sample dataset, or correct the source "
            "and retry. No partial or previous assessment is displayed."
        )
        st.button("Retry loading", key="retry_loading")
        st.stop()
    except Exception:
        # Do not expose payloads, customer identities, file paths, or traceback details.
        LOGGER.error("Dashboard assessment failed unexpectedly.")
        st.error("The assessment is temporarily unavailable. Retry or contact the application maintainer.")
        st.button("Retry loading", key="retry_loading")
        st.stop()

    with methodology_column:
        render_methodology()
    render_summary(results)
    st.subheader("Customer priority list")
    filtered = render_filters(results)
    st.caption(f"Showing {len(filtered)} of {len(results)} accounts • Priority order from the risk engine")
    if not filtered:
        st.session_state.pop("selected_account_id", None)
        st.info("No customers match these filters. Adjust your search or reset the filters.")
        return

    st.dataframe(
        style_customer_table(customer_table(filtered)), use_container_width=True,
        hide_index=True, row_height=48, height=min(500, 48 * (len(filtered) + 1) + 4),
    )
    st.divider()
    st.subheader("Individual customer analysis")
    by_id = {result.account_id: result for result in filtered}
    options = list(by_id)
    # Preserve selection when possible; otherwise select the first visible priority.
    selected_id = st.session_state.get("selected_account_id")
    if selected_id not in by_id:
        selected_id = options[0]
    # Reassign explicitly: Streamlit recreates a selectbox when its options change.
    st.session_state["selected_account_id"] = selected_id
    selected = st.selectbox(
        "Select customer", options=options, key="selected_account_id",
        format_func=lambda account_id: f"{by_id[account_id].account_name} ({account_id})",
    )
    histories = {account["account_id"]: account["weekly_logins"] for account in accounts}
    render_customer_detail(by_id[selected], histories[selected])
    st.caption("Vantage Retain • An early-warning view of engagement, not a prediction of confirmed churn.")


if __name__ == "__main__":
    main()

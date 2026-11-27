"""Presentation helpers: format, filter, and chart existing engine assessments."""

import pandas as pd
import plotly.graph_objects as go

from churn_utils import RULES, RiskAssessment


# Presentation order and colors only; classification and priority belong to the engine.
STATUS_COLORS = {
    "High Risk": ("#9f2537", "#fff0f2"),
    "Watch": ("#885400", "#fff7e6"),
    "Healthy": ("#14634e", "#eaf7f1"),
    "Insufficient History": ("#43516d", "#eef2f8"),
    "Manual Review": ("#334155", "#eef2f6"),
}


def format_metric(value: float | None, suffix: str = "") -> str:
    return "N/A" if value is None else f"{value:,.2f}{suffix}"


def filter_assessments(
    assessments: list[RiskAssessment],
    search: str,
    statuses: list[str],
    plans: list[str],
) -> list[RiskAssessment]:
    """Filter without changing the engine's priority order; empty filters mean all."""
    query = search.strip().casefold()
    return [
        result for result in assessments
        if (not query or query in result.account_name.casefold()
            or query in result.account_id.casefold())
        and (not statuses or result.status in statuses)
        and (not plans or result.plan_tier in plans)
    ]


def customer_table(assessments: list[RiskAssessment]) -> pd.DataFrame:
    rows = []
    for result in assessments:
        signals = []
        if result.inactivity_warning:
            signals.append("Inactivity warning")
        if result.recovery_observed:
            signals.append("Recovery observed")
        rows.append({
            "Account ID": result.account_id,
            "Customer": result.account_name,
            "Plan": result.plan_tier,
            "History (weeks)": result.history_length,
            "Baseline avg": result.baseline_average,
            "Recent avg": result.recent_average,
            "Decline (%)": result.percentage_decline,
            "Risk status": result.status,
            "Warnings / signals": "; ".join(signals) or "None",
        })
    return pd.DataFrame(rows)


def style_customer_table(frame: pd.DataFrame):
    """Keep underlying numbers numeric, while displaying unavailable values as N/A."""
    def status_style(status):
        foreground, background = STATUS_COLORS[status]
        return f"color: {foreground}; background-color: {background}"

    return frame.style.format(
        {"Baseline avg": "{:.2f}", "Recent avg": "{:.2f}", "Decline (%)": "{:.2f}%"},
        na_rep="N/A",
    ).map(status_style, subset=["Risk status"])


def condition_evidence(result: RiskAssessment) -> pd.DataFrame:
    """Pair existing engine outcomes with display values; never re-evaluate a rule."""
    if not result.high_risk_conditions:
        return pd.DataFrame()
    display_values = [
        ("Percentage decline", format_metric(result.percentage_decline, "%"),
         f"≥ {RULES.high_risk_threshold_pct}%"),
        ("Absolute decline", format_metric(result.absolute_decline),
         f"≥ {RULES.minimum_absolute_decline} logins/week"),
        ("Low-usage weeks", f"{result.low_usage_weeks} / {RULES.recent_window}",
         f"≥ {RULES.sustained_low_weeks} / {RULES.recent_window}"),
    ]
    return pd.DataFrame([
        {"Condition": label, "Actual": actual, "Required": required,
         "Result": "Met" if met else "Not met"}
        for (met, _), (label, actual, required)
        in zip(result.high_risk_conditions, display_values, strict=True)
    ]).set_index("Condition")


def usage_chart(history: list[int], result: RiskAssessment) -> go.Figure:
    """Show the whole supplied history; period geometry uses the fixed window sizes.

    Availability and threshold values come from the engine. No risk metrics
    or classifications are calculated here.
    """
    weeks = list(range(1, len(history) + 1))
    figure = go.Figure(go.Scatter(
        x=weeks, y=history, name="Weekly logins", mode="lines+markers",
        line={"color": "#244872", "width": 3},
        marker={"size": 7, "color": "#244872", "line": {"color": "white", "width": 1}},
        hovertemplate="Week %{x}<br>%{y} logins<extra></extra>",
    ))

    if result.baseline_average is not None:
        recent_start = len(history) - RULES.recent_window + 1
        baseline_start = recent_start - RULES.baseline_window
        for name, start, end, color in (
            ("Baseline period", baseline_start - 0.5, recent_start - 0.5, "#e7eef9"),
            ("Recent period", recent_start - 0.5, len(history) + 0.5, "#e4f4ef"),
        ):
            figure.add_vrect(
                x0=start, x1=end, fillcolor=color, opacity=1,
                line_width=0, layer="below", name=name, showlegend=True,
            )
            figure.add_annotation(
                x=(start + end) / 2, y=1.03, yref="paper", showarrow=False,
                text=f"{name} · weeks {int(start + 0.5)}–{int(end - 0.5)}",
                font={"size": 15, "color": "#172b4d"}, yanchor="bottom",
            )
        if result.low_usage_threshold is not None:
            figure.add_trace(go.Scatter(
                x=[recent_start - 0.5, len(history) + 0.5],
                y=[result.low_usage_threshold, result.low_usage_threshold],
                mode="lines", line={"color": "#ab6c10", "width": 2, "dash": "dash"},
                name=f"Low-usage threshold: {result.low_usage_threshold:.2f} logins",
                hovertemplate="Low-usage threshold: %{y:.2f} logins<extra></extra>",
            ))

    figure.update_layout(
        template="plotly_white", height=370,
        margin={"l": 12, "r": 12, "t": 44, "b": 12},
        font={"family": "Arial, sans-serif", "size": 16, "color": "#24354b"},
        paper_bgcolor="white", plot_bgcolor="white",
        legend={"orientation": "h", "yanchor": "top", "y": -0.23, "x": 0,
                "font": {"size": 14, "color": "#24354b"}},
        hovermode="x unified",
        xaxis={"title": "Relative week (oldest to newest)", "tickformat": "d",
               "range": [0.5, len(history) + 0.5], "showgrid": False},
        yaxis={"title": "Weekly logins", "rangemode": "tozero", "gridcolor": "#edf1f6"},
    )
    figure.update_xaxes(tickfont={"size": 15}, title_font={"size": 16})
    figure.update_yaxes(tickfont={"size": 15}, title_font={"size": 16})
    if len(history) <= 20:
        figure.update_xaxes(dtick=1)
    return figure

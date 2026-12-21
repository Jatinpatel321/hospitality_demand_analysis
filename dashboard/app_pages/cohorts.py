"""Monthly first-purchase cohort analysis."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.context import DashboardContext
from dashboard.ui import (
    PALETTE,
    dataframe_table,
    download_row,
    metric_row,
    page_header,
    styled_plot,
)


def _cohort_columns(frame: pd.DataFrame) -> pd.DataFrame:
    aliases = {
        "cohort_age_months": "cohort_age_month",
        "retention_pct": "retention_rate",
        "active_customers": "retained_customers",
        "eligible_cohorts_retained_customers": "weighted_retained_customers",
        "eligible_cohorts_size": "weighted_cohort_customers",
        "eligible_cohorts_weighted_retention_pct": "weighted_retention_rate",
    }
    renamed = frame.rename(
        columns={
            old: new
            for old, new in aliases.items()
            if old in frame and new not in frame
        }
    ).copy()
    required = {
        "cohort_month",
        "cohort_age_month",
        "retention_rate",
    }
    missing = required.difference(renamed.columns)
    if missing:
        raise ValueError(
            "Cohort dataset is missing required columns: "
            + ", ".join(sorted(missing))
        )
    if "retention_pct" in frame:
        renamed["retention_rate"] = pd.to_numeric(
            renamed["retention_rate"],
            errors="coerce",
        ) / 100
    weighted_pct = "eligible_cohorts_weighted_retention_pct"
    if weighted_pct in frame:
        renamed["weighted_retention_rate"] = pd.to_numeric(
            renamed["weighted_retention_rate"],
            errors="coerce",
        ) / 100
    return renamed


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "Customer Cohorts",
        "Measure monthly completed-purchase activity relative to each customer's first observed purchase cohort.",
    )
    cohorts = _cohort_columns(context.dataset("cohorts"))
    if cohorts.empty:
        st.info("No observable cohort activity is available.")
        return

    age_one = cohorts.loc[cohorts["cohort_age_month"].eq(1)]
    age_one_retained = (
        int(age_one["weighted_retained_customers"].iloc[0])
        if "weighted_retained_customers" in age_one
        else None
    )
    age_one_eligible = (
        int(age_one["weighted_cohort_customers"].iloc[0])
        if "weighted_cohort_customers" in age_one
        else None
    )
    age_one_rate = (
        age_one_retained / age_one_eligible
        if age_one_retained is not None and age_one_eligible
        else (
            float(age_one["retention_rate"].mean())
            if not age_one.empty
            else None
        )
    )
    metric_row(
        [
            ("First-purchase cohorts", f"{cohorts['cohort_month'].nunique():,}", "Cohorts are based on first completed purchase observed in 2025."),
            ("Eligible age-1 cohorts", f"{len(age_one):,}", "Cohorts with one month of follow-up within the observation period."),
            ("Weighted age-1 retention", f"{age_one_rate:.2%}" if age_one_rate is not None else "—", "Eligible distinct customers retained / eligible cohort customers."),
        ],
        columns=3,
    )

    cohorts["cohort_month"] = pd.to_datetime(cohorts["cohort_month"])
    heatmap = cohorts.pivot_table(
        index="cohort_month",
        columns="cohort_age_month",
        values="retention_rate",
        aggfunc="first",
    )
    figure = px.imshow(
        heatmap,
        aspect="auto",
        color_continuous_scale=[
            "#F4F7F9",
            PALETTE["gold"],
            PALETTE["teal"],
        ],
        labels={
            "x": "Months since first observed purchase",
            "y": "Cohort month",
            "color": "Retention",
        },
        title="Weighted cohort retention by age",
    )
    figure.update_coloraxes(colorbar_tickformat=".0%")
    st.plotly_chart(styled_plot(figure, height=470), width="stretch")

    aggregations = {"eligible_cohorts": ("cohort_month", "nunique")}
    if "weighted_retained_customers" in cohorts:
        aggregations["weighted_retained_customers"] = (
            "weighted_retained_customers",
            "first",
        )
        aggregations["weighted_cohort_customers"] = (
            "weighted_cohort_customers",
            "first",
        )
        aggregations["weighted_retention_rate"] = (
            "weighted_retention_rate",
            "first",
        )
    else:
        aggregations["weighted_retained_customers"] = (
            "retained_customers",
            "sum",
        )
        aggregations["weighted_cohort_customers"] = ("cohort_size", "sum")
    age_summary = cohorts.groupby(
        "cohort_age_month",
        as_index=False,
    ).agg(**aggregations)
    if {
        "weighted_retained_customers",
        "weighted_cohort_customers",
    }.issubset(age_summary.columns):
        if "weighted_retention_rate" not in age_summary:
            age_summary["weighted_retention_rate"] = (
                age_summary["weighted_retained_customers"]
                / age_summary["weighted_cohort_customers"]
            )
        st.subheader("Eligibility-weighted retention by cohort age")
        figure = px.line(
            age_summary,
            x="cohort_age_month",
            y="weighted_retention_rate",
            markers=True,
            color_discrete_sequence=[PALETTE["teal"]],
            title="Weighted monthly return rate",
        )
        figure.update_yaxes(tickformat=".0%")
        st.plotly_chart(styled_plot(figure, height=320), width="stretch")

    st.caption(
        "The denominator is the original cohort size, fixed for each age. "
        "Weighted age-level retention includes only cohorts old enough to "
        "observe that month; missing future ages are not zero."
    )
    dataframe_table(cohorts.sort_values(["cohort_month", "cohort_age_month"]), height=460)
    download_row(
        "Customer cohort export",
        cohorts.sort_values(["cohort_month", "cohort_age_month"]),
        "customer_cohort_retention",
    )

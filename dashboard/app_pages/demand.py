"""Category demand and month-over-month trend analysis."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.analytics import monthly_demand
from dashboard.context import DashboardContext
from dashboard.ui import (
    PALETTE,
    dataframe_table,
    line_chart,
    download_row,
    page_header,
    styled_plot,
)


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "Demand Trends",
        "Explore completed-unit demand, revenue, and category-specific month-over-month movement.",
    )
    sales = context.dataset("sales")
    monthly = monthly_demand(
        sales,
        context.products,
        context.categories,
        context.filters,
    )
    if monthly.empty:
        st.info("No category-month data match the current filters.")
        return

    left, right = st.columns(2)
    with left:
        figure = line_chart(
            monthly,
            "month_start",
            "completed_units",
            color="category_name",
            title="Completed units by category",
            y_label="Completed units",
        )
        st.plotly_chart(figure, width="stretch")
    with right:
        figure = line_chart(
            monthly,
            "month_start",
            "completed_net_revenue",
            color="category_name",
            title="Completed net revenue by category",
            y_label="Net revenue ($)",
        )
        st.plotly_chart(figure, width="stretch")

    growth = monthly.copy()
    growth["month_label"] = pd.to_datetime(growth["month_start"]).dt.strftime("%b %Y")
    growth_metric = st.selectbox(
        "Month-over-month metric",
        options=[
            ("Unit demand", "unit_demand_mom_growth_pct"),
            ("Net revenue", "revenue_mom_growth_pct"),
        ],
        format_func=lambda choice: choice[0],
        key="demand_growth_metric",
    )
    figure = px.line(
        growth,
        x="month_start",
        y=growth_metric[1],
        color="category_name",
        markers=True,
        title=f"{growth_metric[0]} month-over-month change",
        labels={
            growth_metric[1]: "Change (%)",
            "month_start": "Month",
        },
        color_discrete_sequence=[
            PALETTE["teal"],
            PALETTE["gold"],
            PALETTE["blue"],
            PALETTE["coral"],
            PALETTE["purple"],
            PALETTE["navy"],
        ],
    )
    figure.update_yaxes(ticksuffix="%")
    st.plotly_chart(styled_plot(figure), width="stretch")

    st.caption(
        "Monthly totals respect the exact selected date range. Growth is "
        "shown only for complete calendar months with a positive prior-month "
        "baseline; a partial first or last month has no comparable growth."
    )
    monthly["month_start"] = pd.to_datetime(monthly["month_start"]).dt.date
    dataframe_table(
        monthly[
            [
                "category_name",
                "month_start",
                "completed_units",
                "completed_net_revenue",
                "unit_demand_mom_growth_pct",
                "revenue_mom_growth_pct",
            ]
        ].sort_values(["category_name", "month_start"]),
        height=500,
    )
    download_row("Category-month export", monthly, "category_monthly_demand")

"""Revenue-based ABC classification page."""

from __future__ import annotations

import streamlit as st
import plotly.express as px

from dashboard.analytics import filter_products
from dashboard.context import DashboardContext
from dashboard.ui import (
    PALETTE,
    dataframe_table,
    download_row,
    metric_row,
    money,
    page_header,
    styled_plot,
)


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "ABC Classification",
        "Prioritize products by their verified annual completed-revenue contribution.",
    )
    products = filter_products(context.products, context.filters)
    if products.empty:
        st.info("No products match the current filters.")
        return

    group = (
        products.groupby("abc_class", as_index=False)
        .agg(
            product_count=("product_id", "nunique"),
            completed_revenue=("annual_completed_revenue", "sum"),
            revenue_share=("annual_revenue_share_pct", "sum"),
        )
        .sort_values("abc_class")
    )
    metric_row(
        [
            ("A products", f"{int(group.loc[group['abc_class'].eq('A'), 'product_count'].sum()):,}", "Cumulative revenue class through the 80% boundary."),
            ("B products", f"{int(group.loc[group['abc_class'].eq('B'), 'product_count'].sum()):,}", "Products after the A boundary through 95%."),
            ("C products", f"{int(group.loc[group['abc_class'].eq('C'), 'product_count'].sum()):,}", "Remaining products, including products with zero completed revenue."),
            ("Selected revenue", money(products["annual_completed_revenue"].sum()), "Annual full-period revenue; not recalculated by date filters."),
        ],
        columns=4,
    )

    left, right = st.columns(2)
    with left:
        figure = px.bar(
            group,
            x="abc_class",
            y="completed_revenue",
            color="abc_class",
            color_discrete_map={
                "A": PALETTE["teal"],
                "B": PALETTE["gold"],
                "C": PALETTE["blue"],
            },
            title="Annual completed revenue by ABC class",
            labels={"abc_class": "ABC class", "completed_revenue": "Net revenue ($)"},
        )
        st.plotly_chart(styled_plot(figure), width="stretch")
    with right:
        selected = products.sort_values(
            ["annual_revenue_rank", "product_id"]
        ).copy()
        figure = px.line(
            selected,
            x="annual_revenue_rank",
            y="annual_cumulative_revenue_pct",
            color="abc_class",
            color_discrete_map={
                "A": PALETTE["teal"],
                "B": PALETTE["gold"],
                "C": PALETTE["blue"],
            },
            title="Cumulative annual revenue contribution",
            labels={
                "annual_revenue_rank": "Revenue rank",
                "annual_cumulative_revenue_pct": "Cumulative share (%)",
            },
        )
        figure.add_hline(y=80, line_dash="dash", line_color=PALETTE["coral"])
        figure.add_hline(y=95, line_dash="dot", line_color=PALETTE["muted"])
        figure.update_yaxes(ticksuffix="%")
        st.plotly_chart(styled_plot(figure), width="stretch")

    st.caption(
        "Classes use completed 2025 net revenue and the boundary-crossing rule: "
        "a product that crosses 80% or 95% remains in the class it started in. "
        "ABC class is not recalculated from the page filters."
    )
    columns = [
        "annual_revenue_rank",
        "product_id",
        "product_name",
        "category_name",
        "abc_class",
        "annual_completed_revenue",
        "annual_revenue_share_pct",
        "annual_cumulative_revenue_pct",
    ]
    available = [column for column in columns if column in selected]
    dataframe_table(selected[available], height=460)
    download_row("ABC product export", selected[available], "abc_products")

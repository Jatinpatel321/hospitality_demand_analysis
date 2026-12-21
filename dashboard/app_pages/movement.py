"""Slow-moving and non-moving product analysis."""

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
    page_header,
    styled_plot,
)


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "Product Movement",
        "Identify category-relative low-volume candidates without treating them as automatic delist decisions.",
    )
    products = filter_products(context.products, context.filters).copy()
    if products.empty:
        st.info("No products match the current filters.")
        return

    counts = products["movement_status"].value_counts()
    non_moving = int(counts.get("non-moving", 0))
    slow = int(counts.get("slow-moving", 0))
    regular = int(counts.get("regular", 0))
    metric_row(
        [
            ("Slow-moving candidates", f"{slow:,}", "Bottom category-relative quartile among positive-selling SKUs."),
            ("Regular movers", f"{regular:,}", "Products outside the bottom quartile with positive sales."),
            ("Non-moving", f"{non_moving:,}", "No completed units in the observed year."),
            ("Products in selection", f"{products['product_id'].nunique():,}", "Annual movement labels are fixed for the full synthetic year."),
        ]
    )

    if "completed_units_sold" in products:
        figure = px.box(
            products,
            x="category_name",
            y="completed_units_sold",
            color="movement_status",
            color_discrete_map={
                "slow-moving": PALETTE["gold"],
                "regular": PALETTE["teal"],
                "non-moving": PALETTE["coral"],
            },
            title="Completed units by category and movement class",
            labels={
                "category_name": "Category",
                "completed_units_sold": "Completed units",
            },
        )
        st.plotly_chart(styled_plot(figure), width="stretch")

    st.caption(
        "The analytical rule classifies zero-sale SKUs as non-moving. "
        "Among positive sellers, the category-relative bottom quartile by "
        "completed units is slow-moving. Generator labels are not used."
    )
    columns = [
        "product_id",
        "product_name",
        "category_name",
        "completed_units_sold",
        "completed_net_revenue",
        "active_sales_months",
        "last_completed_sale_date",
        "category_sales_quartile",
        "movement_status",
    ]
    result = products[[column for column in columns if column in products]].sort_values(
            ["movement_status", "completed_units_sold"],
            ascending=[True, True],
        )
    dataframe_table(result, height=450)
    download_row("Product movement export", result, "product_movement")

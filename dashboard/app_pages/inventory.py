"""Inventory and stock-out analysis."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.analytics import (
    filter_inventory,
    inventory_product_summary,
)
from dashboard.context import DashboardContext
from dashboard.ui import (
    PALETTE,
    dataframe_table,
    download_row,
    line_chart,
    metric_row,
    page_header,
    percent,
    styled_plot,
)


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "Inventory Intelligence",
        "Track simulated availability events, zero closing stock, unmet demand, and estimated fulfillment.",
    )
    inventory = context.dataset("inventory")
    selected = filter_inventory(
        inventory,
        context.products,
        context.filters,
    )
    products = context.products
    days = len(selected)
    stockouts = int(selected["stockout_flag"].sum())
    zero_closing = int(selected["closing_stock"].eq(0).sum())
    unmet = int(selected["unmet_demand_units"].sum())
    fulfilled = int(selected["units_sold"].sum())
    demand = fulfilled + unmet
    metric_row(
        [
            ("Observed product-days", f"{days:,}", "Only observations in the selected date and product scope."),
            ("Flagged stock-out days", f"{stockouts:,}", "Stock-out event flag; distinct from end-of-day zero stock."),
            ("Stock-out frequency", percent(stockouts / days if days else None), "Flagged product-days / observed product-days."),
            ("Zero closing stock", f"{zero_closing:,}", "End-of-day inventory observations equal to zero."),
            ("Unmet units", f"{unmet:,}", "Synthetic demand not fulfilled."),
            ("Estimated fill rate", percent(fulfilled / demand if demand else None), "Fulfilled / (fulfilled + unmet units)."),
        ],
        columns=3,
    )

    time_series = (
        selected.assign(
            observation_date=pd.to_datetime(selected["observation_date"]),
            month_start=pd.to_datetime(selected["observation_date"])
            .dt.to_period("M")
            .dt.to_timestamp(),
        )
        .groupby("month_start", as_index=False)
        .agg(
            flagged_stockout_days=("stockout_flag", "sum"),
            zero_closing_stock_days=("closing_stock", lambda values: values.eq(0).sum()),
            unmet_demand_units=("unmet_demand_units", "sum"),
        )
        .sort_values("month_start")
    )
    left, right = st.columns(2)
    with left:
        if time_series.empty:
            st.info("No inventory observations match the current filters.")
        else:
            figure = line_chart(
                time_series,
                "month_start",
                "flagged_stockout_days",
                title="Flagged stock-out product-days by month",
                y_label="Stock-out product-days",
            )
            st.plotly_chart(figure, width="stretch")
    with right:
        if not time_series.empty:
            figure = px.bar(
                time_series,
                x="month_start",
                y="unmet_demand_units",
                color_discrete_sequence=[PALETTE["coral"]],
                title="Simulated unmet units by month",
            )
            st.plotly_chart(styled_plot(figure), width="stretch")

    summary = inventory_product_summary(inventory, products, context.filters)
    if not summary.empty:
        st.subheader("Products with the most availability risk")
        columns = [
            "product_id",
            "product_name",
            "category_name",
            "observed_days",
            "stockout_days",
            "stockout_frequency",
            "zero_closing_stock_days",
            "unmet_demand_units",
            "inventory_fill_rate",
            "average_closing_stock",
        ]
        product_risk = summary[[column for column in columns if column in summary]].head(30)
        dataframe_table(product_risk, height=440)
        download_row("Inventory risk export", product_risk, "inventory_risk")
    download_row("Monthly inventory export", time_series, "monthly_inventory")
    st.caption(
        "Stock-out frequency is flagged product-days divided by observed "
        "product-days. The synthetic process permits intra-day stock-outs "
        "followed by replenishment, so it is not equivalent to zero closing stock."
    )

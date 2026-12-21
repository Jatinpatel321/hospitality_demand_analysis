"""Executive overview page."""

from __future__ import annotations

import streamlit as st

from dashboard.analytics import (
    calculate_kpis,
    category_sales_summary,
    generate_business_insights,
    monthly_demand,
    monthly_totals,
    quarterly_demand,
)
from dashboard.context import DashboardContext
from dashboard.ui import (
    PALETTE,
    bar_chart,
    download_row,
    line_chart,
    metric_row,
    money,
    page_header,
    percent,
    source_warning,
    styled_plot,
)
import plotly.express as px


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "Executive Overview",
        "A decision-focused view of synthetic hospitality demand, revenue, "
        "repeat purchasing, and inventory service.",
    )
    source_warning(context)
    sales = context.dataset("sales")
    inventory = context.dataset("inventory")
    customers = context.dataset("customers")
    metrics = calculate_kpis(
        sales,
        inventory,
        customers,
        context.products,
        context.filters,
    )

    metric_row(
        [
            ("Net revenue", money(metrics["total_revenue"]), "Completed orders only."),
            ("Orders", f"{metrics['total_orders']:,}", "Order IDs represented in selected lines."),
            ("AOV", money(metrics["average_order_value"]), "Completed revenue / completed orders."),
            ("Cancellation rate", percent(metrics["cancellation_rate"]), "Cancelled / all statuses, ignoring the status filter."),
            ("Purchasers", f"{metrics['completed_customers']:,}", "Distinct customers with selected completed orders."),
            ("Repeat rate", percent(metrics["repeat_purchase_rate"]), "Repeat completed purchasers / completed purchasers."),
            ("Units sold", f"{metrics['total_units_sold']:,}", "Completed order-detail units."),
            ("Fill rate", percent(metrics["inventory_fill_rate"]), "Fulfilled units / (fulfilled + simulated unmet units)."),
        ],
        columns=4,
    )

    monthly = monthly_demand(
        sales,
        context.products,
        context.categories,
        context.filters,
    )
    totals = monthly_totals(monthly)
    category_summary = category_sales_summary(
        sales,
        context.products,
        context.filters,
    )
    left, right = st.columns(2)
    with left:
        if totals.empty:
            st.info("No monthly sales are available for this selection.")
        else:
            figure = line_chart(
                totals,
                "month_start",
                "completed_net_revenue",
                title="Completed revenue by month",
                y_label="Net revenue ($)",
            )
            st.plotly_chart(figure, width="stretch")
    with right:
        if category_summary.empty:
            st.info("No completed category sales match the current filters.")
        else:
            figure = bar_chart(
                category_summary,
                "category_name",
                "completed_revenue",
                title="Revenue by category",
                y_label="Completed revenue ($)",
            )
            st.plotly_chart(figure, width="stretch")

    quarterly = quarterly_demand(sales, context.products, context.filters)
    if not quarterly.empty:
        st.subheader("Quarterly demand")
        quarter_fig = px.bar(
            quarterly,
            x="quarter",
            y="completed_units",
            color_discrete_sequence=[PALETTE["teal"]],
            title="Completed units by quarter",
        )
        st.plotly_chart(styled_plot(quarter_fig, 320), width="stretch")
        download_row("Quarterly demand export", quarterly, "quarterly_demand")

    if not totals.empty:
        download_row("Monthly overview export", totals, "monthly_overview")
    if not category_summary.empty:
        download_row(
            "Category overview export",
            category_summary,
            "category_overview",
        )

    st.subheader("Business signals")
    for insight in generate_business_insights(
        sales,
        context.products,
        inventory,
        customers,
        context.filters,
    ):
        st.markdown(f"- {insight}")

    with st.expander("KPI definitions"):
        st.markdown(
            "- **Completed revenue:** sum of completed order-line net revenue.\n"
            "- **Average order value:** completed net revenue divided by distinct completed orders.\n"
            "- **Repeat purchase rate:** completed-order customers with more than one completed order divided by completed-order customers.\n"
            "- **Stock-out frequency:** flagged product-days divided by observed product-days; it is a simulated within-day event rate.\n"
            "- **Fill rate:** fulfilled units divided by fulfilled plus simulated unmet-demand units."
        )


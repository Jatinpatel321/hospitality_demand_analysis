"""Reusable, testable analytics and filter calculations."""

from __future__ import annotations

from calendar import monthrange
from dataclasses import replace
from typing import Any

import pandas as pd

from dashboard.filters import DashboardFilters


def _selected_product_ids(
    products: pd.DataFrame,
    filters: DashboardFilters,
) -> set[int] | None:
    restrict = any(
        (
            filters.category_names,
            filters.product_ids,
            filters.abc_classes,
            filters.movement_statuses,
        )
    )
    if not restrict:
        return None

    selected = products.copy()
    if filters.category_names and "category_name" in selected:
        selected = selected.loc[
            selected["category_name"].isin(filters.category_names)
        ]
    if filters.product_ids and "product_id" in selected:
        selected = selected.loc[
            selected["product_id"].isin(filters.product_ids)
        ]
    if filters.abc_classes and "abc_class" in selected:
        selected = selected.loc[selected["abc_class"].isin(filters.abc_classes)]
    if filters.movement_statuses and "movement_status" in selected:
        selected = selected.loc[
            selected["movement_status"].isin(filters.movement_statuses)
        ]
    return set(selected["product_id"].astype(int).tolist())


def filter_products(
    products: pd.DataFrame,
    filters: DashboardFilters,
) -> pd.DataFrame:
    selected_ids = _selected_product_ids(products, filters)
    if selected_ids is None:
        return products.copy()
    return products.loc[products["product_id"].isin(selected_ids)].copy()


def _filter_date_values(
    frame: pd.DataFrame,
    column: str,
    filters: DashboardFilters,
) -> pd.DataFrame:
    if column not in frame:
        return frame
    dates = pd.to_datetime(frame[column], errors="coerce")
    selected = pd.Series(True, index=frame.index)
    if filters.start_date is not None:
        selected &= dates.dt.date >= filters.start_date
    if filters.end_date is not None:
        selected &= dates.dt.date <= filters.end_date
    if filters.month_numbers:
        selected &= dates.dt.month.isin(filters.month_numbers)
    if filters.quarter_numbers:
        selected &= dates.dt.quarter.isin(filters.quarter_numbers)
    return frame.loc[selected].copy()


def filter_sales(
    sales: pd.DataFrame,
    products: pd.DataFrame,
    filters: DashboardFilters,
    *,
    ignore_date: bool = False,
    ignore_status: bool = False,
) -> pd.DataFrame:
    filtered = sales.copy()
    selected_ids = _selected_product_ids(products, filters)
    if selected_ids is not None:
        filtered = filtered.loc[filtered["product_id"].isin(selected_ids)]
    if not ignore_date:
        filtered = _filter_date_values(filtered, "order_date", filters)
    if (
        not ignore_status
        and filters.order_statuses is not None
        and "order_status" in filtered
    ):
        filtered = filtered.loc[
            filtered["order_status"].isin(filters.order_statuses)
        ]
    return filtered


def filter_inventory(
    inventory: pd.DataFrame,
    products: pd.DataFrame,
    filters: DashboardFilters,
) -> pd.DataFrame:
    filtered = inventory.copy()
    selected_ids = _selected_product_ids(products, filters)
    if selected_ids is not None:
        filtered = filtered.loc[filtered["product_id"].isin(selected_ids)]
    return _filter_date_values(filtered, "observation_date", filters)


def calculate_kpis(
    sales: pd.DataFrame,
    inventory: pd.DataFrame,
    customers: pd.DataFrame,
    products: pd.DataFrame,
    filters: DashboardFilters,
) -> dict[str, Any]:
    sales_filtered = filter_sales(sales, products, filters)
    sales_without_status = filter_sales(
        sales,
        products,
        filters,
        ignore_status=True,
    )
    completed = sales_filtered.loc[
        sales_filtered["order_status"].eq("completed")
    ]
    cancelled = sales_filtered.loc[
        sales_filtered["order_status"].eq("cancelled")
    ]
    cancelled_unfiltered_status = sales_without_status.loc[
        sales_without_status["order_status"].eq("cancelled")
    ]
    completed_orders = int(completed["order_id"].nunique())
    cancelled_orders = int(cancelled["order_id"].nunique())
    total_orders = int(sales_filtered["order_id"].nunique())
    all_status_orders = int(sales_without_status["order_id"].nunique())
    cancellation_orders = int(
        cancelled_unfiltered_status["order_id"].nunique()
    )

    revenue = float(completed["completed_net_revenue"].sum())
    completed_units = int(completed["completed_units"].sum())
    purchasers = int(completed["customer_id"].nunique())
    customer_orders = completed.groupby("customer_id")["order_id"].nunique()
    repeat_purchasers = int(customer_orders.gt(1).sum())

    inventory_filtered = filter_inventory(inventory, products, filters)
    observations = int(len(inventory_filtered))
    stockout_days = int(inventory_filtered["stockout_flag"].sum())
    zero_closing = int(inventory_filtered["closing_stock"].eq(0).sum())
    unmet = int(inventory_filtered["unmet_demand_units"].sum())
    fulfilled = int(inventory_filtered["units_sold"].sum())
    estimated_demand = fulfilled + unmet

    selected_products = filter_products(products, filters)
    return {
        "total_revenue": revenue,
        "total_orders": total_orders,
        "completed_orders": completed_orders,
        "cancelled_orders": cancelled_orders,
        "cancellation_rate": (
            cancellation_orders / all_status_orders if all_status_orders else None
        ),
        "total_customers": int(customers["customer_id"].nunique()),
        "completed_customers": purchasers,
        "total_products": int(selected_products["product_id"].nunique()),
        "average_order_value": (
            revenue / completed_orders if completed_orders else None
        ),
        "total_units_sold": completed_units,
        "repeat_purchasers": repeat_purchasers,
        "repeat_purchase_rate": (
            repeat_purchasers / purchasers if purchasers else None
        ),
        "observed_inventory_days": observations,
        "stockout_product_days": stockout_days,
        "stockout_frequency": (
            stockout_days / observations if observations else None
        ),
        "zero_closing_stock_observations": zero_closing,
        "unmet_demand_units": unmet,
        "inventory_fill_rate": (
            fulfilled / estimated_demand if estimated_demand else None
        ),
        "fulfilled_inventory_units": fulfilled,
        "estimated_demand_units": estimated_demand,
    }


def _month_spine(
    all_sales: pd.DataFrame,
    category_ids: list[int],
) -> pd.DataFrame:
    dates = pd.to_datetime(all_sales["order_date"], errors="coerce").dropna()
    if dates.empty or not category_ids:
        return pd.DataFrame(
            columns=["category_id", "month_start", "completed_units", "completed_net_revenue"]
        )
    months = pd.date_range(
        dates.min().to_period("M").to_timestamp(),
        dates.max().to_period("M").to_timestamp(),
        freq="MS",
    )
    spine = pd.MultiIndex.from_product(
        [category_ids, months],
        names=["category_id", "month_start"],
    ).to_frame(index=False)
    return spine


def monthly_demand(
    sales: pd.DataFrame,
    products: pd.DataFrame,
    categories: pd.DataFrame,
    filters: DashboardFilters,
) -> pd.DataFrame:
    annual_context = filter_sales(sales, products, filters, ignore_date=True)
    period_filters = replace(filters, month_numbers=(), quarter_numbers=())
    period_context = filter_sales(sales, products, period_filters)
    product_categories = products[["product_id", "category_id"]].drop_duplicates()
    annual_lines = annual_context.loc[
        annual_context["order_status"].eq("completed")
    ].merge(
        product_categories,
        on="product_id",
        how="left",
        validate="many_to_one",
    )
    period_lines = period_context.loc[
        period_context["order_status"].eq("completed")
    ].merge(
        product_categories,
        on="product_id",
        how="left",
        validate="many_to_one",
    )
    annual_lines["month_start"] = (
        pd.to_datetime(annual_lines["order_date"])
        .dt.to_period("M")
        .dt.to_timestamp()
    )
    period_lines["month_start"] = (
        pd.to_datetime(period_lines["order_date"])
        .dt.to_period("M")
        .dt.to_timestamp()
    )
    annual_totals = (
        annual_lines.groupby(["category_id", "month_start"], as_index=False)
        .agg(
            completed_units=("completed_units", "sum"),
            completed_net_revenue=("completed_net_revenue", "sum"),
        )
    )
    period_totals = (
        period_lines.groupby(["category_id", "month_start"], as_index=False)
        .agg(
            completed_units=("completed_units", "sum"),
            completed_net_revenue=("completed_net_revenue", "sum"),
        )
    )
    selected_products = filter_products(products, filters)
    category_ids = sorted(
        selected_products["category_id"].dropna().astype(int).unique().tolist()
    )
    spine = _month_spine(sales, category_ids)
    if spine.empty:
        return pd.DataFrame(
            columns=[
                "category_id",
                "category_name",
                "month_start",
                "completed_units",
                "completed_net_revenue",
                "unit_demand_mom_growth_pct",
                "revenue_mom_growth_pct",
                "quarter_number",
            ]
        )

    result = spine.merge(
        period_totals,
        on=["category_id", "month_start"],
        how="left",
        validate="one_to_one",
    )
    result[["completed_units", "completed_net_revenue"]] = result[
        ["completed_units", "completed_net_revenue"]
    ].fillna(0)
    category_labels = categories[["category_id", "category_name"]].drop_duplicates()
    result = result.merge(
        category_labels,
        on="category_id",
        how="left",
        validate="many_to_one",
    ).sort_values(["category_id", "month_start"])

    previous_totals = annual_totals.copy()
    previous_totals["month_start"] = (
        pd.to_datetime(previous_totals["month_start"]) + pd.offsets.MonthBegin(1)
    )
    previous_totals = previous_totals.rename(
        columns={
            "completed_units": "prior_month_units",
            "completed_net_revenue": "prior_month_revenue",
        }
    )
    result = result.merge(
        previous_totals,
        on=["category_id", "month_start"],
        how="left",
        validate="one_to_one",
    )
    month_dates = pd.to_datetime(result["month_start"])
    current_month_full = pd.Series(
        [
            (
                filters.start_date is None
                or filters.start_date <= month.to_pydatetime().date()
            )
            and (
                filters.end_date is None
                or filters.end_date
                >= month.to_pydatetime().date().replace(
                    day=monthrange(month.year, month.month)[1]
                )
            )
            for month in month_dates
        ],
        index=result.index,
    )
    prior_month_dates = month_dates - pd.offsets.MonthBegin(1)
    prior_month_full = pd.Series(
        [
            (
                filters.start_date is None
                or filters.start_date <= prior_month.to_pydatetime().date()
            )
            and (
                filters.end_date is None
                or filters.end_date
                >= prior_month.to_pydatetime()
                .date()
                .replace(
                    day=monthrange(prior_month.year, prior_month.month)[1]
                )
            )
            for prior_month in prior_month_dates
        ],
        index=result.index,
    )
    full_month_comparison = current_month_full & prior_month_full
    prior_units = result["prior_month_units"]
    prior_revenue = result["prior_month_revenue"]
    result["unit_demand_mom_growth_pct"] = (
        (result["completed_units"] - prior_units) / prior_units * 100
    ).where(prior_units.gt(0) & full_month_comparison)
    result["revenue_mom_growth_pct"] = (
        (result["completed_net_revenue"] - prior_revenue) / prior_revenue * 100
    ).where(prior_revenue.gt(0) & full_month_comparison)
    result["quarter_number"] = pd.to_datetime(result["month_start"]).dt.quarter

    if filters.start_date is not None:
        result = result.loc[
            pd.to_datetime(result["month_start"]).dt.to_period("M")
            >= pd.Period(filters.start_date, freq="M")
        ]
    if filters.end_date is not None:
        result = result.loc[
            pd.to_datetime(result["month_start"]).dt.to_period("M")
            <= pd.Period(filters.end_date, freq="M")
        ]
    if filters.month_numbers:
        result = result.loc[
            pd.to_datetime(result["month_start"]).dt.month.isin(
                filters.month_numbers
            )
        ]
    if filters.quarter_numbers:
        result = result.loc[
            result["quarter_number"].isin(filters.quarter_numbers)
        ]
    return result.reset_index(drop=True)


def quarterly_demand(
    sales: pd.DataFrame,
    products: pd.DataFrame,
    filters: DashboardFilters,
) -> pd.DataFrame:
    filtered = filter_sales(sales, products, filters)
    completed = filtered.loc[filtered["order_status"].eq("completed")].copy()
    dates = pd.to_datetime(completed["order_date"], errors="coerce")
    completed["quarter"] = dates.dt.to_period("Q").astype(str)
    return (
        completed.groupby("quarter", as_index=False)
        .agg(
            completed_orders=("order_id", "nunique"),
            completed_units=("completed_units", "sum"),
            completed_revenue=("completed_net_revenue", "sum"),
        )
        .sort_values("quarter")
    )


def product_sales_summary(
    sales: pd.DataFrame,
    products: pd.DataFrame,
    filters: DashboardFilters,
) -> pd.DataFrame:
    filtered = filter_sales(sales, products, filters)
    completed = filtered.loc[filtered["order_status"].eq("completed")]
    totals = (
        completed.groupby("product_id", as_index=False)
        .agg(
            completed_units_sold=("completed_units", "sum"),
            completed_net_revenue=("completed_net_revenue", "sum"),
        )
    )
    result = filter_products(products, filters).merge(
        totals,
        on="product_id",
        how="left",
        validate="one_to_one",
        suffixes=("", "_current"),
    )
    for column in ("completed_units_sold", "completed_net_revenue"):
        if column in result:
            result[column] = result[column].fillna(0)
    return result.sort_values(
        "completed_net_revenue",
        ascending=False,
    ).reset_index(drop=True)


def inventory_product_summary(
    inventory: pd.DataFrame,
    products: pd.DataFrame,
    filters: DashboardFilters,
) -> pd.DataFrame:
    filtered = filter_inventory(inventory, products, filters)
    totals = (
        filtered.groupby("product_id", as_index=False)
        .agg(
            observed_days=("inventory_id", "count"),
            stockout_days=("stockout_flag", "sum"),
            zero_closing_stock_days=("closing_stock", lambda values: values.eq(0).sum()),
            unmet_demand_units=("unmet_demand_units", "sum"),
            fulfilled_units=("units_sold", "sum"),
            average_closing_stock=("closing_stock", "mean"),
        )
    )
    result = filter_products(products, filters).merge(
        totals,
        on="product_id",
        how="left",
        validate="one_to_one",
    )
    result["stockout_frequency"] = (
        result["stockout_days"] / result["observed_days"]
    ).where(result["observed_days"].gt(0))
    demand = result["fulfilled_units"] + result["unmet_demand_units"]
    result["inventory_fill_rate"] = (
        result["fulfilled_units"] / demand
    ).where(demand.gt(0))
    return result.sort_values(
        ["stockout_days", "unmet_demand_units"],
        ascending=False,
    ).reset_index(drop=True)


def category_sales_summary(
    sales: pd.DataFrame,
    products: pd.DataFrame,
    filters: DashboardFilters,
) -> pd.DataFrame:
    filtered = filter_sales(sales, products, filters)
    completed = filtered.loc[filtered["order_status"].eq("completed")]
    product_categories = products[
        ["product_id", "category_id", "category_name"]
    ].drop_duplicates()
    completed = completed.merge(
        product_categories,
        on="product_id",
        how="left",
        validate="many_to_one",
    )
    return (
        completed.groupby(
            ["category_id", "category_name"],
            as_index=False,
            dropna=False,
        )
        .agg(
            completed_units=("completed_units", "sum"),
            completed_revenue=("completed_net_revenue", "sum"),
        )
        .sort_values("completed_revenue", ascending=False)
    )


def monthly_totals(monthly: pd.DataFrame) -> pd.DataFrame:
    if monthly.empty:
        return pd.DataFrame(
            columns=[
                "month_start",
                "completed_units",
                "completed_net_revenue",
            ]
        )
    return (
        monthly.groupby("month_start", as_index=False)
        .agg(
            completed_units=("completed_units", "sum"),
            completed_net_revenue=("completed_net_revenue", "sum"),
        )
        .sort_values("month_start")
    )


def generate_business_insights(
    sales: pd.DataFrame,
    products: pd.DataFrame,
    inventory: pd.DataFrame,
    customers: pd.DataFrame,
    filters: DashboardFilters,
) -> list[str]:
    filtered_sales = filter_sales(sales, products, filters)
    completed = filtered_sales.loc[filtered_sales["order_status"].eq("completed")]
    if completed.empty:
        return ["No completed sales match the current filters."]

    insights: list[str] = []
    category_summary = category_sales_summary(sales, products, filters)
    if not category_summary.empty:
        leader = category_summary.iloc[0]
        insights.append(
            f"Highest-revenue category in this selection: "
            f"{leader['category_name']} ({leader['completed_revenue']:,.2f})."
        )

    product_summary = product_sales_summary(sales, products, filters)
    product_summary = product_summary.loc[
        product_summary["completed_net_revenue"].gt(0)
    ]
    if not product_summary.empty:
        leader = product_summary.iloc[0]
        insights.append(
            f"Highest-revenue product in this selection: "
            f"{leader['product_name']} ({leader['completed_net_revenue']:,.2f})."
        )

    monthly = monthly_totals(monthly_demand(sales, products, _category_frame(products), filters))
    if not monthly.empty and monthly["completed_units"].max() > 0:
        peak = monthly.loc[monthly["completed_units"].idxmax()]
        month = pd.Timestamp(peak["month_start"]).strftime("%B %Y")
        insights.append(
            f"Highest completed-unit month in this selection: {month} "
            f"({int(peak['completed_units']):,} units)."
        )

    selected_inventory = filter_inventory(inventory, products, filters)
    observed = len(selected_inventory)
    flags = int(selected_inventory["stockout_flag"].sum())
    rate = flags / observed if observed else None
    if rate is not None:
        insights.append(
            f"Inventory shows {flags:,} flagged stock-out product-days "
            f"across {observed:,} observations ({rate:.2%}); this is a "
            "simulated within-day event rate."
        )

    metrics = calculate_kpis(
        sales,
        inventory,
        customers,
        products,
        filters,
    )
    if metrics["repeat_purchase_rate"] is not None:
        insights.append(
            f"Repeat purchase rate among completed purchasers in this "
            f"selection is {metrics['repeat_purchase_rate']:.2%}."
        )
    return insights


def _category_frame(products: pd.DataFrame) -> pd.DataFrame:
    return products[["category_id", "category_name"]].drop_duplicates()



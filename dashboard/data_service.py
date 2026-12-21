"""Cached live-view and offline-file data sources."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from dashboard.config import (
    DATA_ROOT,
    LIVE_MODE,
    OFFLINE_MODE,
    RESULTS_ROOT,
    PROJECT_SCHEMA,
)
from dashboard.database import read_only_dataframe


LIVE_VIEWS = {
    "categories": "vw_dashboard_dim_category",
    "products": "vw_dashboard_dim_product",
    "customers": "vw_dashboard_dim_customer",
    "sales": "vw_dashboard_fact_sales_line",
    "inventory": "vw_dashboard_fact_inventory_daily",
    "category_monthly": "vw_dashboard_fact_category_monthly",
    "cohorts": "vw_dashboard_fact_customer_cohort_month",
}

RAW_FILES = {
    "categories": "categories.csv",
    "products": "products.csv",
    "customers": "customers.csv",
    "orders": "orders.csv",
    "order_details": "order_details.csv",
    "inventory": "inventory.csv",
}

RESULT_FILES = {
    "01_dataset_profile": "01_dataset_profile.txt",
    "02_monthly_order_volume": "02_monthly_order_volume.csv",
    "03_category_catalog_baseline": "03_category_catalog_baseline.csv",
    "04_channel_status_baseline": "04_channel_status_baseline.csv",
    "05_abc_classification": "05_abc_classification.csv",
    "06_slow_moving_products": "06_slow_moving_products.csv",
    "07_stockout_inventory_performance": "07_stockout_inventory_performance.csv",
    "08_category_monthly_demand": "08_category_monthly_demand.csv",
    "09_customer_cohort_retention": "09_customer_cohort_retention.csv",
    "10_business_kpis": "10_business_kpis.csv",
}


@st.cache_data(ttl=300, show_spinner=False)
def _read_csv(path: str) -> pd.DataFrame:
    resolved = Path(path)
    if not resolved.is_file():
        raise FileNotFoundError(f"Required offline data file is missing: {resolved}")
    return pd.read_csv(resolved)


@st.cache_data(ttl=300, show_spinner=False)
def load_offline_raw(name: str) -> pd.DataFrame:
    if name not in RAW_FILES:
        raise KeyError(f"Unsupported raw dataset: {name}")
    frame = _read_csv(str(DATA_ROOT / RAW_FILES[name]))
    return _normalize_frame(frame)


@st.cache_data(ttl=300, show_spinner=False)
def load_offline_result(name: str) -> pd.DataFrame:
    if name not in RESULT_FILES:
        raise KeyError(f"Unsupported analysis export: {name}")
    filename = RESULT_FILES[name]
    if Path(filename).suffix.lower() != ".csv":
        raise ValueError(f"{filename} is a text export, not a CSV dataset.")
    frame = _read_csv(str(RESULTS_ROOT / filename))
    return _normalize_frame(frame)


@st.cache_data(ttl=300, show_spinner=False)
def load_live_view(view_name: str) -> pd.DataFrame:
    if view_name not in LIVE_VIEWS.values():
        raise KeyError("Requested live view is not in the approved dashboard view list.")
    return read_only_dataframe(
        f"SELECT * FROM {PROJECT_SCHEMA}.{view_name}"
    )


def load_dataset(mode: str, dataset: str) -> pd.DataFrame:
    if mode not in (LIVE_MODE, OFFLINE_MODE):
        raise ValueError(f"Unknown data source mode: {mode}")

    if mode == LIVE_MODE:
        if dataset not in LIVE_VIEWS:
            raise KeyError(f"Dataset '{dataset}' is not available in live mode.")
        return _normalize_frame(load_live_view(LIVE_VIEWS[dataset]))

    return _load_offline_dataset(dataset)


def _load_offline_dataset(dataset: str) -> pd.DataFrame:
    if dataset == "categories":
        return load_offline_raw("categories")
    if dataset == "products":
        return _offline_products()
    if dataset == "customers":
        return _offline_customers()
    if dataset == "sales":
        return _offline_sales()
    if dataset == "inventory":
        return load_offline_raw("inventory")
    if dataset == "category_monthly":
        frame = load_offline_result("08_category_monthly_demand")
        frame["is_synthetic"] = True
        return frame
    if dataset == "cohorts":
        frame = load_offline_result("09_customer_cohort_retention")
        frame["is_synthetic"] = True
        return frame
    if dataset in RESULT_FILES and dataset != "01_dataset_profile":
        return load_offline_result(dataset)
    raise KeyError(f"Dataset '{dataset}' is not available in offline mode.")


@st.cache_data(ttl=300, show_spinner=False)
def _offline_products() -> pd.DataFrame:
    products = load_offline_raw("products")
    categories = load_offline_raw("categories")[["category_id", "category_name"]]
    abc = load_offline_result("05_abc_classification")
    movement = load_offline_result("06_slow_moving_products")

    products = products.merge(
        categories,
        on="category_id",
        how="left",
        validate="many_to_one",
    )
    abc_columns = [
        "product_id",
        "net_revenue",
        "revenue_share_pct",
        "cumulative_revenue_pct",
        "abc_class",
    ]
    movement_columns = [
        "product_id",
        "completed_units_sold",
        "active_sales_months",
        "last_completed_sale_date",
        "completed_net_revenue",
        "category_sales_quartile",
        "movement_status",
    ]
    products = products.merge(
        abc[abc_columns],
        on="product_id",
        how="left",
        validate="one_to_one",
    ).merge(
        movement[movement_columns],
        on="product_id",
        how="left",
        validate="one_to_one",
    )
    products = products.sort_values(
        ["net_revenue", "product_id"],
        ascending=[False, True],
        kind="stable",
    ).reset_index(drop=True)
    products["annual_revenue_rank"] = np.arange(1, len(products) + 1)
    products["annual_completed_revenue"] = products["net_revenue"]
    products["annual_revenue_share_pct"] = products["revenue_share_pct"]
    products["annual_cumulative_revenue_pct"] = products["cumulative_revenue_pct"]
    products["generator_slow_moving_label"] = products["is_slow_moving"]
    return _normalize_frame(products)


@st.cache_data(ttl=300, show_spinner=False)
def _offline_customers() -> pd.DataFrame:
    customers = load_offline_raw("customers")
    orders = load_offline_raw("orders")
    completed = orders.loc[orders["order_status"].eq("completed")]
    order_counts = completed.groupby("customer_id").agg(
        completed_order_count_2025=("order_id", "nunique"),
        first_completed_order_date=("order_date", "min"),
    )
    customers = customers.merge(
        order_counts,
        left_on="customer_id",
        right_index=True,
        how="left",
        validate="one_to_one",
    )
    customers["completed_order_count_2025"] = (
        customers["completed_order_count_2025"].fillna(0).astype("int64")
    )
    customers["first_completed_cohort_month"] = (
        pd.to_datetime(customers["first_completed_order_date"])
        .dt.to_period("M")
        .dt.to_timestamp()
    )
    return _normalize_frame(customers)


@st.cache_data(ttl=300, show_spinner=False)
def _offline_sales() -> pd.DataFrame:
    orders = load_offline_raw("orders")
    details = load_offline_raw("order_details")
    sales = details.merge(
        orders[
            [
                "order_id",
                "customer_id",
                "order_date",
                "order_channel",
                "order_status",
                "is_synthetic",
            ]
        ],
        on="order_id",
        how="inner",
        validate="many_to_one",
        suffixes=("_line", "_order"),
    )
    sales["completed_net_revenue"] = sales["line_total"].where(
        sales["order_status"].eq("completed"),
        0,
    )
    sales["completed_units"] = sales["quantity"].where(
        sales["order_status"].eq("completed"),
        0,
    )
    sales["is_synthetic"] = (
        sales["is_synthetic_line"].astype(bool)
        & sales["is_synthetic_order"].astype(bool)
    )
    return _normalize_frame(sales)


def load_query_text_export(name: str) -> str:
    if name != "01_dataset_profile":
        raise KeyError(f"Unsupported text result export: {name}")
    path = RESULTS_ROOT / RESULT_FILES[name]
    if not path.is_file():
        raise FileNotFoundError(f"Required offline result file is missing: {path}")
    return path.read_text(encoding="utf-8")


def _normalize_frame(frame: pd.DataFrame) -> pd.DataFrame:
    normalized = frame.copy()
    for column in normalized.columns:
        if column in {
            "order_date",
            "observation_date",
            "signup_date",
            "first_completed_order_date",
            "last_completed_sale_date",
            "month_start",
            "cohort_month",
            "activity_month",
            "first_completed_cohort_month",
            "category_peak_units_month",
        }:
            normalized[column] = pd.to_datetime(normalized[column], errors="coerce")
        if column == "is_synthetic":
            normalized[column] = (
                normalized[column]
                .astype("string")
                .str.lower()
                .map({"true": True, "false": False})
                .astype("boolean")
            )
    return normalized

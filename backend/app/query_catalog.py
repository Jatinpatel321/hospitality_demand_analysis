"""Allow-listed SQL analysis catalog for the Query Explorer."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

import pandas as pd

from backend.app.config import LIVE_MODE, OFFLINE_MODE, PROJECT_ROOT, RESULTS_ROOT
from backend.app.data_service import (
    RESULT_FILES,
    load_query_text_export,
    load_offline_result,
)
from backend.app.database import read_only_statements

QUERY_CATALOG: dict[str, dict[str, Any]] = {
    "01_dataset_profile": {
        "title": "Synthetic dataset profile",
        "question": "Do the six generated tables contain the expected records and 2025 coverage?",
        "explanation": "Counts rows and synthetic labels for every table, then checks the observed order-date range.",
        "concepts": ["UNION ALL", "COUNT", "FILTER", "MIN/MAX", "date functions"],
        "interpretation": "Confirms the expected synthetic table sizes and full-year order coverage.",
        "result": "01_dataset_profile",
    },
    "02_monthly_order_volume": {
        "title": "Monthly order volume",
        "question": "How do completed orders, fulfilled units, and net revenue vary by month?",
        "explanation": "Joins completed orders to detail lines and groups by the month of the order date.",
        "concepts": ["JOIN", "CTE", "COUNT DISTINCT", "SUM", "date_trunc", "GROUP BY"],
        "interpretation": "Separates order count, unit demand, and revenue by month.",
        "result": "02_monthly_order_volume",
    },
    "03_category_catalog_baseline": {
        "title": "Category and product catalog",
        "question": "How many products and what reference price range belong to each category?",
        "explanation": "Left joins categories to products so categories remain visible even without a product.",
        "concepts": ["LEFT JOIN", "COUNT", "MIN/MAX/AVG", "GROUP BY"],
        "interpretation": "Provides catalog context; list prices are not realized sales revenue.",
        "result": "03_category_catalog_baseline",
    },
    "04_channel_status_baseline": {
        "title": "Order channel and status",
        "question": "How are order counts and completed revenue distributed by channel and status?",
        "explanation": "Aggregates order revenue at order grain before grouping by sales channel and status.",
        "concepts": ["CTE", "LEFT JOIN", "CASE/FILTER", "SUM", "GROUP BY"],
        "interpretation": "Shows channel mix while excluding cancelled orders from completed revenue.",
        "result": "04_channel_status_baseline",
    },
    "05_abc_classification": {
        "title": "ABC revenue classification",
        "question": "Which products contribute most to completed-order revenue?",
        "explanation": "Ranks completed net revenue and applies the verified 80%/95% cumulative boundary-crossing rule.",
        "concepts": ["JOIN", "CTE", "SUM OVER", "CASE", "NULLIF", "ranking"],
        "interpretation": "Prioritizes annual revenue contribution; it does not represent margin or current-period class.",
        "result": "05_abc_classification",
    },
    "06_slow_moving_products": {
        "title": "Product movement",
        "question": "Which products have relatively low completed unit sales within their category?",
        "explanation": "Ranks positive-selling products by units within category; zero-sale items are non-moving.",
        "concepts": ["LEFT JOIN", "FILTER", "NTILE", "window functions", "CASE"],
        "interpretation": "The bottom quartile is an inventory-review screen, not an automatic delisting rule.",
        "result": "06_slow_moving_products",
    },
    "07_stockout_inventory_performance": {
        "title": "Stock-out and inventory performance",
        "question": "How often did simulated within-day stock-out events occur, and how much demand was unmet?",
        "explanation": "Aggregates product-day inventory events and separates stock-out flags from zero closing stock.",
        "concepts": ["JOIN", "FILTER", "SUM", "window aggregates", "NULLIF"],
        "interpretation": "Uses flagged events / observed product-days; fill rate is weighted from fulfilled and unmet units.",
        "result": "07_stockout_inventory_performance",
    },
    "08_category_monthly_demand": {
        "title": "Category demand by month",
        "question": "How do completed units and revenue change month over month by category?",
        "explanation": "Builds a complete category-month spine and uses LAG for prior-month values and growth.",
        "concepts": [
            "CROSS JOIN",
            "LEFT JOIN",
            "generate_series",
            "LAG",
            "CASE",
            "date_trunc",
        ],
        "interpretation": "Monthly patterns describe one synthetic year and are not validated forecasts.",
        "result": "08_category_monthly_demand",
    },
    "09_customer_cohort_retention": {
        "title": "Customer cohort retention",
        "question": "What share of first-observed purchase cohorts returns in later months?",
        "explanation": "Uses each customer's first completed-purchase month in 2025 and fixed distinct cohort-size denominators.",
        "concepts": [
            "CTE",
            "COUNT DISTINCT",
            "MIN OVER",
            "generate_series",
            "window sums",
        ],
        "interpretation": "Age-month rates include only cohorts with an observable period; blanks are not zero retention.",
        "result": "09_customer_cohort_retention",
    },
    "10_business_kpis": {
        "title": "Overall business KPIs",
        "question": "What are the 2025 order, revenue, repeat-customer, and inventory KPIs?",
        "explanation": "Aggregates revenue at order grain before calculating business and inventory measures.",
        "concepts": [
            "CTE",
            "LEFT JOIN",
            "FILTER",
            "COUNT DISTINCT",
            "CROSS JOIN",
            "NULLIF",
        ],
        "interpretation": "Measures reconcile to the other analysis outputs; every value is synthetic.",
        "result": "10_business_kpis",
    },
}


def _query_path(query_id: str) -> Path:
    if query_id not in QUERY_CATALOG:
        raise KeyError("Query is not in the approved SQL catalog.")
    return PROJECT_ROOT / "sql" / "analysis" / f"{query_id}.sql"


def get_query_source(query_id: str) -> str:
    path = _query_path(query_id)
    if not path.is_file():
        raise FileNotFoundError(f"Approved SQL source file is missing: {path}")
    return path.read_text(encoding="utf-8")


def approved_statements(query_id: str) -> list[str]:
    source = get_query_source(query_id)
    source = re.sub(
        r"(?im)^\s*SET\s+search_path\s+TO\s+[^;]+;",
        "",
        source,
    )
    source = re.sub(r"(?m)^\s*--[^\n]*", "", source)
    statements = [part.strip() for part in source.split(";") if part.strip()]
    if not statements:
        raise ValueError(f"Approved query {query_id} contains no SQL statements.")
    for statement in statements:
        if not re.match(r"^(SELECT|WITH)\b", statement, flags=re.IGNORECASE):
            raise ValueError(
                f"Approved query {query_id} contains a non-read-only statement."
            )
    return statements


def offline_query_output(query_id: str) -> tuple[pd.DataFrame | None, str | None]:
    spec = QUERY_CATALOG[query_id]
    result_name = spec["result"]
    if result_name == "01_dataset_profile":
        return None, load_query_text_export(result_name)
    if result_name not in RESULT_FILES:
        raise KeyError("No verified offline output is registered for this query.")
    return load_offline_result(result_name), None


def run_approved_query(
    query_id: str,
    mode: str,
) -> dict[str, Any]:
    if query_id not in QUERY_CATALOG:
        raise KeyError("Query is not in the approved SQL catalog.")
    if mode == OFFLINE_MODE:
        frame, text_output = offline_query_output(query_id)
        return {
            "frames": [frame] if frame is not None else [],
            "text_output": text_output,
            "duration_seconds": None,
            "executed": False,
        }
    if mode != LIVE_MODE:
        raise ValueError(f"Unknown data source mode: {mode}")

    statements = approved_statements(query_id)
    start = time.perf_counter()
    frames = read_only_statements([(sql, None) for sql in statements])
    duration = time.perf_counter() - start
    return {
        "frames": frames,
        "text_output": None,
        "duration_seconds": duration,
        "executed": True,
    }


def result_file_path(query_id: str) -> Path:
    if query_id not in QUERY_CATALOG:
        raise KeyError("Query is not in the approved SQL catalog.")
    result_name = QUERY_CATALOG[query_id]["result"]
    if result_name not in RESULT_FILES:
        raise KeyError("No downloadable result file is registered.")
    return RESULTS_ROOT / RESULT_FILES[result_name]

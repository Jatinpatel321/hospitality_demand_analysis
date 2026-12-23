"""Reproducible, source-mode quality checks for dashboard datasets."""

from __future__ import annotations

from typing import Any

import pandas as pd

from backend.app.context import DashboardContext

EXPECTED_COUNTS = {
    "categories": 8,
    "products": 100,
    "customers": 500,
    "orders": 5000,
    "order_details": 15000,
    "inventory": 36500,
}


def _check(
    results: list[dict[str, Any]],
    name: str,
    passed: bool,
    detail: str,
) -> None:
    results.append(
        {
            "check": name,
            "status": "PASS" if passed else "FAIL",
            "details": detail,
        }
    )


def run_quality_checks(context: DashboardContext) -> pd.DataFrame:
    categories = context.dataset("categories")
    products = context.dataset("products")
    customers = context.dataset("customers")
    sales = context.dataset("sales")
    inventory = context.dataset("inventory")
    orders = sales[
        [
            "order_id",
            "customer_id",
            "order_date",
            "order_status",
            "is_synthetic",
        ]
    ].drop_duplicates("order_id")
    results: list[dict[str, Any]] = []

    frames = {
        "categories": categories,
        "products": products,
        "customers": customers,
        "orders": orders,
        "order_details": sales,
        "inventory": inventory,
    }
    for name, expected in EXPECTED_COUNTS.items():
        actual = len(frames[name])
        _check(
            results,
            f"{name.title()} row count",
            actual == expected,
            f"observed {actual:,}; expected {expected:,}",
        )

    keys = {
        "categories": (categories, "category_id"),
        "products": (products, "product_id"),
        "customers": (customers, "customer_id"),
        "orders": (orders, "order_id"),
        "order-details order/product grain": (
            sales,
            ["order_id", "product_id"],
        ),
        "inventory product/day grain": (
            inventory,
            ["product_id", "observation_date"],
        ),
    }
    for label, (frame, columns) in keys.items():
        duplicate_rows = int(frame.duplicated(columns).sum())
        _check(
            results,
            f"Unique {label}",
            duplicate_rows == 0,
            f"{duplicate_rows:,} duplicate rows",
        )

    all_synthetic = True
    synthetic_counts: dict[str, int] = {}
    for name, frame in frames.items():
        if "is_synthetic" not in frame:
            all_synthetic = False
            synthetic_counts[name] = -1
            continue
        synthetic = frame["is_synthetic"].astype("boolean")
        synthetic_counts[name] = int(synthetic.fillna(False).sum())
        if synthetic.isna().any() or not synthetic.all():
            all_synthetic = False
    _check(
        results,
        "Synthetic labels",
        all_synthetic,
        ", ".join(
            f"{name}: {count:,}/{len(frames[name]):,}"
            for name, count in synthetic_counts.items()
        ),
    )

    orphan_products = int(
        (~products["category_id"].isin(categories["category_id"])).sum()
    )
    orphan_sales_products = int(
        (~sales["product_id"].isin(products["product_id"])).sum()
    )
    orphan_sales_customers = int(
        (~sales["customer_id"].isin(customers["customer_id"])).sum()
    )
    orphan_inventory_products = int(
        (~inventory["product_id"].isin(products["product_id"])).sum()
    )
    _check(
        results,
        "Product category references",
        orphan_products == 0,
        f"{orphan_products:,} orphan products",
    )
    _check(
        results,
        "Sales product/customer references",
        orphan_sales_products == 0 and orphan_sales_customers == 0,
        f"{orphan_sales_products:,} orphan product IDs; "
        f"{orphan_sales_customers:,} orphan customer IDs",
    )
    _check(
        results,
        "Inventory product references",
        orphan_inventory_products == 0,
        f"{orphan_inventory_products:,} orphan inventory product IDs",
    )

    order_dates = pd.to_datetime(sales["order_date"], errors="coerce")
    order_min = order_dates.min()
    order_max = order_dates.max()
    coverage_ok = (
        pd.notna(order_min)
        and pd.notna(order_max)
        and order_min.date().isoformat() == "2025-01-01"
        and order_max.date().isoformat() == "2025-12-31"
    )
    _check(
        results,
        "2025 order-date coverage",
        coverage_ok,
        f"{order_min} through {order_max}",
    )

    inventory_keys = ["product_id", "observation_date"]
    completed_sales = sales.loc[
        sales["order_status"].eq("completed"),
        ["product_id", "order_date", "completed_units"],
    ].copy()
    completed_sales["observation_date"] = pd.to_datetime(
        completed_sales["order_date"],
        errors="coerce",
    ).dt.normalize()
    sold = (
        completed_sales.groupby(inventory_keys, as_index=False)["completed_units"]
        .sum()
        .rename(columns={"completed_units": "sales_units"})
    )
    inventory_sales = inventory[inventory_keys + ["units_sold"]].copy()
    inventory_sales["observation_date"] = pd.to_datetime(
        inventory_sales["observation_date"],
        errors="coerce",
    ).dt.normalize()
    reconciliation = inventory_sales.merge(
        sold,
        on=inventory_keys,
        how="left",
        validate="one_to_one",
    )
    reconciliation["sales_units"] = reconciliation["sales_units"].fillna(0)
    mismatch_count = int(
        reconciliation["units_sold"].ne(reconciliation["sales_units"]).sum()
    )
    _check(
        results,
        "Completed sales to inventory units",
        mismatch_count == 0,
        f"{mismatch_count:,} product-day mismatches across "
        f"{len(reconciliation):,} observations",
    )

    bad_cancelled_revenue = int(
        sales.loc[sales["order_status"].eq("cancelled"), "completed_net_revenue"]
        .ne(0)
        .sum()
    )
    _check(
        results,
        "Cancelled orders excluded from completed revenue",
        bad_cancelled_revenue == 0,
        f"{bad_cancelled_revenue:,} cancelled detail lines with non-zero completed revenue",
    )

    return pd.DataFrame(results)

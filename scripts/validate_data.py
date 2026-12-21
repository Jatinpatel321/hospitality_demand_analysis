"""Run row-count, key, relationship, date, and inventory consistency checks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from data_contract import CSV_COLUMNS, EXPECTED_ROWS, PRIMARY_KEYS, TABLES


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_tables(directory: Path) -> dict[str, pd.DataFrame]:
    frames = {}
    for table in TABLES:
        path = directory / f"{table}.csv"
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        require(list(frame.columns) == list(CSV_COLUMNS[table]), f"{table}: CSV columns differ from contract")
        require(len(frame) == EXPECTED_ROWS[table], f"{table}: expected {EXPECTED_ROWS[table]} rows, got {len(frame)}")
        frames[table] = frame
    return frames


def integer_column(frame: pd.DataFrame, column: str, table: str) -> pd.Series:
    values = pd.to_numeric(frame[column], errors="raise")
    require((values % 1 == 0).all(), f"{table}.{column}: contains non-integer values")
    return values.astype("int64")


def validate(directory: Path) -> dict[str, object]:
    frames = read_tables(directory)
    report: dict[str, object] = {
        "row_counts": {table: len(frames[table]) for table in TABLES},
        "checks": {},
    }

    for table, frame in frames.items():
        require(not frame.eq("").any().any(), f"{table}: contains blank required fields")
        for key in PRIMARY_KEYS[table]:
            require(not frame[key].duplicated().any(), f"{table}.{key}: duplicate primary-key values")
        require(
            frame["is_synthetic"].str.lower().eq("true").all(),
            f"{table}: contains a row not marked synthetic",
        )
    report["checks"]["primary_keys_unique"] = True
    report["checks"]["synthetic_labels_present"] = True

    ids = {
        "categories": set(frames["categories"]["category_id"]),
        "products": set(frames["products"]["product_id"]),
        "customers": set(frames["customers"]["customer_id"]),
        "orders": set(frames["orders"]["order_id"]),
    }
    for frame, child, parent_ids, name in (
        (frames["products"], "category_id", ids["categories"], "products.category_id"),
        (frames["orders"], "customer_id", ids["customers"], "orders.customer_id"),
        (frames["order_details"], "order_id", ids["orders"], "order_details.order_id"),
        (frames["order_details"], "product_id", ids["products"], "order_details.product_id"),
        (frames["inventory"], "product_id", ids["products"], "inventory.product_id"),
    ):
        require(set(frame[child]).issubset(parent_ids), f"{name}: orphan foreign-key values")
    report["checks"]["foreign_keys_valid"] = True

    products = frames["products"].copy()
    orders = frames["orders"].copy()
    details = frames["order_details"].copy()
    inventory = frames["inventory"].copy()
    for frame, table, columns in (
        (products, "products", ("product_id", "category_id")),
        (orders, "orders", ("order_id", "customer_id")),
        (details, "order_details", ("order_detail_id", "order_id", "product_id", "quantity")),
        (
            inventory,
            "inventory",
            ("inventory_id", "product_id", "opening_stock", "receipts", "units_sold",
             "unmet_demand_units", "closing_stock"),
        ),
    ):
        for column in columns:
            frame[column] = integer_column(frame, column, table)

    product_cost = pd.to_numeric(products["unit_cost"], errors="raise")
    product_price = pd.to_numeric(products["unit_price"], errors="raise")
    require((product_cost >= 0).all() and (product_price > 0).all(),
            "product cost or price is outside its permitted range")
    require(not products["sku"].duplicated().any(), "products.sku: duplicate SKU values")
    require(not frames["categories"]["category_name"].duplicated().any(),
            "categories.category_name: duplicate category names")
    detail_price = pd.to_numeric(details["unit_price"], errors="raise")
    discount = pd.to_numeric(details["discount_pct"], errors="raise")
    line_total = pd.to_numeric(details["line_total"], errors="raise")
    require((detail_price > 0).all() and discount.between(0, 22).all() and (line_total >= 0).all(),
            "order detail price, discount, or line total is outside its permitted range")
    exact_line_total = details["quantity"] * detail_price * (1 - discount / 100)
    require((exact_line_total.sub(line_total).abs() <= 0.0050001).all(),
            "order detail line_total does not reconcile to quantity, price, and discount")
    report["checks"]["required_fields_and_measure_ranges"] = True

    detail_counts = details.groupby("order_id").size()
    require((detail_counts == 3).all() and len(detail_counts) == EXPECTED_ROWS["orders"],
            "each order must have exactly three detail rows")
    require(not details.duplicated(["order_id", "product_id"]).any(),
            "an order contains duplicate product detail rows")
    report["checks"]["three_distinct_details_per_order"] = True

    for table, column in (
        ("customers", "signup_date"),
        ("orders", "order_date"),
        ("inventory", "observation_date"),
    ):
        parsed = pd.to_datetime(frames[table][column], format="%Y-%m-%d", errors="raise")
        if table != "customers":
            require(parsed.min() == pd.Timestamp("2025-01-01"), f"{table}.{column}: earliest date is not 2025-01-01")
            require(parsed.max() == pd.Timestamp("2025-12-31"), f"{table}.{column}: latest date is not 2025-12-31")
        frames[table][column] = parsed
    customer_signup = dict(
        zip(
            pd.to_numeric(frames["customers"]["customer_id"]).astype("int64"),
            frames["customers"]["signup_date"],
        )
    )
    require(
        (
            frames["orders"]["order_date"]
            >= orders["customer_id"].map(customer_signup)
        ).all(),
        "an order predates the customer's signup date",
    )
    report["checks"]["calendar_dates_valid"] = True

    require(frames["categories"]["category_id"].nunique() == 8, "expected eight categories")
    require(products["product_id"].nunique() == 100, "expected 100 products")
    require(frames["customers"]["customer_id"].nunique() == 500, "expected 500 customers")
    repeated_order_counts = orders.groupby("customer_id").size()
    require((repeated_order_counts > 1).any(), "no repeat customers found")
    require(products["is_slow_moving"].str.lower().eq("true").any(), "no slow-moving product metadata found")
    report["checks"]["required_entities_and_behaviours"] = True

    inventory["observation_date"] = pd.to_datetime(inventory["observation_date"], format="%Y-%m-%d")
    inventory = inventory.sort_values(["product_id", "observation_date"])
    require(not inventory.duplicated(["product_id", "observation_date"]).any(),
            "duplicate product/day inventory observations")
    require(
        (inventory["opening_stock"] + inventory["receipts"] - inventory["units_sold"]
         == inventory["closing_stock"]).all(),
        "inventory stock equation does not balance",
    )
    require(
        inventory["stockout_flag"].str.lower().isin(("true", "false")).all(),
        "inventory.stockout_flag contains an invalid boolean",
    )
    previous_close = inventory.groupby("product_id")["closing_stock"].shift(1)
    require(
        previous_close.isna().fillna(True).all()
        or (inventory.loc[previous_close.notna(), "opening_stock"].to_numpy()
            == previous_close.loc[previous_close.notna()].to_numpy()).all(),
        "inventory opening stock does not continue from the previous day",
    )
    inventory_keys = set(zip(inventory["product_id"], inventory["observation_date"].dt.strftime("%Y-%m-%d")))
    expected_keys = {
        (product_id, day.strftime("%Y-%m-%d"))
        for product_id in range(1, EXPECTED_ROWS["products"] + 1)
        for day in pd.date_range("2025-01-01", "2025-12-31")
    }
    require(inventory_keys == expected_keys, "inventory does not contain every product/day")

    completed_order_ids = set(orders.loc[orders["order_status"] == "completed", "order_id"])
    completed_details = details[details["order_id"].isin(completed_order_ids)].copy()
    detail_dates = dict(
        zip(
            orders["order_id"],
            frames["orders"]["order_date"].dt.strftime("%Y-%m-%d"),
        )
    )
    completed_details["observation_date"] = completed_details["order_id"].map(detail_dates)
    sales = completed_details.groupby(["product_id", "observation_date"])["quantity"].sum()
    inventory_sales = inventory.set_index(
        ["product_id", inventory["observation_date"].dt.strftime("%Y-%m-%d")]
    )["units_sold"]
    all_keys = sales.index.union(inventory_sales.index)
    sales = sales.reindex(all_keys, fill_value=0)
    inventory_sales = inventory_sales.reindex(all_keys, fill_value=0)
    require((sales.to_numpy() == inventory_sales.to_numpy()).all(),
            "inventory units_sold do not reconcile to completed order details")
    require(
        (
            inventory["stockout_flag"].str.lower().eq("true")
            == inventory["unmet_demand_units"].gt(0)
        ).all(),
        "stock-out flag does not match unmet demand",
    )
    require(inventory["closing_stock"].eq(0).any(), "no zero-stock observations found")
    report["checks"]["inventory_complete_and_reconciled"] = True
    report["stockout_observations"] = int(inventory["stockout_flag"].str.lower().eq("true").sum())
    report["zero_stock_observations"] = int(inventory["closing_stock"].eq(0).sum())
    report["repeat_customers"] = int((repeated_order_counts > 1).sum())
    report["revenue_completed_orders"] = round(
        float(
            pd.to_numeric(completed_details["line_total"], errors="raise").sum()
        ),
        2,
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--input-dir", type=Path, default=root / "data" / "cleaned")
    parser.add_argument("--report", type=Path, default=root / "reports" / "data_quality_report.json")
    args = parser.parse_args()
    report = validate(args.input_dir)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

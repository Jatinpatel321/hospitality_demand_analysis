"""Normalize generated CSV fields without dropping or overwriting raw rows."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from data_contract import CSV_COLUMNS, TABLES

TEXT_COLUMNS = {
    "categories": ("category_name", "description"),
    "products": ("sku", "product_name"),
    "customers": ("first_name", "last_name", "email", "guest_segment", "loyalty_tier"),
    "orders": ("order_channel", "order_status"),
    "order_details": (),
    "inventory": (),
}
DATE_COLUMNS = {
    "customers": ("signup_date",),
    "orders": ("order_date",),
    "inventory": ("observation_date",),
}


def clean_table(source: Path, target: Path, table: str) -> dict[str, int]:
    frame = pd.read_csv(source, dtype=str, keep_default_na=False)
    expected = list(CSV_COLUMNS[table])
    if list(frame.columns) != expected:
        raise ValueError(f"{source}: expected columns {expected}; received {list(frame.columns)}")
    original_rows = len(frame)
    changed_cells = 0
    for column in TEXT_COLUMNS[table]:
        cleaned = frame[column].str.strip()
        if table == "customers" and column == "email":
            cleaned = cleaned.str.lower()
        changed_cells += int((cleaned != frame[column]).sum())
        frame[column] = cleaned
    for column in DATE_COLUMNS.get(table, ()):
        parsed = pd.to_datetime(frame[column], format="%Y-%m-%d", errors="raise")
        normalized = parsed.dt.strftime("%Y-%m-%d")
        changed_cells += int((normalized != frame[column]).sum())
        frame[column] = normalized
    for column in ("is_synthetic", "is_slow_moving", "stockout_flag"):
        if column in frame:
            normalized = frame[column].str.strip().str.lower()
            invalid = ~normalized.isin(("true", "false"))
            if invalid.any():
                raise ValueError(f"{source}: invalid boolean in {column}")
            changed_cells += int((normalized != frame[column]).sum())
            frame[column] = normalized
    if len(frame) != original_rows:
        raise RuntimeError(f"{table}: cleaning unexpectedly changed the row count")
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False, lineterminator="\n")
    return {
        "input_rows": original_rows,
        "output_rows": len(frame),
        "normalized_cells": changed_cells,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--input-dir", type=Path, default=root / "data" / "raw")
    parser.add_argument("--output-dir", type=Path, default=root / "data" / "cleaned")
    parser.add_argument("--report", type=Path, default=root / "reports" / "cleaning_report.json")
    args = parser.parse_args()
    report = {}
    for table in TABLES:
        report[table] = clean_table(
            args.input_dir / f"{table}.csv",
            args.output_dir / f"{table}.csv",
            table,
        )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

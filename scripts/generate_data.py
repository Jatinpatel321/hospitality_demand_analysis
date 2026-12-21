"""Generate fixed-seed synthetic hospitality demand data for calendar 2025."""

from __future__ import annotations

import argparse
import random
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

from data_contract import CSV_COLUMNS, EXPECTED_ROWS, TABLES

SEED = 20251226
START_DATE = date(2025, 1, 1)
END_DATE = date(2025, 12, 31)
CATEGORY_NAMES = (
    "Rooms and Comfort",
    "Food and Beverage",
    "Spa and Wellness",
    "Experiences",
    "Events and Meetings",
    "Retail and Souvenirs",
    "Housekeeping",
    "Minibar",
)
PRODUCT_WORDS = {
    "Rooms and Comfort": ("Heritage", "Linen", "Suite", "Garden", "Bath"),
    "Food and Beverage": ("Breakfast", "Tasting", "Seasonal", "Chef", "Tea"),
    "Spa and Wellness": ("Aroma", "Thermal", "Massage", "Botanical", "Calm"),
    "Experiences": ("Estate", "Guided", "Cultural", "Sunset", "Local"),
    "Events and Meetings": ("Banquet", "Meeting", "Celebration", "Garden", "AV"),
    "Retail and Souvenirs": ("Artisan", "Heritage", "Craft", "Keepsake", "Local"),
    "Housekeeping": ("Laundry", "Turn-down", "Premium", "Eco", "Care"),
    "Minibar": ("Local", "Seasonal", "Sparkling", "Gourmet", "Classic"),
}
MONTH_WEIGHTS = np.array(
    [0.06, 0.07, 0.08, 0.08, 0.09, 0.10, 0.12, 0.11, 0.09, 0.07, 0.06, 0.07]
)
SEGMENTS = ("leisure", "business", "wellness", "event")
SEGMENT_WEIGHTS = np.array([0.52, 0.25, 0.15, 0.08])
SEGMENT_CATEGORY_PREFERENCES = {
    "leisure": np.array([0.10, 0.18, 0.12, 0.18, 0.08, 0.15, 0.07, 0.12]),
    "business": np.array([0.19, 0.18, 0.06, 0.07, 0.24, 0.07, 0.08, 0.11]),
    "wellness": np.array([0.10, 0.12, 0.36, 0.13, 0.04, 0.09, 0.07, 0.09]),
    "event": np.array([0.10, 0.18, 0.05, 0.12, 0.38, 0.07, 0.04, 0.06]),
}
CHANNELS = {
    "leisure": (("direct", "website", "online_travel_agency"), (0.38, 0.36, 0.26)),
    "business": (("corporate", "direct", "website"), (0.62, 0.25, 0.13)),
    "wellness": (("direct", "website", "phone"), (0.48, 0.37, 0.15)),
    "event": (("corporate", "phone", "direct"), (0.58, 0.27, 0.15)),
}
CATEGORY_SEASONALITY = {
    "Rooms and Comfort": (1.0, 1.0, 1.0, 1.0, 1.0, 1.02, 1.04, 1.04, 1.0, 0.98, 1.0, 1.12),
    "Food and Beverage": (1.10, 1.0, 1.0, 1.0, 1.02, 1.06, 1.10, 1.08, 1.02, 1.0, 1.04, 1.18),
    "Spa and Wellness": (1.22, 1.15, 1.04, 1.0, 0.98, 0.96, 0.94, 0.94, 0.98, 1.04, 1.12, 1.26),
    "Experiences": (0.78, 0.82, 0.92, 1.0, 1.06, 1.18, 1.32, 1.30, 1.12, 1.0, 0.84, 0.80),
    "Events and Meetings": (1.10, 1.0, 1.02, 1.04, 1.05, 1.0, 0.92, 0.90, 1.04, 1.12, 1.18, 1.24),
    "Retail and Souvenirs": (0.82, 0.84, 0.90, 0.94, 0.98, 1.0, 1.08, 1.12, 1.06, 1.0, 1.12, 1.48),
    "Housekeeping": (1.0,) * 12,
    "Minibar": (0.92, 0.92, 0.96, 1.0, 1.05, 1.16, 1.25, 1.24, 1.10, 1.0, 0.94, 1.04),
}
PRICE_RANGES = {
    "Rooms and Comfort": (18, 260),
    "Food and Beverage": (8, 95),
    "Spa and Wellness": (25, 320),
    "Experiences": (18, 180),
    "Events and Meetings": (35, 550),
    "Retail and Souvenirs": (6, 125),
    "Housekeeping": (4, 45),
    "Minibar": (5, 48),
}


def money(value: Decimal | float | int) -> str:
    return str(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def month_day(rng: np.random.Generator) -> date:
    month = int(rng.choice(np.arange(1, 13), p=MONTH_WEIGHTS))
    first = date(2025, month, 1)
    if month == 12:
        next_month = date(2026, 1, 1)
    else:
        next_month = date(2025, month + 1, 1)
    return first + timedelta(days=int(rng.integers(0, (next_month - first).days)))


def make_categories() -> list[dict[str, object]]:
    descriptions = (
        "Synthetic guest-room comfort and amenity demand.",
        "Synthetic dining, beverage, and food-service demand.",
        "Synthetic spa treatment and wellness demand.",
        "Synthetic local activity and guest-experience demand.",
        "Synthetic meeting, celebration, and event demand.",
        "Synthetic retail and heritage-souvenir demand.",
        "Synthetic housekeeping and laundry demand.",
        "Synthetic in-room minibar demand.",
    )
    return [
        {
            "category_id": idx,
            "category_name": name,
            "description": descriptions[idx - 1],
            "is_synthetic": True,
        }
        for idx, name in enumerate(CATEGORY_NAMES, start=1)
    ]


def make_products(rng: np.random.Generator) -> list[dict[str, object]]:
    category_ids = list(range(1, len(CATEGORY_NAMES) + 1))
    category_assignments = np.resize(category_ids, EXPECTED_ROWS["products"])
    rng.shuffle(category_assignments)
    slow_indices = set(rng.choice(np.arange(100), size=15, replace=False).tolist())
    words = {
        name: tuple(word for word in PRODUCT_WORDS[name] if word.strip())
        for name in CATEGORY_NAMES
    }
    used_names: set[str] = set()
    products = []
    for idx, category_id in enumerate(category_assignments, start=1):
        category_name = CATEGORY_NAMES[int(category_id) - 1]
        low, high = PRICE_RANGES[category_name]
        price = Decimal(str(rng.uniform(low, high))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        cost = (price * Decimal(str(rng.uniform(0.28, 0.68)))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        first, second = rng.choice(words[category_name], size=2, replace=True)
        name = f"{first} {second} {category_name} item {idx:03d}"
        while name in used_names:
            name = f"{first} {second} {category_name} item {idx:03d}X"
        used_names.add(name)
        products.append(
            {
                "product_id": idx,
                "category_id": int(category_id),
                "sku": f"HTL-{idx:04d}",
                "product_name": name,
                "unit_cost": money(cost),
                "unit_price": money(price),
                "is_slow_moving": idx - 1 in slow_indices,
                "is_synthetic": True,
            }
        )
    return products


def make_customers(rng: np.random.Generator, fake: Faker) -> list[dict[str, object]]:
    customers = []
    for customer_id in range(1, EXPECTED_ROWS["customers"] + 1):
        segment = str(rng.choice(SEGMENTS, p=SEGMENT_WEIGHTS))
        tier = str(rng.choice(("standard", "silver", "gold", "platinum"), p=(0.56, 0.25, 0.14, 0.05)))
        signup = fake.date_between_dates(
            date_start=date(2024, 1, 1), date_end=date(2024, 12, 31)
        )
        customers.append(
            {
                "customer_id": customer_id,
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "email": f"guest{customer_id:04d}@example.test",
                "guest_segment": segment,
                "loyalty_tier": tier,
                "signup_date": signup.isoformat(),
                "is_synthetic": True,
            }
        )
    return customers


def make_orders_and_details(
    rng: np.random.Generator,
    customers: list[dict[str, object]],
    products: list[dict[str, object]],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    customer_ids = np.arange(1, len(customers) + 1)
    preferences = np.array(
        [
            {"standard": 1.0, "silver": 1.2, "gold": 1.45, "platinum": 1.8}[
                str(customer["loyalty_tier"])
            ]
            for customer in customers
        ]
    )
    frequency_weights = rng.lognormal(mean=0.0, sigma=1.05, size=len(customers)) * preferences
    repeated_customers = rng.choice(
        customer_ids,
        size=EXPECTED_ROWS["orders"] - len(customers),
        replace=True,
        p=frequency_weights / frequency_weights.sum(),
    )
    assigned_customers = np.concatenate((customer_ids, repeated_customers))
    rng.shuffle(assigned_customers)
    customer_by_id = {int(row["customer_id"]): row for row in customers}
    product_ids = np.array([int(row["product_id"]) for row in products])
    product_categories = np.array([int(row["category_id"]) - 1 for row in products])
    product_prices = np.array([float(row["unit_price"]) for row in products])
    product_slow = np.array([bool(row["is_slow_moving"]) for row in products])
    category_slowdown = np.where(product_slow, 0.13, 1.0)
    orders = []
    details = []
    for order_id, customer_id in enumerate(assigned_customers, start=1):
        customer = customer_by_id[int(customer_id)]
        segment = str(customer["guest_segment"])
        order_date = month_day(rng)
        orders.append(
            {
                "order_id": order_id,
                "customer_id": int(customer_id),
                "order_date": order_date.isoformat(),
                "order_channel": str(
                    rng.choice(CHANNELS[segment][0], p=CHANNELS[segment][1])
                ),
                "order_status": str(rng.choice(("completed", "cancelled"), p=(0.975, 0.025))),
                "is_synthetic": True,
            }
        )
        seasonal = np.array(
            [
                CATEGORY_SEASONALITY[category][order_date.month - 1]
                for category in CATEGORY_NAMES
            ]
        )
        category_preference = SEGMENT_CATEGORY_PREFERENCES[segment]
        product_weights = (
            category_preference[product_categories] * seasonal[product_categories] * category_slowdown
        )
        product_weights /= product_weights.sum()
        chosen = rng.choice(product_ids, size=3, replace=False, p=product_weights)
        base_quantity = {"leisure": 1.5, "business": 1.15, "wellness": 1.35, "event": 1.8}[segment]
        loyalty_addon = {"standard": 0.0, "silver": 0.1, "gold": 0.25, "platinum": 0.4}[
            str(customer["loyalty_tier"])
        ]
        for product_id in chosen:
            product_index = int(product_id) - 1
            quantity = max(1, min(6, int(rng.poisson(base_quantity + loyalty_addon)) + 1))
            channel = str(orders[-1]["order_channel"])
            loyalty_discount = {"standard": 0, "silver": 3, "gold": 6, "platinum": 9}[
                str(customer["loyalty_tier"])
            ]
            discount = min(
                22,
                int(loyalty_discount + rng.choice((0, 0, 0, 3, 5)) + (4 if channel == "corporate" else 0)),
            )
            price = Decimal(
                str(product_prices[product_index] * float(rng.uniform(0.97, 1.04)))
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            total = (
                Decimal(quantity)
                * price
                * (Decimal(100 - discount) / Decimal(100))
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            details.append(
                {
                    "order_detail_id": len(details) + 1,
                    "order_id": order_id,
                    "product_id": int(product_id),
                    "quantity": quantity,
                    "unit_price": money(price),
                    "discount_pct": money(discount),
                    "line_total": money(total),
                    "is_synthetic": True,
                }
            )
    return orders, details


def make_inventory(
    rng: np.random.Generator,
    products: list[dict[str, object]],
    orders: list[dict[str, object]],
    details: list[dict[str, object]],
) -> list[dict[str, object]]:
    completed_order_ids = {
        int(order["order_id"])
        for order in orders
        if order["order_status"] == "completed"
    }
    order_date = {int(order["order_id"]): str(order["order_date"]) for order in orders}
    sales: dict[tuple[int, str], int] = defaultdict(int)
    for detail in details:
        order_id = int(detail["order_id"])
        if order_id in completed_order_ids:
            sales[(int(detail["product_id"]), order_date[order_id])] += int(detail["quantity"])

    observations = []
    inventory_id = 1
    all_dates = [START_DATE + timedelta(days=offset) for offset in range(365)]
    for product in products:
        product_id = int(product["product_id"])
        previous_close = 0 if product_id <= 5 else int(rng.integers(4, 16))
        slow = bool(product["is_slow_moving"])
        for observation_date in all_dates:
            key = (product_id, observation_date.isoformat())
            sold = sales.get(key, 0)
            forced_zero = product_id <= 5 and observation_date <= START_DATE + timedelta(days=6)
            stockout = forced_zero or bool(rng.random() < 0.015)
            if forced_zero:
                closing = 0
            else:
                target = int(rng.integers(3, 8) if slow else rng.integers(7, 22))
                closing = max(target, previous_close - sold)
            receipts = max(0, sold + closing - previous_close)
            unmet = int(rng.integers(1, 5)) if stockout else 0
            observations.append(
                {
                    "inventory_id": inventory_id,
                    "product_id": product_id,
                    "observation_date": observation_date.isoformat(),
                    "opening_stock": previous_close,
                    "receipts": receipts,
                    "units_sold": sold,
                    "unmet_demand_units": unmet,
                    "closing_stock": closing,
                    "stockout_flag": stockout,
                    "is_synthetic": True,
                }
            )
            previous_close = closing
            inventory_id += 1
    return observations


def write_csvs(output_dir: Path, tables: dict[str, list[dict[str, object]]]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for table in TABLES:
        frame = pd.DataFrame(tables[table], columns=CSV_COLUMNS[table])
        target = output_dir / f"{table}.csv"
        frame.to_csv(target, index=False, lineterminator="\n")
        print(f"Wrote {len(frame):,} rows: {target.as_posix()}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "raw",
    )
    args = parser.parse_args()
    random.seed(SEED)
    rng = np.random.default_rng(SEED)
    fake = Faker("en_US")
    fake.seed_instance(SEED)

    categories = make_categories()
    products = make_products(rng)
    customers = make_customers(rng, fake)
    orders, details = make_orders_and_details(rng, customers, products)
    inventory = make_inventory(rng, products, orders, details)
    tables = {
        "categories": categories,
        "products": products,
        "customers": customers,
        "orders": orders,
        "order_details": details,
        "inventory": inventory,
    }
    for name, rows in tables.items():
        if len(rows) != EXPECTED_ROWS[name]:
            raise RuntimeError(f"{name} produced {len(rows)} rows; expected {EXPECTED_ROWS[name]}")
    write_csvs(args.output_dir, tables)
    print(f"Generation complete; seed={SEED}. All rows are marked synthetic.")


if __name__ == "__main__":
    main()

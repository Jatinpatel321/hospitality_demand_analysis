"""Shared dataset names, counts, and CSV column contracts."""

TABLES = (
    "categories",
    "products",
    "customers",
    "orders",
    "order_details",
    "inventory",
)

EXPECTED_ROWS = {
    "categories": 8,
    "products": 100,
    "customers": 500,
    "orders": 5_000,
    "order_details": 15_000,
    "inventory": 36_500,
}

CSV_COLUMNS = {
    "categories": (
        "category_id",
        "category_name",
        "description",
        "is_synthetic",
    ),
    "products": (
        "product_id",
        "category_id",
        "sku",
        "product_name",
        "unit_cost",
        "unit_price",
        "is_slow_moving",
        "is_synthetic",
    ),
    "customers": (
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "guest_segment",
        "loyalty_tier",
        "signup_date",
        "is_synthetic",
    ),
    "orders": (
        "order_id",
        "customer_id",
        "order_date",
        "order_channel",
        "order_status",
        "is_synthetic",
    ),
    "order_details": (
        "order_detail_id",
        "order_id",
        "product_id",
        "quantity",
        "unit_price",
        "discount_pct",
        "line_total",
        "is_synthetic",
    ),
    "inventory": (
        "inventory_id",
        "product_id",
        "observation_date",
        "opening_stock",
        "receipts",
        "units_sold",
        "unmet_demand_units",
        "closing_stock",
        "stockout_flag",
        "is_synthetic",
    ),
}

PRIMARY_KEYS = {
    "categories": ("category_id",),
    "products": ("product_id",),
    "customers": ("customer_id",),
    "orders": ("order_id",),
    "order_details": ("order_detail_id",),
    "inventory": ("inventory_id",),
}

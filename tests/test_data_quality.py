from __future__ import annotations

import pandas as pd

from backend.app.context import DashboardContext
from backend.app.data_quality import run_quality_checks
from backend.app.filters import DashboardFilters


def test_quality_checks_detect_valid_and_invalid_synthetic_contract() -> None:
    context = DashboardContext(
        mode="Offline demonstration",
        page_name="Data Quality",
        filters=DashboardFilters(),
    )
    categories = pd.DataFrame(
        [{"category_id": 1, "is_synthetic": True}]
    )
    products = pd.DataFrame(
        [
            {
                "product_id": 1,
                "category_id": 1,
                "is_synthetic": True,
            }
        ]
    )
    customers = pd.DataFrame(
        [{"customer_id": 1, "is_synthetic": True}]
    )
    sales = pd.DataFrame(
        [
            {
                "order_id": 1,
                "customer_id": 1,
                "product_id": 1,
                "order_date": "2025-01-01",
                "observation_date": "2025-01-01",
                "order_status": "completed",
                "completed_units": 2,
                "completed_net_revenue": 20.0,
                "is_synthetic": True,
            }
        ]
    )
    inventory = pd.DataFrame(
        [
            {
                "inventory_id": 1,
                "product_id": 1,
                "observation_date": "2025-01-01",
                "units_sold": 2,
                "stockout_flag": False,
                "closing_stock": 3,
                "unmet_demand_units": 0,
                "is_synthetic": True,
            }
        ]
    )
    for name, frame in (
        ("categories", categories),
        ("products", products),
        ("customers", customers),
        ("sales", sales),
        ("inventory", inventory),
    ):
        context.seed_dataset(name, frame)

    report = run_quality_checks(context)
    checks = report.set_index("check")
    assert checks.loc["Product category references", "status"] == "PASS"
    assert checks.loc["Completed sales to inventory units", "status"] == "PASS"
    assert checks.loc["2025 order-date coverage", "status"] == "FAIL"
    assert checks.loc["Products row count", "status"] == "FAIL"

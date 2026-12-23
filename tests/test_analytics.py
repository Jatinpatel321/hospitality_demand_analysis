from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from backend.app.analytics import calculate_kpis, filter_sales, monthly_demand
from backend.app.filters import DashboardFilters


@pytest.fixture
def products() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "product_id": 1,
                "category_id": 1,
                "category_name": "Rooms",
                "abc_class": "A",
                "movement_status": "regular",
            }
        ]
    )


@pytest.fixture
def categories() -> pd.DataFrame:
    return pd.DataFrame(
        [{"category_id": 1, "category_name": "Rooms"}]
    )


@pytest.fixture
def sales() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "order_id": 1,
                "customer_id": 1,
                "product_id": 1,
                "order_date": "2025-01-01",
                "order_status": "completed",
                "completed_units": 10,
                "completed_net_revenue": 100.0,
            },
            {
                "order_id": 2,
                "customer_id": 1,
                "product_id": 1,
                "order_date": "2025-01-20",
                "order_status": "completed",
                "completed_units": 5,
                "completed_net_revenue": 50.0,
            },
            {
                "order_id": 3,
                "customer_id": 2,
                "product_id": 1,
                "order_date": "2025-02-05",
                "order_status": "completed",
                "completed_units": 20,
                "completed_net_revenue": 200.0,
            },
            {
                "order_id": 4,
                "customer_id": 1,
                "product_id": 1,
                "order_date": "2025-02-15",
                "order_status": "cancelled",
                "completed_units": 0,
                "completed_net_revenue": 0.0,
            },
            {
                "order_id": 5,
                "customer_id": 2,
                "product_id": 1,
                "order_date": "2025-03-05",
                "order_status": "completed",
                "completed_units": 10,
                "completed_net_revenue": 150.0,
            },
        ]
    )


@pytest.fixture
def inventory() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "inventory_id": 1,
                "product_id": 1,
                "observation_date": "2025-01-01",
                "stockout_flag": True,
                "closing_stock": 0,
                "unmet_demand_units": 2,
                "units_sold": 4,
            },
            {
                "inventory_id": 2,
                "product_id": 1,
                "observation_date": "2025-02-05",
                "stockout_flag": False,
                "closing_stock": 5,
                "unmet_demand_units": 0,
                "units_sold": 3,
            },
        ]
    )


def test_empty_status_selection_returns_no_sales(
    sales: pd.DataFrame,
    products: pd.DataFrame,
) -> None:
    selected = filter_sales(
        sales,
        products,
        DashboardFilters(order_statuses=()),
    )
    assert selected.empty


def test_cancellation_rate_uses_all_statuses_even_when_filtered(
    sales: pd.DataFrame,
    inventory: pd.DataFrame,
    products: pd.DataFrame,
) -> None:
    customers = pd.DataFrame({"customer_id": [1, 2]})
    kpis = calculate_kpis(
        sales,
        inventory,
        customers,
        products,
        DashboardFilters(order_statuses=("completed",)),
    )

    assert kpis["completed_orders"] == 4
    assert kpis["cancelled_orders"] == 0
    assert kpis["cancellation_rate"] == pytest.approx(0.2)
    assert kpis["repeat_purchasers"] == 2
    assert kpis["repeat_purchase_rate"] == pytest.approx(1.0)
    assert kpis["average_order_value"] == pytest.approx(125.0)
    assert kpis["stockout_frequency"] == pytest.approx(0.5)
    assert kpis["inventory_fill_rate"] == pytest.approx(7 / 9)


def test_monthly_demand_respects_partial_date_range_and_suppresses_partial_growth(
    sales: pd.DataFrame,
    products: pd.DataFrame,
    categories: pd.DataFrame,
) -> None:
    monthly = monthly_demand(
        sales,
        products,
        categories,
        DashboardFilters(
            start_date=date(2025, 1, 15),
            end_date=date(2025, 2, 28),
        ),
    ).set_index("month_start")

    january = monthly.loc[pd.Timestamp("2025-01-01")]
    february = monthly.loc[pd.Timestamp("2025-02-01")]
    assert january["completed_units"] == 5
    assert pd.isna(january["unit_demand_mom_growth_pct"])
    assert february["completed_units"] == 20
    assert pd.isna(february["unit_demand_mom_growth_pct"])


def test_monthly_growth_compares_complete_adjacent_months(
    sales: pd.DataFrame,
    products: pd.DataFrame,
    categories: pd.DataFrame,
) -> None:
    monthly = monthly_demand(
        sales,
        products,
        categories,
        DashboardFilters(
            start_date=date(2025, 1, 1),
            end_date=date(2025, 2, 28),
        ),
    ).set_index("month_start")
    february = monthly.loc[pd.Timestamp("2025-02-01")]
    assert february["unit_demand_mom_growth_pct"] == pytest.approx(100 / 3)


def test_monthly_demand_has_no_growth_when_prior_period_is_zero(
    products: pd.DataFrame,
    categories: pd.DataFrame,
) -> None:
    sales = pd.DataFrame(
        [
            {
                "order_id": 1,
                "customer_id": 1,
                "product_id": 1,
                "order_date": "2025-01-10",
                "order_status": "completed",
                "completed_units": 0,
                "completed_net_revenue": 0.0,
            },
            {
                "order_id": 2,
                "customer_id": 1,
                "product_id": 1,
                "order_date": "2025-02-10",
                "order_status": "completed",
                "completed_units": 4,
                "completed_net_revenue": 40.0,
            },
        ]
    )
    monthly = monthly_demand(
        sales,
        products,
        categories,
        DashboardFilters(),
    )
    february = monthly.loc[
        monthly["month_start"].eq(pd.Timestamp("2025-02-01"))
    ].iloc[0]
    assert pd.isna(february["unit_demand_mom_growth_pct"])
    assert pd.isna(february["revenue_mom_growth_pct"])

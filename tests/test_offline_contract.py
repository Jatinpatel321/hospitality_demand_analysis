from __future__ import annotations

import pytest

from backend.app.analytics import calculate_kpis, monthly_demand
from backend.app.context import DashboardContext
from backend.app.data_quality import run_quality_checks
from backend.app.data_service import load_dataset, load_offline_result
from backend.app.filters import DashboardFilters
from backend.app.cohorts import _cohort_columns


def _offline_context() -> DashboardContext:
    context = DashboardContext(
        mode="Offline demonstration",
        page_name="Executive Overview",
        filters=DashboardFilters(),
    )
    for name in ("categories", "products", "customers", "sales", "inventory"):
        frame = load_dataset(context.mode, name)
        context.seed_dataset(name, frame)
        if name == "categories":
            context.categories = frame
        elif name == "products":
            context.products = frame
    return context


def test_real_offline_data_quality_and_kpis_reconcile() -> None:
    context = _offline_context()
    quality = run_quality_checks(context)
    assert quality["status"].eq("PASS").all(), quality.to_string(index=False)

    metrics = calculate_kpis(
        context.dataset("sales"),
        context.dataset("inventory"),
        context.dataset("customers"),
        context.products,
        DashboardFilters(),
    )
    assert metrics["total_revenue"] == pytest.approx(3854111.10)
    assert metrics["total_orders"] == 5000
    assert metrics["completed_orders"] == 4874
    assert metrics["cancelled_orders"] == 126
    assert metrics["repeat_purchasers"] == 459
    assert metrics["stockout_product_days"] == 600
    assert metrics["observed_inventory_days"] == 36500
    assert metrics["unmet_demand_units"] == 1551
    assert metrics["inventory_fill_rate"] == pytest.approx(0.959105)


def test_offline_monthly_demand_matches_saved_postgresql_export() -> None:
    context = _offline_context()
    actual = monthly_demand(
        context.dataset("sales"),
        context.products,
        context.categories,
        DashboardFilters(),
    )
    saved = load_offline_result("08_category_monthly_demand")
    key = ["category_id", "month_start"]
    actual = actual.sort_values(key).reset_index(drop=True)
    saved = saved.sort_values(key).reset_index(drop=True)

    assert len(actual) == 96
    assert actual["completed_units"].tolist() == saved["completed_units"].tolist()
    assert actual["completed_net_revenue"].tolist() == pytest.approx(
        saved["completed_net_revenue"].tolist(),
        abs=1e-8,
    )
    assert actual["unit_demand_mom_growth_pct"].tolist() == pytest.approx(
        saved["unit_demand_mom_growth_pct"].tolist(),
        abs=0.000051,
        nan_ok=True,
    )
    assert actual["revenue_mom_growth_pct"].tolist() == pytest.approx(
        saved["revenue_mom_growth_pct"].tolist(),
        abs=0.000051,
        nan_ok=True,
    )


def test_offline_cohort_age_one_uses_fixed_eligible_denominator() -> None:
    cohorts = _cohort_columns(load_dataset("Offline demonstration", "cohorts"))
    age_one = cohorts.loc[cohorts["cohort_age_month"].eq(1)].iloc[0]
    assert age_one["weighted_retained_customers"] == 200
    assert age_one["weighted_cohort_customers"] == 494
    assert age_one["weighted_retention_rate"] == 0.404858

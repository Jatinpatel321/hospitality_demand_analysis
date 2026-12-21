"""Validate exported PostgreSQL analysis results and cross-query invariants."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "reports" / "results"
FOUR_PLACES = Decimal("0.0001")


def read_csv(name: str) -> list[dict[str, str]]:
    path = RESULTS / name
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        raise ValueError(f"{path} contains no data rows")
    return rows


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def decimal(row: dict[str, str], field: str) -> Decimal:
    return Decimal(row[field])


def rounded_pct(numerator: Decimal, denominator: Decimal) -> Decimal:
    return (numerator * 100 / denominator).quantize(
        FOUR_PLACES,
        rounding=ROUND_HALF_UP,
    )


def next_month(month_start: str, offset: int) -> str:
    year, month, _ = map(int, month_start.split("-"))
    absolute_month = year * 12 + month - 1 + offset
    return f"{absolute_month // 12:04d}-{absolute_month % 12 + 1:02d}-01"


def validate_abc() -> dict[str, object]:
    rows = read_csv("05_abc_classification.csv")
    require(len(rows) == 100, "ABC output must contain all 100 products")
    require(len({row["product_id"] for row in rows}) == 100, "ABC output has duplicate products")
    total = sum((decimal(row, "net_revenue") for row in rows), Decimal(0))
    require(total > 0, "ABC revenue total must be positive")

    cumulative = Decimal(0)
    class_totals: dict[str, Decimal] = defaultdict(Decimal)
    class_counts: dict[str, int] = defaultdict(int)
    for row in rows:
        revenue = decimal(row, "net_revenue")
        previous_cumulative = cumulative
        cumulative += revenue
        expected_class = (
            "C"
            if total == 0
            else "A"
            if previous_cumulative < total * Decimal("0.80")
            else "B"
            if previous_cumulative < total * Decimal("0.95")
            else "C"
        )
        require(row["abc_class"] == expected_class, "ABC class violates the documented 80/95 boundary rule")
        require(
            decimal(row, "cumulative_revenue_pct")
            == rounded_pct(cumulative, total),
            "ABC cumulative contribution does not reconcile",
        )
        class_totals[row["abc_class"]] += revenue
        class_counts[row["abc_class"]] += 1
    require(cumulative == total, "ABC product revenues do not reconcile to total revenue")
    for row in rows:
        label = row["abc_class"]
        require(int(row["class_product_count"]) == class_counts[label], "ABC class product count mismatch")
        require(Decimal(row["class_net_revenue"]) == class_totals[label], "ABC class revenue mismatch")
        require(
            Decimal(row["class_revenue_share_pct"])
            == rounded_pct(class_totals[label], total),
            "ABC class revenue contribution mismatch",
        )
    return {
        "rows": len(rows),
        "total_completed_revenue": str(total),
        "class_product_counts": dict(class_counts),
        "class_revenue": {key: str(value) for key, value in class_totals.items()},
    }


def expected_ntile_quartiles(rows: list[dict[str, str]]) -> dict[str, int]:
    ordered = sorted(
        rows,
        key=lambda row: (int(row["completed_units_sold"]), int(row["product_id"])),
    )
    quotient, remainder = divmod(len(ordered), 4)
    larger_bucket_rows = (quotient + 1) * remainder
    assignments: dict[str, int] = {}
    for index, row in enumerate(ordered):
        if index < larger_bucket_rows:
            quartile = index // (quotient + 1) + 1
        else:
            quartile = remainder + (index - larger_bucket_rows) // quotient + 1
        assignments[row["product_id"]] = quartile
    return assignments


def validate_slow_movers() -> dict[str, object]:
    rows = read_csv("06_slow_moving_products.csv")
    require(len(rows) == 100, "movement output must contain all 100 products")
    require(len({row["product_id"] for row in rows}) == 100, "movement output has duplicate products")
    by_category: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        if int(row["completed_units_sold"]) > 0:
            by_category[row["category_name"]].append(row)

    expected = {}
    for category_rows in by_category.values():
        expected.update(expected_ntile_quartiles(category_rows))

    counts: dict[str, int] = defaultdict(int)
    for row in rows:
        units = int(row["completed_units_sold"])
        if units == 0:
            require(row["movement_status"] == "non-moving", "zero-sales product is not non-moving")
            require(row["category_sales_quartile"] == "", "non-moving product should not have a sales quartile")
        else:
            quartile = expected[row["product_id"]]
            require(int(row["category_sales_quartile"]) == quartile, "category sales quartile mismatch")
            expected_status = "slow-moving" if quartile == 1 else "regular"
            require(row["movement_status"] == expected_status, "movement label does not match the category quartile")
        counts[row["movement_status"]] += 1
    return {"rows": len(rows), "movement_status_counts": dict(counts)}


def validate_stockouts(kpi: dict[str, str]) -> dict[str, object]:
    rows = read_csv("07_stockout_inventory_performance.csv")
    require(len(rows) == 100, "inventory analysis must contain all 100 products")
    require(len({row["product_id"] for row in rows}) == 100, "inventory output has duplicate products")
    observed_days = stockout_days = zero_closing_days = unmet_units = fulfilled = demand = 0
    category_groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        days = int(row["observed_days"])
        flags = int(row["stockout_days"])
        zeros = int(row["zero_closing_stock_days"])
        require(days == 365, "each product must have 365 inventory observations")
        require(0 <= flags <= days, "stockout day count is outside its denominator")
        require(
            decimal(row, "stockout_frequency_pct")
            == rounded_pct(Decimal(flags), Decimal(days)),
            "product stockout percentage does not match flagged days / observed days",
        )
        filled = int(row["fulfilled_units"])
        estimated = int(row["estimated_demand_units"])
        require(estimated == filled + int(row["unmet_demand_units"]), "estimated demand does not reconcile")
        expected_fill = Decimal(0) if estimated == 0 else rounded_pct(Decimal(filled), Decimal(estimated))
        require(decimal(row, "estimated_fill_rate_pct") == expected_fill, "product fill rate denominator mismatch")
        category_groups[row["category_name"]].append(row)
        observed_days += days
        stockout_days += flags
        zero_closing_days += zeros
        unmet_units += int(row["unmet_demand_units"])
        fulfilled += filled
        demand += estimated
    require(observed_days == 36_500, "inventory observations do not cover 100 products x 365 days")
    for group in category_groups.values():
        representative = group[0]
        category_flags = sum(int(row["stockout_days"]) for row in group)
        category_observations = sum(int(row["observed_days"]) for row in group)
        category_unmet = sum(int(row["unmet_demand_units"]) for row in group)
        require(int(representative["category_stockout_days"]) == category_flags,
                "category stock-out window total mismatch")
        require(int(representative["category_observed_days"]) == category_observations,
                "category observation window total mismatch")
        require(int(representative["category_unmet_demand_units"]) == category_unmet,
                "category unmet-demand window total mismatch")
        require(
            decimal(representative, "category_stockout_frequency_pct")
            == rounded_pct(Decimal(category_flags), Decimal(category_observations)),
            "category stock-out frequency denominator mismatch",
        )
    require(stockout_days == int(kpi["stockout_days"]), "product stock-out totals do not reconcile to KPIs")
    require(zero_closing_days == int(kpi["zero_closing_stock_days"]),
            "product zero-closing-stock totals do not reconcile to KPIs")
    return {
        "products": len(rows),
        "observed_days": observed_days,
        "stockout_days": stockout_days,
        "zero_closing_stock_days": zero_closing_days,
        "unmet_demand_units": unmet_units,
        "fulfilled_units": fulfilled,
        "estimated_demand_units": demand,
        "stockout_frequency_pct": str(rounded_pct(Decimal(stockout_days), Decimal(observed_days))),
        "estimated_fill_rate_pct": str(rounded_pct(Decimal(fulfilled), Decimal(demand))),
    }


def validate_category_months(kpi: dict[str, str]) -> dict[str, object]:
    rows = read_csv("08_category_monthly_demand.csv")
    require(len(rows) == 96, "monthly category output must contain 8 categories x 12 months")
    by_category: dict[str, list[dict[str, str]]] = defaultdict(list)
    require(
        len({(row["category_id"], row["month_start"]) for row in rows}) == 96,
        "monthly category output has duplicate category/month keys",
    )
    for row in rows:
        by_category[row["category_id"]].append(row)

    total_units = 0
    total_revenue = Decimal(0)
    for months in by_category.values():
        months.sort(key=lambda row: row["month_start"])
        require(len(months) == 12, "category does not have a complete 12-month series")
        for index, row in enumerate(months):
            expected_month = next_month("2025-01-01", index)
            require(row["month_start"] == expected_month, "monthly series has a missing or misordered month")
            units = int(row["completed_units"])
            revenue = decimal(row, "completed_net_revenue")
            total_units += units
            total_revenue += revenue
            require(int(row["category_annual_completed_units"]) >= units,
                    "category annual unit total is below the monthly total")
            for value_field, previous_field, growth_field in (
                ("completed_units", "previous_month_units", "unit_demand_mom_growth_pct"),
                ("completed_net_revenue", "previous_month_revenue", "revenue_mom_growth_pct"),
            ):
                if index == 0:
                    require(row[previous_field] == "" and row[growth_field] == "",
                            "first month should not have a prior-month growth rate")
                    continue
                previous = months[index - 1][value_field]
                require(row[previous_field] == previous, "lagged prior-month value is incorrect")
                prior_amount = Decimal(previous)
                if prior_amount == 0:
                    require(row[growth_field] == "", "growth from a zero denominator must be undefined")
                else:
                    actual_amount = Decimal(row[value_field])
                    expected_growth = (
                        (actual_amount - prior_amount) * 100 / prior_amount
                    ).quantize(FOUR_PLACES, rounding=ROUND_HALF_UP)
                    require(
                        decimal(row, growth_field) == expected_growth,
                        "month-over-month growth calculation is incorrect",
                    )
        annual_units = sum(int(row["completed_units"]) for row in months)
        annual_revenue = sum((Decimal(row["completed_net_revenue"]) for row in months), Decimal(0))
        peak_month = min(
            months,
            key=lambda row: (-int(row["completed_units"]), row["month_start"]),
        )
        for row in months:
            require(int(row["category_annual_completed_units"]) == annual_units,
                    "category annual units window total mismatch")
            require(Decimal(row["category_annual_net_revenue"]) == annual_revenue,
                    "category annual revenue window total mismatch")
            require(row["category_peak_units_month"] == peak_month["month_start"],
                    "category peak-demand month window value mismatch")
            require(int(row["category_peak_month_units"]) == int(peak_month["completed_units"]),
                    "category peak-demand units window value mismatch")

    require(total_units == int(kpi["fulfilled_units"]), "category-month units do not reconcile to KPI units")
    require(total_revenue == Decimal(kpi["completed_net_revenue"]),
            "category-month revenue does not reconcile to KPI revenue")
    return {"rows": len(rows), "categories": len(by_category), "months_per_category": 12,
            "completed_units": total_units, "completed_net_revenue": str(total_revenue)}


def validate_cohorts(kpi: dict[str, str]) -> dict[str, object]:
    rows = read_csv("09_customer_cohort_retention.csv")
    keys = set()
    sizes: dict[str, int] = {}
    cohort_months = set()
    age_groups: dict[int, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        cohort = row["cohort_month"]
        age = int(row["cohort_age_month"])
        key = (cohort, age)
        require(key not in keys, "duplicate cohort month/age output")
        keys.add(key)
        cohort_months.add(cohort)
        size = int(row["cohort_size"])
        retained = int(row["retained_customers"])
        require(size > 0 and 0 <= retained <= size, "retained customers exceed cohort denominator")
        require(row["activity_month"] == next_month(cohort, age), "cohort activity month does not match cohort age")
        require(
            decimal(row, "retention_pct")
            == rounded_pct(Decimal(retained), Decimal(size)),
            "cohort retention percentage denominator mismatch",
        )
        if cohort in sizes:
            require(sizes[cohort] == size, "cohort denominator varies within a cohort")
        else:
            sizes[cohort] = size
        if age == 0:
            require(retained == size, "cohort month zero must include the complete cohort")
        age_groups[age].append(row)

    require(len(cohort_months) == 12, "expected 12 2025 purchase cohorts")
    require(sum(sizes.values()) == int(kpi["completed_customers"]),
            "cohort denominators do not cover all completed-order customers")
    for age_rows in age_groups.values():
        representative = age_rows[0]
        retained_total = sum(int(row["retained_customers"]) for row in age_rows)
        size_total = sum(int(row["cohort_size"]) for row in age_rows)
        require(
            int(representative["eligible_cohorts_retained_customers"]) == retained_total,
            "weighted cohort retained-customer total mismatch",
        )
        require(
            int(representative["eligible_cohorts_size"]) == size_total,
            "weighted cohort denominator mismatch",
        )
        require(
            decimal(representative, "eligible_cohorts_weighted_retention_pct")
            == rounded_pct(Decimal(retained_total), Decimal(size_total)),
            "weighted cohort retention denominator mismatch",
        )
    return {"rows": len(rows), "cohorts": len(cohort_months),
            "cohort_customers": sum(sizes.values()), "denominator": "distinct first-time completed purchasers in cohort month"}


def validate_kpis() -> dict[str, str]:
    rows = read_csv("10_business_kpis.csv")
    require(len(rows) == 1, "business KPI output must contain exactly one summary row")
    kpi = rows[0]
    require(int(kpi["completed_orders"]) + int(kpi["cancelled_orders"]) == 5_000,
            "completed and cancelled order counts do not reconcile")
    require(int(kpi["observed_inventory_days"]) == 36_500, "KPI inventory day count mismatch")
    require(
        Decimal(kpi["cancellation_rate_pct"])
        == rounded_pct(
            Decimal(kpi["cancelled_orders"]),
            Decimal(int(kpi["completed_orders"]) + int(kpi["cancelled_orders"])),
        ),
        "cancellation rate denominator mismatch",
    )
    require(
        Decimal(kpi["repeat_customer_rate_pct"])
        == rounded_pct(Decimal(kpi["repeat_customers"]), Decimal(kpi["completed_customers"])),
        "repeat customer rate denominator mismatch",
    )
    return kpi


def validate() -> dict[str, object]:
    kpi = validate_kpis()
    reports = {
        "abc_classification": validate_abc(),
        "slow_moving_products": validate_slow_movers(),
        "stockout_inventory_performance": validate_stockouts(kpi),
        "category_monthly_demand": validate_category_months(kpi),
        "customer_cohort_retention": validate_cohorts(kpi),
        "business_kpis": kpi,
    }
    return {"status": "PASS", "checks_passed": len(reports), "analyses": reports}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=ROOT / "reports" / "analysis_validation.json")
    args = parser.parse_args()
    result = validate()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

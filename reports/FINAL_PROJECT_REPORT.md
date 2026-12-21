# Demand Queries – Hospitality

## Final Project Report

**Prepared for:** MaMo TechnoLabs  
**Client scenario:** Heritage hotel group  
**Project deadline:** 26 December 2026  
**Database/schema:** `hospitality_demand.hospitality_analytics` on PostgreSQL 18.1  
**Dataset:** Synthetic hospitality demand and inventory for 2025  
**Status:** PostgreSQL analysis milestones 1–6 complete; Streamlit dashboard
implemented and offline-verified. No GitHub repository published.

## Executive summary

This project establishes a reproducible synthetic hospitality dataset and
PostgreSQL analytical workflow. The six required tables hold 8 categories,
100 products, 500 customers, 5,000 orders, 15,000 order lines, and 36,500
daily product inventory observations. The existing `hospitality_demand.public` sample tables were preserved and
checked read-only; project tables and data are isolated in the separate
`hospitality_analytics` schema within that database.

The original public sample contains 3 categories, 4 products, 2 customers,
2 orders, 3 order-detail rows, and 4 inventory rows (18 total). Its schema
was verified before and after project import; see
[`original_database_row_counts.csv`](results/original_database_row_counts.csv).

All six required advanced SQL analyses were executed against PostgreSQL:
ABC revenue classification, product movement, stock-out and fill-rate
measures, category/month trends, customer purchase cohorts, and overall
business KPIs. Actual outputs are exported as CSV. SQL outputs and exported
results reconcile to the imported record counts and passed a separate
cross-analysis validation.

**These are synthetic results, not the heritage hotel group's actual
performance.** The findings demonstrate analysis methods and are not
forecasts, operational targets, or evidence of real customer behavior.

## Scope and implementation

The implementation used Python, Pandas, NumPy, Faker, CSV, PostgreSQL, and
SQL. A fixed seed (`20251226`) produces the 2025 datasets. The cleaning
process writes separate normalized copies, and the import script refuses
to load into non-empty tables. Schema relationships and business checks
enforce referential integrity, the daily inventory equation, and synthetic
labels.

The analysis SQL uses joins, CTEs, aggregate and window functions, date
functions, generated calendar/cohort spines, and explicit denominator
handling. See the [ER diagram](../docs/ER_DIAGRAM.md),
[data dictionary](../docs/DATA_DICTIONARY.md), and
[query-results report](QUERY_RESULTS_REPORT.md) for definitions and detail.

## Results at a glance

| Metric | Actual synthetic result |
|---|---:|
| Total project-schema records | 57,108 |
| Completed orders | 4,874 |
| Cancelled orders | 126 / 5,000 (2.5200%) |
| Completed net revenue | $3,854,111.10 |
| Average completed order value | $790.75 |
| Customers with a completed order | 499 |
| Repeat purchasers (2+ completed orders) | 459 / 499 (91.9840%) |
| ABC A/B/C SKU counts | 34 / 30 / 36 |
| Slow-moving relative candidates | 28 |
| Non-moving products (zero completed sales) | 0 |
| Flagged inventory stock-out days | 600 / 36,500 (1.6438%) |
| Zero closing-stock snapshots | 35 |
| Estimated inventory fill rate | 95.9105% |
| Category-month observations | 96 (8 × 12) |
| Completed-purchaser cohorts | 12 / 499 customers |

## Findings and recommended next steps

1. **Revenue concentration:** The 34 A-class products account for 80.1690%
   of completed synthetic revenue. Prioritize reviewing these SKUs for
   availability and replenishment, then validate the prioritization against
   real margin and lead-time data.
2. **Relative low movers:** 28 products fall in the bottom unit-sales
   quartile within their category; none had zero completed sales. Review
   these items for order cadence, assortment role, and supplier constraints.
   The quartile label alone is not a delisting recommendation.
3. **Availability:** The synthetic stock-out event rate is 1.6438% of
   product-days, while Minibar has the highest category event frequency
   (2.0776%). Review Minibar and high-event SKUs first, and compare the
   synthetic pattern with actual replenishment data before changing buffers.
4. **Category demand:** Events and Meetings contribute the highest category
   revenue ($1,336,777.09), while Food and Beverage leads units (7,147) and
   peaks at 849 units in July. Consider category-specific calendars and
   resources, then recalibrate with real hotel data.
5. **Customer retention:** Weighted one-month completed-purchase retention
   is 40.4858% across 11 eligible first-purchase cohorts. Cohorts are small
   in later months and have unequal follow-up; use the cohort-size and
   observation-age columns when interpreting or comparing them.
6. **KPI baseline:** The completed-order cancellation rate is 2.5200%, and
   synthetic estimated inventory fill rate is 95.9105%. Neither should be
   adopted as a real service target without stakeholder approval and
   production data.

Detailed query logic, result links, assumptions, and measure-specific
recommendations are in [`QUERY_RESULTS_REPORT.md`](QUERY_RESULTS_REPORT.md).

## Data quality and testing

The generated dataset passed eight Python data-quality checks; PostgreSQL
validation confirmed all six row counts, synthetic labels, revenue
arithmetic, inventory-to-sales reconciliation, and daily stock continuity.
The six advanced result exports passed six independent cross-query validation
suites, including exact ABC boundary behavior, stock-out denominators,
month-over-month calculations, and cohort retention denominators.

See the [dataset quality report](DATA_QUALITY_REPORT.md) and
[final testing report](FINAL_TESTING_REPORT.md) for full evidence and any
test iterations.

## Limitations

- Every customer, product, order, stock-out, and dollar-like amount is
  synthetic. No real client transaction data was supplied.
- The one-year time horizon limits trend interpretation and excludes
  pre-2025 purchasing history.
- Slow-moving classification is category-relative because operational
  reorder points were not supplied.
- Stock-out frequency uses simulated `stockout_flag` and product-days;
  zero closing stock is a separate end-of-day measure. Fill rate uses
  synthetic unmet-demand units.
- Cohorts are based on first completed purchase observed in 2025 rather than
  account signup or lifetime first purchase. Retention is monthly repeat
  activity, not cumulative retention.
- The analysis is a demonstrator, not a financial, inventory, or staffing
  recommendation based on real hotel operations.
- The separate legacy database named `hospitality_analytics`, created before
  the target-database change, remains untouched. The current project target
  is the `hospitality_analytics` schema in `hospitality_demand`; no database
  was created in this implementation.

## Streamlit dashboard handoff

A modular ten-page Streamlit dashboard is included in `dashboard/`. Its
Offline demonstration mode was verified against the actual synthetic source
CSVs and saved PostgreSQL result exports. The application also provides an
explicit Live PostgreSQL mode that uses only approved read-only views in
`hospitality_demand.hospitality_analytics`; it does not automatically fall
back to offline data. The current environment lacks PostgreSQL login
variables, so a new Live-mode connection is not claimed.

The local dashboard binds to `127.0.0.1:8501`. Start it from the project
root with `.\run_dashboard.ps1` after installing the requirements. The
offline AppTest and browser smoke test passed; full Live PostgreSQL
execution remains pending until secure connection variables are supplied.
See [the dashboard guide](../dashboard/documentation/USER_GUIDE.md),
[architecture](../dashboard/documentation/ARCHITECTURE.md), and
[dashboard testing report](../dashboard/documentation/DASHBOARD_TESTING_REPORT.md).

## Handoff

Follow [README.md](../README.md) to reproduce generation, cleaning,
validation, PostgreSQL import into `hospitality_demand.hospitality_analytics`,
and result exports. All output CSVs are in
[`reports/results/`](results/). The existing `public` sample tables remain
outside the project's write path; project objects and data are isolated in
the `hospitality_analytics` schema. The workspace has not been published;
obtain the owner's explicit approval before creating or publishing a GitHub
repository.

# SQL Analysis Index

Run these files against schema `hospitality_analytics` in database
`hospitality_demand` after importing the cleaned CSV datasets. Each query
sets its search path explicitly, is read-only, and returns live SQL output.
Re-export the results with `scripts\export_analysis_results.ps1`.

| File | Purpose and logic | Business value |
|---|---|---|
| `01_dataset_profile.sql` | Counts rows and distinct synthetic labels for every entity; checks the order date span. | Confirms the analysis population and scope before interpreting results. |
| `02_monthly_order_volume.sql` | Aggregates completed-order count, detail quantity, and net line revenue by month using joins and a CTE. | Reveals broad seasonal volume/revenue patterns for follow-up analysis. |
| `03_category_catalog_baseline.sql` | Joins products to categories and summarizes catalog size, price range, and average list price. | Provides category context before comparing demand or revenue. |
| `04_channel_status_baseline.sql` | Groups orders by booking channel and status, reporting order counts and completed-order revenue. | Describes booking mix and separates cancelled orders from completed sales. |

## Observed results (synthetic dataset)

Results below were obtained by running the SQL against
`hospitality_demand.hospitality_analytics` on PostgreSQL 18.1. Raw outputs
are preserved under `reports/results/`.

- **Dataset profile:** All six tables contain only synthetic rows, and orders
  span January through December 2025 (12 months).
- **Monthly order volume:** August had the highest monthly net revenue at
  `$424,237.56`; November had the lowest at `$222,110.13`. July had the most
  completed orders (562) and units ordered (4,273). The seasonality is
  designed into this synthetic dataset and should not be treated as observed
  hotel performance.
- **Category catalogue baseline:** Category assortment ranges from 12 to 13
  products. Events and Meetings have the highest average list price
  (`$295.68`); Housekeeping has the lowest (`$18.84`). This query describes
  catalogue prices, not sales or profitability.
- **Channel/status baseline:** Direct has the most completed orders (1,633)
  and highest completed revenue (`$1,291,048.34`), followed by corporate
  (`$986,363.08`). Cancelled orders are reported separately and excluded from
  completed revenue.

These are exploratory findings only; they do not replace the mandatory
advanced analyses below.

## Required advanced analyses (milestone 5)

| File | Analysis and key rule | Result export |
|---|---|---|
| `05_abc_classification.sql` | Completed net-revenue contribution; A/B thresholds at 80%/95%, with deterministic tie order and the threshold-crossing product retained in its starting class. | `05_abc_classification.csv` |
| `06_slow_moving_products.sql` | Zero completed units are non-moving; the bottom unit-sales quartile within each category among positive-sales products are slow-moving candidates. | `06_slow_moving_products.csv` |
| `07_stockout_inventory_performance.sql` | Flagged stock-out days / observed product-days; zero closing stock and simulated fill rate are separate measures. | `07_stockout_inventory_performance.csv` |
| `08_category_monthly_demand.sql` | Complete category-by-month series for completed units/revenue with `LAG` growth, annual totals, and peak-demand month. | `08_category_monthly_demand.csv` |
| `09_customer_cohort_retention.sql` | First completed-purchase month in 2025 defines cohort; retention is active customers / fixed cohort size in each subsequent month. | `09_customer_cohort_retention.csv` |
| `10_business_kpis.sql` | Completed-order revenue/value, cancellation rate, repeat completed purchasers, and inventory service metrics. | `10_business_kpis.csv` |

Full business questions, SQL logic, executed result interpretations,
recommendations, and limitations are documented in
[`../../reports/QUERY_RESULTS_REPORT.md`](../../reports/QUERY_RESULTS_REPORT.md).

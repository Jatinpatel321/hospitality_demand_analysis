# Dataset Quality Report

**Target database/schema:** `hospitality_demand.hospitality_analytics`  
**Database engine:** PostgreSQL 18.1  
**Dataset:** Synthetic hospitality orders and daily inventory, calendar 2025  
**Generation seed:** `20251226`

## Imported database record counts

Counts are from the live database validation query, not estimates.

| Table | Expected | PostgreSQL rows | Status |
|---|---:|---:|---|
| categories | 8 | 8 | PASS |
| products | 100 | 100 | PASS |
| customers | 500 | 500 | PASS |
| orders | 5,000 | 5,000 | PASS |
| order_details | 15,000 | 15,000 | PASS |
| inventory | 36,500 | 36,500 | PASS |

Total synthetic project-schema records: **57,108**.

The machine-readable Python dataset report is
[`data_quality_report.json`](data_quality_report.json); the actual database
validation output is [`database_validation.txt`](results/database_validation.txt).

## Quality checks

| Check | Result | Evidence |
|---|---|---|
| Exact row counts and CSV columns | PASS | Python validator and PostgreSQL row-count assertions. |
| Primary keys unique | PASS | Python key checks and PostgreSQL PK constraints. |
| Foreign-key values valid | PASS | Python relationship checks and PostgreSQL FK constraints. |
| Required values and ranges | PASS | Python checks; PostgreSQL `NOT NULL` and `CHECK` constraints. |
| Synthetic label present on every row | PASS | Python checks and database-side scan; schema requires `is_synthetic = true`. |
| Three unique product lines per order | PASS | Python validator; `(order_id, product_id)` uniqueness constraint. |
| Order/detail dates cover 2025 | PASS | Orders span 2025-01-01–2025-12-31; inventory has one observation per product/day. |
| Line revenue arithmetic | PASS | `line_total` reconciles to quantity, transaction price, and discount after cent rounding. |
| Inventory equation and daily continuity | PASS | `opening_stock + receipts - units_sold = closing_stock`; next day's opening equals prior closing. |
| Inventory/product/day coverage | PASS | 100 products × 365 dates = 36,500 unique observations. |
| Inventory sold units reconcile to completed order lines | PASS | Matched by product and order date; cancelled orders are excluded. |
| Stock-out semantics | PASS | Flag equals positive synthetic unmet demand; zero closing-stock days counted separately. |
| Advanced CSV calculations | PASS | Six analysis exports independently checked by `scripts/validate_analysis_exports.py`. |

The final analysis-export validator reports `PASS` for six suites: ABC
thresholds and totals, within-category quartiles, stock-out and fill-rate
denominators, monthly/category totals and month-over-month arithmetic, cohort
denominators and weighted retention, and business KPI rate denominators.
Detailed output is [`analysis_validation.json`](analysis_validation.json).

## Observed synthetic quality metrics

- **600** flagged within-day stock-out observations among 36,500 product-days
  (1.6438%).
- **35** observations with zero closing stock. This is not the stock-out
  denominator: simulated intra-day stock-outs can be replenished before the
  end-of-day snapshot.
- **1,551** synthetic unmet demand units; 36,375 fulfilled units; 37,926
  estimated demand units; estimated fill rate **95.9105%**.
- Completed-order line revenue: **$3,854,111.10**.
- **499** customers with at least one completed order; the remaining
  customer record has no completed order in the observation period.

## Synthetic-data disclosures and limitations

- All generated values are synthetic. Faker customer names are not identity
  records; emails use the reserved `example.test` domain.
- The fixed random seed gives repeatable generation with the pinned Python
  and direct dependency versions.
- The one-year period does not provide multi-year seasonality or lifetime
  customer history.
- Unmet demand and stock-out flags are simulated; no real service failures
  occurred.
- The validation verifies internal consistency and the project's generated
  rules. It does not establish that the distributions represent the heritage
  hotel group or any actual business.

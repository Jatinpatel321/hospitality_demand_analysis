# HospitalityIQ data model

## Table grains

| Power BI table | SQL view | Grain | Intended role |
|---|---|---|---|
| `DimDate` | `vw_dashboard_dim_date` | One calendar date in 2025 | Sales/inventory date filters |
| `DimMonth` | `vw_dashboard_dim_month` | One month in 2025 | Referenced as two cohort role dimensions |
| `DimCategory` | `vw_dashboard_dim_category` | One category | Category slicers and labels |
| `DimProduct` | `vw_dashboard_dim_product` | One product | Product, annual ABC and movement slicers |
| `DimCustomer` | `vw_dashboard_dim_customer` | One customer | Customer segmentation and fixed annual frequency |
| `FactSalesLine` | `vw_dashboard_fact_sales_line` | One order-detail line | Sales, revenue, orders and customer activity |
| `FactInventoryDaily` | `vw_dashboard_fact_inventory_daily` | One product per observation date | Availability, stock-out and fill-rate measures |
| `FactCustomerCohortMonthly` | `vw_dashboard_fact_customer_cohort_month` | One cohort month × observable activity month | Monthly retention |
| `FactCategoryMonthly` | `vw_dashboard_fact_category_monthly` | One category per month (96 rows) | Reconciliation only; do not load into the report model |

`DimMonth` is referenced twice in Power Query as `DimCohortMonth` and
`DimActivityMonth`. These are role-playing copies of the same 12 unique
month rows.

## Relationships

```text
DimCategory (1) ──> (*) DimProduct (1) ──> (*) FactSalesLine
                                      └──> (*) FactInventoryDaily
DimCustomer (1) ─────────────────────────> (*) FactSalesLine
DimDate (1) ──────────────────────────────> (*) FactSalesLine
DimDate (1) ──────────────────────────────> (*) FactInventoryDaily
DimCohortMonth (1) ───────────────────────> (*) FactCustomerCohortMonthly [cohort_month]
DimActivityMonth (1) ─────────────────────> (*) FactCustomerCohortMonthly [activity_month]
```

All relationships are active, one-to-many, and single-direction from the
dimension to the many-side. Do not add bidirectional or fact-to-fact
relationships. Use category labels from `DimCategory`; hide the duplicate
`DimProduct[category_name]` convenience field in the report model.

## Filter behavior and fixed classifications

- Daily `DimDate` filters sales order dates and inventory observation
  dates.
- Category filters flow through `DimProduct` to sales and inventory.
- Product filters affect both sales and inventory facts.
- Customer filters affect sales and customer measures, not inventory.
- Order status exists only in sales lines; it must not filter inventory.
- Cohort filters use separate cohort and activity month dimensions, not the
  daily date dimension.
- ABC class and movement status are fixed annual 2025 product attributes.
  Date filters change current-period measures but do not change the
  product's annual label.
- `DimCustomer[completed_order_count_2025]` is a fixed annual distribution
  field. For dynamic date-filtered repeat behavior, use DAX measures over
  `FactSalesLine`.
- Total revenue is summed only from `FactSalesLine`. Inventory is never
  joined to sales for revenue.

## View calculation semantics

- ABC uses completed-order line revenue, ordered by descending revenue and
  product ID. A product crossing 80% stays A; one crossing 95% stays B.
- Slow-moving means the bottom category-relative `NTILE(4)` of positive
  completed-unit sellers; zero units is non-moving. This is not the
  synthetic generator flag.
- Stock-out frequency is flagged within-day product-days divided by
  observed product-days. Zero closing stock is an independent end-of-day
  metric.
- Inventory fill rate is total fulfilled units divided by fulfilled plus
  simulated unmet demand.
- Cohort month is the first completed purchase month observed in 2025.
  Retention means at least one completed order in an observable
  cohort-age month. Denominators are cohort size, with age aggregates
  limited to eligible cohorts.
- `FactCategoryMonthly` includes every category/month pair and uses SQL
  `LAG` growth by category. It reconciles to sales-line totals across the
  full period.

## Model-scale checks

Expected view row counts, executed against PostgreSQL 18.1:

- 365 dates; 12 months; 8 categories; 100 products; 500 customers.
- 15,000 sales lines; 36,500 inventory product-days.
- 96 category-month rows; 78 observable cohort/activity-month rows.

These are actual source/project dataset counts, not dashboard visual
outputs. See the SQL validation export and test report for full results.

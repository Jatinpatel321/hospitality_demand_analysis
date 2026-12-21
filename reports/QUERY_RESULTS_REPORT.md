# Query Results and Business Interpretation

**Database/schema:** `hospitality_demand.hospitality_analytics`  
**Engine tested:** PostgreSQL 18.1  
**Observation period:** 1 January–31 December 2025  
**Data status:** Fully synthetic; the results below describe only the generated dataset.

All six advanced SQL statements were executed against PostgreSQL while
connected to `hospitality_demand`, with
`search_path = hospitality_analytics, public`. Their complete outputs are
the linked CSV files in `reports/results/`. Counts,
thresholds, percentages, and reconciliations were independently checked by
[`scripts/validate_analysis_exports.py`](../scripts/validate_analysis_exports.py).

## 1. ABC classification by completed revenue

- **Business question:** Which products contribute the most completed-order
  revenue, and where should inventory attention be prioritized?
- **SQL:** [`05_abc_classification.sql`](../sql/analysis/05_abc_classification.sql)
- **Logic:** Aggregate `line_total` by product for completed orders, retain
  products without completed sales using a left join, calculate per-product
  and cumulative contribution with window sums, and assign a class at 80% and
  95% cumulative thresholds. Revenue ties are ordered deterministically by
  `product_id`. The product that crosses a threshold remains in the class it
  started in. Unrevenue-producing products fall in C.
- **Actual output:** [`05_abc_classification.csv`](results/05_abc_classification.csv)
  contains 100 products. Total completed revenue is **$3,854,111.10**.

  | Class | Products | Net revenue | Share |
  |---|---:|---:|---:|
  | A | 34 | $3,089,802.62 | 80.1690% |
  | B | 30 | $580,917.83 | 15.0727% |
  | C | 36 | $183,390.65 | 4.7583% |

  The top item is product 28, *Celebration Banquet Events and Meetings item
  028*, at **$261,492.37** (6.7848% of completed revenue).
- **Interpretation:** Revenue is concentrated: just over one-third of SKUs
  contribute about four-fifths of synthetic completed revenue. The small
  overshoot of the 80% boundary is expected because the boundary-crossing
  SKU is retained in A.
- **Recommendations:** Give A products the most frequent availability and
  replenishment review; review B items on a regular cycle; evaluate C
  products for purchasing efficiency and bundling before considering range
  changes.
- **Assumptions and limitations:** Revenue is recorded `line_total` after
  synthetic discounts and includes completed orders only. ABC classes are
  revenue, not gross-margin, strategic-importance, or demand-variability
  classes. Boundary crossings can put a class slightly above its target.

## 2. Slow-moving and non-moving products

- **Business question:** Which products have comparatively weak unit
  movement, and are any products unsold?
- **SQL:** [`06_slow_moving_products.sql`](../sql/analysis/06_slow_moving_products.sql)
- **Logic:** Aggregate completed units and revenue, active sales months, and
  last completed sale for each product. A product with zero completed units
  is non-moving. Among products with positive sales, `NTILE(4)` ranks unit
  volume within each category (ascending units, then product ID); quartile 1
  is the slow-moving candidate group.
- **Actual output:** [`06_slow_moving_products.csv`](results/06_slow_moving_products.csv)
  contains all 100 products: **28 slow-moving candidates, 72 regular
  products, and 0 non-moving products**. The lowest-volume product in the
  result sold 28 completed units.
- **Interpretation:** The current year contains no product with zero
  completed sales. Twenty-eight SKUs fall in the bottom category-relative
  quartile; these are relative candidates, not proven obsolete stock.
- **Recommendations:** Review category-quartile products for reorder
  frequency, minimum order size, and targeted placement. Use actual on-hand
  inventory, margin, supplier lead time, and business importance before
  reducing orders or delisting any item.
- **Assumptions and limitations:** No commercial reorder point or absolute
  minimum-sales target was supplied. The bottom quartile is therefore a
  transparent, category-relative screening rule; deterministic product-ID
  tie-breaking means equal-volume items can fall on opposite sides of a
  quartile boundary. `products.is_slow_moving` is generator metadata and is
  not used to assign the analytical status.

## 3. Stock-out frequency and inventory performance

- **Business question:** How often is demand not fully served, and which
  products/categories merit availability review?
- **SQL:** [`07_stockout_inventory_performance.sql`](../sql/analysis/07_stockout_inventory_performance.sql)
- **Logic:** Aggregate daily observations per product and compute
  `stockout_flag` days divided by observed product-days. Report zero
  end-of-day stock separately, plus fulfilled units, synthetic unmet demand,
  estimated fill rate, receipts, and average closing stock. Category-level
  frequency totals are included using window aggregates.
- **Actual output:** [`07_stockout_inventory_performance.csv`](results/07_stockout_inventory_performance.csv)
  contains 100 products and 36,500 product-days: **600 flagged stock-out
  days** (1.6438%), **35 zero-closing-stock days**, and **1,551 unmet
  synthetic demand units**. Estimated demand is 37,926 units, with 36,375
  fulfilled (95.9105% estimated fill rate). Minibar has the highest
  category frequency at **91/4,380 days (2.0776%)** and 212 unmet units.
  Product 4 has the most flagged days (16/365; 4.3836%).
- **Interpretation:** The flagged event rate and the zero-closing-stock count
  are different measures: the synthetic model allows an intra-day stock-out
  followed by replenishment, so an event need not end with zero stock.
- **Recommendations:** Review Minibar availability and the highest-event
  SKUs first. Compare replenishment timing and safety stock against real
  lead times and demand variability before making operational changes.
- **Assumptions and limitations:** A stock-out day is specifically an
  observation with `stockout_flag = true` and positive synthetic unmet
  demand. Its denominator is all observed product-days. Fill rate is
  fulfilled units divided by fulfilled plus synthetic unmet units; it is an
  estimated synthetic measure, not an observed service-level statistic.

## 4. Monthly category demand and month-over-month growth

- **Business question:** How do completed unit demand and revenue vary by
  category across the year, and how do they change from the preceding month?
- **SQL:** [`08_category_monthly_demand.sql`](../sql/analysis/08_category_monthly_demand.sql)
- **Logic:** Build a complete 8-category by 12-month calendar spine, left
  join completed-order units and net revenue, and calculate prior-month
  values and growth with `LAG`. Growth is undefined (`NULL`) when the prior
  month is missing or zero. Annual totals and peak unit-demand month are
  calculated with window functions.
- **Actual output:** [`08_category_monthly_demand.csv`](results/08_category_monthly_demand.csv)
  contains 96 category-month rows. Totals reconcile to 36,375 completed
  units and $3,854,111.10 net revenue. Events and Meetings lead category
  revenue at **$1,336,777.09**; Food and Beverage leads units at **7,147**.
  Food and Beverage peaks in July at **849 units**. Every category’s annual
  totals and peak-demand month are included in the CSV.
- **Interpretation:** Category demand and revenue are not interchangeable:
  Food and Beverage has the most units, while Events and Meetings has the
  highest revenue. The month pattern is deliberately seasonal synthetic
  data.
- **Recommendations:** Use category-specific monthly baselines for planning
  and check seasonal staffing and replenishment around each category’s
  synthetic peak. Refit those plans to actual hotel demand before use.
- **Assumptions and limitations:** Demand is represented by completed
  order-detail units; cancellations are excluded. The comparison is
  month-over-month for a single year and does not establish a multi-year
  seasonal trend. Percent change is not meaningful when the prior value is
  zero, so it remains `NULL`.

## 5. Customer cohort and retention

- **Business question:** What share of customers in each first-purchase
  cohort returns to place another completed order in later months?
- **SQL:** [`09_customer_cohort_retention.sql`](../sql/analysis/09_customer_cohort_retention.sql)
- **Logic:** Define each cohort by the customer's first completed-order
  month within 2025, count distinct customers in that cohort, generate
  observed cohort-month ages, and count distinct cohort customers with at
  least one completed order in each activity month. Retention is retained
  customers divided by the fixed original cohort size. Window sums also
  provide correctly weighted retention among only cohorts old enough to
  observe a given age.
- **Actual output:** [`09_customer_cohort_retention.csv`](results/09_customer_cohort_retention.csv)
  contains 78 cohort-age rows across 12 cohorts and **499 distinct
  completed-order customers**. Age-1 weighted retention is **200/494 =
  40.4858%** across the 11 eligible cohorts; age-3 is 235/488 (48.1557%);
  age-6 is 212/452 (46.9027%). The January cohort has 84/165 retained in
  December (age 11; 50.9091%).
- **Interpretation:** Cohorts shrink substantially later in the year, and
  subsequent-month purchase activity varies by cohort and season. Age zero
  is 100% by construction because the cohort is defined by a completed
  purchase in that month.
- **Recommendations:** Use age-specific, eligibility-weighted retention
  when comparing cohorts; consider post-stay follow-up and return offers as
  hypotheses for a real-customer test, not as proven effects from this
  synthetic exercise.
- **Assumptions and limitations:** Cohorts are first completed purchases
  observed in 2025, not customer signup cohorts or first-ever lifetime
  purchases. A customer is retained if they place at least one completed
  order in that age month; it is not cumulative/rolling retention. Cohorts
  at the year end have shorter follow-up, so weighted age rates include
  only cohorts with that much observation time. No pre-2025 order history
  is available.

## 6. Overall business KPIs

- **Business question:** What are the synthetic business's overall order,
  revenue, customer-repeat, and inventory-service metrics for 2025?
- **SQL:** [`10_business_kpis.sql`](../sql/analysis/10_business_kpis.sql)
- **Logic:** Aggregate order value at the order grain before calculating
  completed/cancelled counts and average order value; calculate repeat
  buyers using completed orders per customer; aggregate inventory events
  and synthetic demand separately. This avoids multiplying order measures
  through multi-line joins.
- **Actual output:** [`10_business_kpis.csv`](results/10_business_kpis.csv)
  returns one row: **4,874 completed orders**, 126 cancelled orders (2.5200%
  of all 5,000 orders), **$3,854,111.10** completed net revenue, **$790.75**
  average value per completed order, 499 completed-order customers, and 459
  repeat purchasers (91.9840% of those 499). Inventory KPIs are 600 flagged
  days (1.6438% of 36,500 product-days), 35 zero-closing-stock days,
  1,551 unmet units, and 95.9105% estimated fill rate.
- **Interpretation:** These KPIs reconcile with the product-level ABC,
  category-month, cohort, and inventory outputs. The repeat rate is defined
  against completed-order customers, not all customer records or customers
  with cancelled-only orders.
- **Recommendations:** Use completed revenue, cancellation rate, repeat
  purchase, and inventory service together as a baseline for later
  real-world measurement. Do not treat the synthetic levels as forecast
  targets.
- **Assumptions and limitations:** Net revenue is the sum of rounded
  completed-order `line_total`; cancelled orders contribute no revenue.
  Average order value is net revenue divided by completed-order count.
  Repeat purchasers have more than one completed order in the observation
  year. Inventory fill rate uses simulated unmet demand.

## Exploratory results

The four milestone-4 queries and their actual outputs are also retained:
[`01_dataset_profile.txt`](results/01_dataset_profile.txt),
[`02_monthly_order_volume.csv`](results/02_monthly_order_volume.csv),
[`03_category_catalog_baseline.csv`](results/03_category_catalog_baseline.csv),
and [`04_channel_status_baseline.csv`](results/04_channel_status_baseline.csv).
The original database's read-only verification outputs are
[`original_database_verification.txt`](results/original_database_verification.txt)
and [`original_database_row_counts.csv`](results/original_database_row_counts.csv).

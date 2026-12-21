# HospitalityIQ business insights

The observations below are computed from actual PostgreSQL query results
for the synthetic 2025 dataset. They are illustrative only and do not
describe the heritage hotel group or any real property.

## Page 1 — Executive Overview

- **Objective:** summarize completed revenue, order activity, customer
  behavior, product coverage, and inventory reliability.
- **Observed:** completed net revenue is **$3,854,111.10** from **4,874**
  completed orders; **126** orders are cancelled (**2.5200%** of 5,000).
  Average completed order value is **$790.75**. Of 500 synthetic customer
  records, 499 purchased on a completed order; 459 are repeat purchasers
  (**91.9840%** of completed-purchase customers).
- **Interpretation:** revenue and customer activity are substantial in this
  generated scenario, while the cancellation rate and repeat-purchase
  measures indicate distinct operational and loyalty dimensions.
- **Potential action:** if real data showed comparable patterns, investigate
  cancellation reasons by channel and review repeat-purchase behavior by
  customer segment before changing policy.
- **Limitation:** results are simulated and use one calendar year; they are
  not hotel KPIs or targets.

## Page 2 — ABC Classification

- **Objective:** prioritize products by completed-revenue contribution.
- **Observed:** 34 A products contribute **$3,089,802.62** and **80.1690%**
  of completed revenue; 30 B products contribute **$580,917.83**; 36 C
  products contribute **$183,390.65**. The highest-revenue product is
  *Celebration Banquet Events and Meetings item 028* at **$261,492.37**.
- **Interpretation:** revenue is concentrated in the products selected by
  the 80%/95% cumulative rule. The product crossing a boundary remains in
  the class it starts in, so the resulting A contribution can exceed 80%.
- **Potential action:** in a real operation, consider tighter availability
  monitoring and forecasting for A products, then review service impact and
  holding cost before changing controls.
- **Limitation:** classification is fixed on 2025 completed revenue. It does
  not account for margin, strategic importance, lead time, or future demand.

## Page 3 — Slow-Moving Products

- **Objective:** identify products for an inventory or assortment review.
- **Observed:** 28 products are analytical slow-moving candidates and 72
  are regular; none are non-moving. Slow-moving uses the positive-selling
  bottom quartile within each category.
- **Interpretation:** every product had some completed units in this
  synthetic year, but 28 have comparatively low category-relative sales.
- **Potential action:** review candidate products with their category
  managers for ordering cadence, substitution, seasonality, and customer
  service needs. Do not delist solely from this relative screen.
- **Limitation:** no absolute minimum-sales threshold, reorder point, stock
  carrying cost, or supplier lead-time standard was provided.

## Page 4 — Inventory and Stock-Out Analysis

- **Objective:** monitor simulated availability interruptions and unmet
  demand.
- **Observed:** **600** flagged stock-out product-days out of **36,500**
  observed product-days produce **1.6438%** frequency. There are **35**
  zero closing-stock observations, **1,551** simulated unmet units, and an
  estimated weighted fill rate of **95.9105%**. The most frequently
  affected listed product is *Local Classic Minibar item 004* with 16
  flagged days and 34 unmet units.
- **Interpretation:** the 600 event-days are not the same measure as the 35
  observations ending with zero stock. Fill rate incorporates all fulfilled
  and unmet units, not an average of product-level rates.
- **Potential action:** for a real deployment, investigate items with
  repeat events, validate service impact and supplier lead times, and use
  observed demand to tune replenishment policies.
- **Limitation:** both stock-out events and unmet demand are simulated.
  Frequency uses recorded product-days as its denominator and is not a
  real-world availability service level.

## Page 5 — Category Demand Trends

- **Objective:** compare category demand and seasonality by month.
- **Observed:** Events and Meetings has the highest annual category revenue
  (**$1,336,777.09**); Food and Beverage has the most completed units
  (**7,147**). Housekeeping has the fewest completed units (**2,420**).
  Overall completed units peak in **July (4,273)**, while the highest
  monthly revenue is in **August ($424,237.56)**. The category-month view
  contains 96 rows and reconciles to 36,375 units and $3,854,111.10.
- **Interpretation:** volume and revenue peaks differ, and category demand
  varies, so a single all-category volume trend does not describe the
  revenue mix.
- **Potential action:** if similar patterns appear in real operations,
  align category staffing and replenishment to the appropriate volume and
  revenue peaks rather than assuming they coincide.
- **Limitation:** one synthetic year is insufficient to infer a reliable
  multi-year seasonal pattern or forecast.

## Page 6 — Customer Cohort and Retention

- **Objective:** compare repeat completed-purchase activity by first
  observed purchase month.
- **Observed:** 499 completed-purchase customers form 12 cohorts. Weighted
  age-one retention is **40.4858%**, calculated from **200** active
  customers across **494** eligible cohort members in 11 observable
  cohorts.
- **Interpretation:** the December cohort has no observed age-one period
  within 2025 and is excluded from that denominator. The age-one metric is
  a weighted monthly repeat-purchase rate, not cumulative retention.
- **Potential action:** with real multi-year data, compare cohorts across
  acquisition channels and guest segments, then investigate supportable
  retention interventions.
- **Limitation:** cohort assignment uses the first completed purchase
  observed during 2025, not signup or lifetime purchase history; there is
  no pre-2025 history.

## Source and use note

The business questions and calculations are implemented in
`sql/dashboard_views.sql` and the pre-existing analytical SQL files. The
actual dashboard-view validation output is in
`../exports/dashboard_validation_output.txt`; the actual category/product
insight query output is in `../exports/dashboard_insights_actual.txt`.
Recommendations are conditional examples, not operating instructions
validated against a real hotel.

# HospitalityIQ user guide

## Important context

All data and findings in this project are synthetic. They are suitable for
demonstrating reporting and analytics methods, not for judging real hotel
performance, making forecasts, or setting operating targets.

## Filters and navigation

- **Date range / month / quarter:** filter sales by order date and inventory
  by observation date. On the category page, use complete month selections
  when reading monthly growth. January growth is blank because December
  2024 is not present.
- **Category / product:** filter product-linked sales and inventory. Revenue
  measures use completed sales lines; inventory measures use inventory
  observations only.
- **ABC / movement:** select fixed full-year product classifications. These
  labels remain based on all of 2025 even when a shorter date period is
  selected.
- **Order status:** affects sales/order visuals only. It has no relationship
  to inventory. Completed revenue is zero for a cancellation-only
  selection. The cancellation-rate KPI ignores this slicer so it remains
  cancellations divided by all orders within the other selected context.
- **Cohort/activity month:** use the cohort page's separate month slicers.
  Daily date ranges intentionally do not filter a monthly cohort fact.
- **Reset filters:** use the page reset button to restore the page's default
  slicer state. Check that it does not navigate away from the current page.
- **Product drill-through:** right-click a product visual and choose the
  hidden Product Detail page. Use the back button to return.

## Metric definitions

- **Total revenue:** sum of completed order-detail line totals.
- **Total orders:** distinct order IDs visible in the selected sales context.
- **Average order value:** completed net revenue divided by completed
  orders.
- **Total customers:** full customer dimension count (500); this card is
  intentionally independent of transaction/date filters.
- **Completed purchase customers:** distinct customers with completed
  orders in the current sales context.
- **Repeat purchase rate:** repeat purchasers divided by completed purchase
  customers in the current sales context.
- **ABC class:** annual completed revenue class with 80%/95% cumulative
  boundary-crossing rules.
- **Slow-moving:** positive-selling product in its category-relative
  bottom quartile; zero completed units is non-moving.
- **Stock-out frequency:** flagged within-day stock-out product-days divided
  by all observed product-days.
- **Zero closing stock:** separate count of observations whose end-of-day
  balance is zero.
- **Estimated fill rate:** fulfilled units / (fulfilled + simulated unmet
  demand units).
- **Cohort retention:** customers from a cohort with at least one completed
  purchase in an observable age month divided by that cohort's distinct
  size. Weighted age-one retention uses only cohorts with an observed
  follow-up month.

## Reading the cohort heatmap

Rows are first-completed-purchase cohorts; columns are months since that
first observed completed purchase. A cell is blank when the period was not
observable by 31 December 2025. Do not interpret blanks as zero retention.
The retention rate is repeat completed-purchase activity in that month, not
cumulative lifetime retention.

## Refresh and credentials

Refresh through Power BI's PostgreSQL credential settings using the
approved server and a least-privilege role. Never share credentials in a
report, M source, screenshot, or repository. A refresh proves data was
loaded; it does not prove DAX or business definitions are correct. Compare
unfiltered annual measures with the dashboard testing benchmarks.

## Exports and sharing

Do not distribute screenshots or PDF previews until the report has been
created, refreshed, and visually checked. Power BI Service deployment and
GitHub publication require owner approval. Do not present synthetic
results as client findings.

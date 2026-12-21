# Dashboard testing report

## Scope

This report distinguishes executed PostgreSQL/file checks from Power BI
Desktop tests that could not be run. Power BI Desktop was not found on
standard executable paths, in the Windows Store package inventory, or as a
running process. Consequently, no PBIX or rendered report exists.

## Automated and executed checks

| Check | Result | Evidence |
|---|---|---|
| PostgreSQL connection and target | PASS | Connected to PostgreSQL 18.1 database `hospitality_demand`. |
| Source/project counts | PASS | 8 categories, 100 products, 500 customers, 5,000 orders, 15,000 order lines, 36,500 inventory observations. |
| Dashboard views | PASS | Nine views created in `hospitality_analytics`; view row counts are 365, 12, 8, 100, 500, 15,000, 36,500, 96, and 78 at their documented grains. |
| Dimension/fact key grain | PASS | SQL checks found no duplicate date, product, customer, sales-line, product-day, category-month, or cohort/activity-month keys. |
| ABC classification | PASS | View labels independently recomputed with the 80%/95% boundary-crossing rule; counts are 34/30/36. |
| Movement classification | PASS | View labels independently recomputed with the category-relative positive-sales quartile rule; 28 slow-moving, 72 regular, 0 non-moving. |
| Revenue and order reconciliation | PASS | 4,874 completed, 126 cancelled, $3,854,111.10 completed net revenue, 36,375 completed units, and 499 completed purchasers. |
| Inventory math | PASS | 600 flagged events / 36,500 observed product-days = 1.6438%; 35 zero closing-stock records; 1,551 unmet units; 95.9105% weighted estimated fill rate. |
| Category-month reconciliation | PASS | 96 rows; totals of 36,375 completed units and $3,854,111.10 reconcile to the sales-line fact. |
| Cohort retention denominator | PASS | Age one has 200 retained customers / 494 eligible cohort customers = 40.4858%; 11 cohorts are eligible. |
| Synthetic markers | PASS | Dashboard product, sales, and inventory rows are marked synthetic. All underlying project data was previously validated as synthetic. |
| Theme file syntax | PASS | `HospitalityIQ_Theme.json` parses as JSON and contains eight data colors. Power BI theme import itself was not tested. |
| Original sample preservation | PASS | Read-only verification confirms the same six public tables and 18 sample rows (3 categories, 4 products, 2 customers, 2 orders, 3 order lines, 4 inventory rows), with six primary and five foreign keys. Dashboard SQL targets only `hospitality_analytics`. |
| Credential handling | PASS | No database password is embedded in the dashboard assets. Use secure Power BI PostgreSQL credentials as documented. |

The actual view reconciliation output is saved in
[`../exports/dashboard_validation_output.txt`](../exports/dashboard_validation_output.txt).
Actual category/product insight query results are in
[`../exports/dashboard_insights_actual.txt`](../exports/dashboard_insights_actual.txt).
The target database and original public-schema verification is in
[`../exports/dashboard_database_verification.txt`](../exports/dashboard_database_verification.txt).

## Not executed — Power BI Desktop required

These items are **not tested or passed**:

- Loading Power Query M through the Desktop PostgreSQL connector and
  refreshing the semantic model.
- Importing the theme against Power BI's current theme schema.
- Creating and validating the model relationships in Desktop.
- Executing DAX measures or reconciling visual-card values to SQL.
- Date, month, quarter, category, product, ABC, movement, and status
  slicers and their combined filter behavior.
- Cross-filter interactions, bookmarks/reset filters, navigation,
  tooltips, drill-through, accessibility, and layout at presentation scale.
- Missing-value display in actual visuals, Power BI refresh behavior,
  screenshots, and PDF export.

## Manual Desktop completion checklist

1. Install/open Power BI Desktop and connect to PostgreSQL database
   `hospitality_demand` using the secure credential dialog.
2. Load the documented views in Import mode and confirm the actual row
   counts in this report.
3. Build the one-to-many, single-direction relationships in
   `DATA_MODEL.md`; confirm no fact-to-fact relationship exists.
4. Add DAX measures from `../powerbi/DAX_Measures.md` and compare every
   unfiltered annual benchmark below.
5. Test each slicer separately and in combination. Confirm fixed ABC and
   movement classes do not change with date selection; order status does
   not filter inventory; the cancellation-rate KPI keeps an all-status
   denominator; cohort selection uses cohort/activity month roles.
6. Verify that blank prior periods and not-yet-observable cohort periods
   stay blank, not zero.
7. Test page navigation, reset bookmarks, cross-filtering, tooltips,
   product drill-through, text contrast, and keyboard-accessible labels.
8. Refresh from PostgreSQL, inspect errors, then capture actual screenshots
   and export a PDF preview only after review.
9. Record the Desktop version, date, and results here. Do not publish to
   Power BI Service or GitHub without owner approval.

## Reconciliation benchmarks

These are verification targets, not values to hardcode into visuals:

| Metric | Expected |
|---|---:|
| Products / customers / orders | 100 / 500 / 5,000 |
| Completed / cancelled orders | 4,874 / 126 |
| Completed net revenue | $3,854,111.10 |
| Cancellation rate | 2.5200% |
| Completed purchasers / repeat purchasers | 499 / 459 |
| Repeat purchase rate | 91.9840% |
| ABC A / B / C products | 34 / 30 / 36 |
| Slow-moving / regular / non-moving | 28 / 72 / 0 |
| Stock-out product-days / frequency | 600 / 1.6438% |
| Zero closing stock / unmet demand | 35 / 1,551 |
| Estimated inventory fill rate | 95.9105% |
| Cohorts / weighted first-month retention | 12 / 40.4858% |

## Test iteration note

The first ad hoc top-stock-out insight export query omitted the product key
from its `GROUP BY`, so PostgreSQL rejected that query. The query was
corrected to group by product key and rerun successfully; the corrected
actual output is saved in `../exports/dashboard_insights_actual.txt`.
There are no unresolved PostgreSQL validation failures. The Power BI
Desktop tests above remain pending rather than passed.

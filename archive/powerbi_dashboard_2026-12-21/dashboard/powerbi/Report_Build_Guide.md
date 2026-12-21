# HospitalityIQ Power BI report build guide

This guide assembles the six requested report pages from the validated
assets. The guide is not a PBIX file. Power BI Desktop was not available
during this implementation, so all layout and interaction steps below must
be carried out and tested in Desktop before the report is described as
rendered.

## 1. Connect and load the model

1. Open Power BI Desktop and create a blank report.
2. Create the `pServer` and `pDatabase` text parameters described in
   [`Power_Query_M.md`](Power_Query_M.md). Use `hospitality_demand` as the
   database.
3. Create and load the eight model queries: `DimDate`, `DimMonth`,
   `DimCategory`, `DimProduct`, `DimCustomer`, `FactSalesLine`,
   `FactInventoryDaily`, and `FactCustomerCohortMonthly`.
4. Reference `DimMonth` twice as `DimCohortMonth` and `DimActivityMonth`.
5. Keep `FactCategoryMonthly` as an optional reconciliation query, not as a
   second sales source in the semantic model. The six report pages should
   aggregate `FactSalesLine`; the monthly view exists to verify those
   monthly category totals. Do not add a relationship from this validation
   aggregate to the facts.
6. Use **Import** mode and authenticate through Power BI's PostgreSQL
   credential dialog. Do not put credentials in M, DAX, or this project.
7. Apply `HospitalityIQ_Theme.json` using Power BI's report theme import.
8. Create a dedicated measure table and add the measures in
   [`DAX_Measures.md`](DAX_Measures.md).

## 2. Set up the semantic model

Create these active, one-to-many, single-direction relationships:

| One-side | Many-side | Purpose |
|---|---|---|
| `DimDate[date_key]` | `FactSalesLine[order_date]` | Daily order-date filters |
| `DimDate[date_key]` | `FactInventoryDaily[observation_date]` | Daily inventory filters |
| `DimCategory[category_id]` | `DimProduct[category_id]` | Category-to-product filtering |
| `DimProduct[product_id]` | `FactSalesLine[product_id]` | Product sales and revenue |
| `DimProduct[product_id]` | `FactInventoryDaily[product_id]` | Product inventory |
| `DimCustomer[customer_id]` | `FactSalesLine[customer_id]` | Customer sales and repeat purchase |
| `DimCohortMonth[month_start]` | `FactCustomerCohortMonthly[cohort_month]` | Cohort-row selection |
| `DimActivityMonth[month_start]` | `FactCustomerCohortMonthly[activity_month]` | Cohort activity-period selection |

Do not connect sales lines directly to inventory. They have different grains
(order detail versus product-day), and such a join would multiply revenue.
Keep both cohort-month relationships active through separate role-playing
month dimensions. Do not connect `DimDate` to the cohort fact: its rows
represent full months, so a daily date slicer would misrepresent monthly
cohort observations.

Mark `DimDate` as the date table using `date_key`. Sort `year_month` by
`month_start`; sort month-name labels by `month_number`. Hide
`DimProduct[category_name]` and use `DimCategory[category_name]` in visuals
to avoid duplicate category fields. Hide technical keys and the
`generator_slow_moving_label` field from end-user report pages.

## 3. Shared report design

- Set the canvas to 16:9 widescreen (1280 × 720).
- Use a white or very light grey canvas, navy titles, teal for positive
  operational indicators, and subtle gold for highlights.
- Use a consistent 32 px outer margin, aligned visual edges, and
  non-overlapping labels.
- Add the report name and a clearly visible
  **SYNTHETIC DATA — 2025 DEMONSTRATION ONLY** banner to every page.
- Use a shared navigation bar linking the six visible pages. Add page
  navigation buttons; avoid making navigation depend on bookmarks that also
  alter filters.
- Add slicers where meaningful: date range, month, quarter, category,
  product, ABC class, movement status, and order status. Use
  `DimDate` for daily periods, `DimProduct` for product classes, and the
  role-playing month dimensions on the cohort page.
- Sync only slicers with the same meaning and dimension. Do not sync the
  daily date-range slicer to cohort-month selections.
- Add a **Reset filters** button using a bookmark that captures each page's
  intended default filter state. Test that the bookmark resets slicers but
  does not send the user to another page.
- Configure visual interactions deliberately: category/product selections
  may cross-filter sales and inventory; order status affects sales only;
  inventory visuals must not filter sales through a fact-to-fact path.
- Use dynamic titles from the sample measures, and add concise tooltips
  showing the measure definition and current selection.
- Keep negative or unavailable growth values blank when the prior period
  is absent or zero.

ABC and movement labels are fixed annual classifications from the entire
2025 period. A date slicer can change current-period sales, but it must not
reclassify products. If a month is selected, label annual ABC contributions
as annual/fixed rather than implying that the selected-month revenue caused
the class.

## 4. Six report pages

### Page 1 — Executive Overview

**KPI cards (two aligned rows):** Total Revenue, Total Orders, Completed
Orders, Cancelled Orders, Total Customers, Total Products, Average Order
Value, Repeat Purchase Rate, Stock-Out Frequency, and Estimated Inventory
Fill Rate (measure `Inventory Fill Rate`).

**Visuals:** monthly revenue and completed-order trend; completed revenue
by category; top 10 products by completed revenue; distinct orders by
status; short synthetic-data insights text.

**Build notes:** Use measures from `Measures`, `DimDate`, `DimCategory`, and
`DimProduct`. Make the customer card definition explicit: `Total Customers`
is the full registered synthetic customer dimension (500); add
`Completed Purchase Customers` to a tooltip or subtitle if a filtered
purchaser count is intended.

### Page 2 — ABC Classification

**KPI cards:** A, B, and C product counts plus annual revenue by class.

**Visuals:** Pareto column/line chart using product annual revenue ranked by
`annual_revenue_rank` and cumulative percent from
`annual_cumulative_revenue_pct`; ABC class donut; class revenue
contribution; product ranking table with revenue, share, cumulative share,
category, and class. Use accessible conditional formatting for class and
inventory priority.

**Build notes:** The class field is computed using the existing completed-
revenue rule. The product that crosses 80% remains in A; the product that
crosses 95% remains in B. Sort by annual revenue rank and show the
cumulative measure as a percentage. Do not recalculate ABC from selected
month revenue.

### Page 3 — Slow-Moving Products

**KPI cards:** Slow-moving, regular, and non-moving product counts.

**Visuals:** movement-status distribution; bottom-selling products by
completed units; category-level movement counts; product-level units,
revenue, last sale date, active sales months, and movement status table;
review recommendation callout.

**Build notes:** Use `movement_status` from the analytical SQL view. The
rule is zero completed units = non-moving; otherwise, the bottom
category-relative quartile among positive sellers = slow-moving. Do not
substitute the generator's `is_slow_moving` field.

### Page 4 — Inventory and Stock-Out Analysis

**KPI cards:** stock-out product-days, stock-out frequency, zero closing
stock observations, unmet demand units, and estimated inventory fill rate.

**Visuals:** stock-out days by product and category; monthly stock-out
frequency; inventory availability/closing-stock trend; top products by
stock-out days and unmet units; product/category performance matrix.

**Build notes:** Frequency is flagged within-day events divided by observed
product-days. Zero closing stock is a separate end-of-day condition. Fill
rate is weighted as total fulfilled units divided by fulfilled plus unmet
demand. Use the independent inventory fact only; never join it to sales
lines for a revenue measure.

### Page 5 — Category Demand Trends

**KPI cards:** monthly completed units, monthly revenue, monthly demand
growth, highest-demand category, and lowest-demand category.

**Visuals:** monthly category-wise completed units; category revenue trend;
category comparison; month-over-month demand growth; category-by-month
heatmap; seasonal demand summary.

**Build notes:** Use the daily sales fact with `DimDate` and the category →
product → sales relationship so date-range filters remain exact. The SQL
monthly category view is an independent reconciliation check; it has 96
rows and its full-year totals must equal the sales-line measures. January
growth is blank because there is no December 2024 data.

### Page 6 — Customer Cohort and Retention

**KPI cards:** completed-purchase customers, repeat purchasers, repeat
purchase rate, number of observed cohorts, and weighted first-month
retention.

**Visuals:** cohort retention heatmap; monthly retention curve; new versus
returning cohort customers; customer completed-order-frequency distribution;
cohort size comparison.

**Build notes:** Use separate cohort-month and activity-month slicers. The
first completed purchase observed in 2025 defines the cohort; it is not a
signup or lifetime-first-purchase cohort. Leave not-yet-observable future
periods blank. The weighted age-one denominator includes only the 11
cohorts with an observed first follow-up month.

## 5. Product drill-through and tooltips

Create a hidden `Product Detail` drill-through page using
`DimProduct[product_id]` as the drill-through field. Include product,
category, ABC class, movement classification, 2025 completed revenue and
units, monthly sales, stock-out days, zero closing-stock days, unmet units,
and closing-stock trend. Add a **Keep all filters** setting only after
checking that fixed annual classifications remain clearly labelled.

Create a hidden report-page tooltip for product and category visuals with
current-period revenue/units, annual ABC class, movement class, stock-out
frequency, and the synthetic-data label. Keep tooltip fields limited to
metrics valid at the visual's grain.

These are supporting hidden pages; they do not replace or count as extra
visible dashboard pages.

## 6. Reconcile and save

With no filters applied, verify the metrics in
[`documentation/DASHBOARD_TESTING_REPORT.md`](../documentation/DASHBOARD_TESTING_REPORT.md).
Then test date, month, quarter, category, product, ABC, movement, and order
status selections individually and in combination. Review
[`DASHBOARD_USER_GUIDE.md`](../documentation/DASHBOARD_USER_GUIDE.md) for
semantics and manual validation.

Only after all six pages and the interaction tests are actually complete:

1. Save a real report as `HospitalityIQ_Dashboard.pbix`.
2. Capture screenshots from the rendered report and save them in
   `dashboard/screenshots/`.
3. Export the rendered report to `dashboard/exports/Dashboard_Preview.pdf`.
4. Record the Desktop version, refresh status, test outcomes, and any
   remaining issues in the dashboard testing report.

Do not create empty or placeholder visual deliverables. Do not publish the
PBIX to GitHub or Power BI Service without explicit owner approval.

## Official product references

- [PostgreSQL connector for Power Query](https://learn.microsoft.com/en-us/power-query/connectors/postgresql)
- [Create custom report themes in Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/create-reports/report-themes-create-custom)

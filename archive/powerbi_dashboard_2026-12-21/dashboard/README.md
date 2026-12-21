# HospitalityIQ – Demand & Inventory Intelligence

HospitalityIQ is the Power BI dashboard extension for Demand Queries –
Hospitality. It is designed for the synthetic 2025 dataset in database
`hospitality_demand`, schema `hospitality_analytics`. It does not use or
modify the original sample tables in `hospitality_demand.public`.

## Build status

The PostgreSQL dashboard views, reconciliation checks, Power Query M
templates, DAX measures, theme, model documentation, business insights, and
manual report-building guide are prepared. The nine views were created and
tested in PostgreSQL 18.1.

Power BI Desktop is not installed or available in this environment. No
`.pbix`, rendered screenshot, or PDF preview has been created. The included
assets are implementation inputs, not a claim that a Power BI report has
already been assembled or rendered. See
[`documentation/DASHBOARD_TESTING_REPORT.md`](documentation/DASHBOARD_TESTING_REPORT.md)
for automated results and pending Desktop tests.

## Implementation plan and status

1. Inspect the existing project, verified database, analytical SQL/results,
   and Power BI Desktop availability — complete.
2. Add additive dashboard SQL views and verify schema grain and all annual
   reconciliation benchmarks — complete.
3. Prepare the Power BI data model, M, DAX, theme, page design, and user
   instructions — assets complete; report assembly requires Power BI Desktop.
4. Validate Power BI visuals, DAX, filters, refresh, screenshots, and PDF —
   pending manual execution in Power BI Desktop.

## Start here

1. Read [`powerbi/Report_Build_Guide.md`](powerbi/Report_Build_Guide.md).
2. Review [`documentation/DATA_MODEL.md`](documentation/DATA_MODEL.md) and
   [`powerbi/DAX_Measures.md`](powerbi/DAX_Measures.md).
3. Run [`sql/dashboard_views.sql`](sql/dashboard_views.sql) against
   `hospitality_demand` with a role that can create views in the project
   schema.
4. Run [`sql/dashboard_validation.sql`](sql/dashboard_validation.sql) and
   review the actual execution capture in
   [`exports/dashboard_validation_output.txt`](exports/dashboard_validation_output.txt).
   The read-only target and original-schema inspection is in
   [`exports/dashboard_database_verification.txt`](exports/dashboard_database_verification.txt).
5. In Power BI Desktop, connect with the M templates in
   [`powerbi/Power_Query_M.md`](powerbi/Power_Query_M.md), use secure
   PostgreSQL credential settings, then assemble and test the report.

The scripts create or replace only the nine specifically named views in
`hospitality_analytics`. They do not create or delete databases, modify
source tables or rows, or reference `public`. The original sample database
and any other database named `hospitality_analytics` are outside the scope
of these scripts.

## Directory map

- `sql/` — additive view definitions and read-only reconciliation checks.
- `powerbi/` — theme JSON, Power Query M, DAX, and report build instructions.
- `documentation/` — architecture, model, user guide, test status, and
  query-derived business insights.
- `exports/` — actual SQL validation, insight, and database-verification
  output. No visual export exists until the report is created and rendered.
- `screenshots/` — intentionally contains no screenshots; see its README.

All data and findings are synthetic demonstrations. Do not present them as
actual client performance, forecasts, or approved hotel operating targets.
Do not publish to GitHub or Power BI Service without the project owner's
approval.

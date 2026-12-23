# Project Progress

**Project:** Demand Queries – Hospitality  
**Company:** MaMo TechnoLabs  
**Client scenario:** Heritage hotel group  
**Deadline:** 26 December 2026  
**Last updated:** 21 December 2026

## Implementation plan

1. Inspect and verify the existing PostgreSQL connection and sample schema.
2. Generate, clean, and validate the reproducible synthetic 2025 datasets.
3. Keep the existing public sample tables intact; create an isolated project
   schema within the requested primary database and import additively.
4. Execute and interpret exploratory SQL.
5. Execute all six required advanced SQL analyses and validate their
   definitions, thresholds, and denominators.
6. Prepare the ER diagram, data dictionary, query-results report, quality
   report, final project report, final testing report, and reproducible
   handoff.

## Milestones

| Milestone | Status | Evidence |
|---|---|---|
| 1. Project setup and schema verification | Complete | Verified `hospitality_demand` on PostgreSQL 18.1. Its public schema has six sample tables, six primary keys, five foreign keys, and 18 rows. Confirmed the public tables are not the synthetic project dataset and do not have `is_synthetic` fields. |
| 2. Synthetic dataset generation | Complete | Generated six CSVs for 2025 with seed `20251226`; SHA-256 checksums matched across repeat runs with pinned dependencies. |
| 3. Importing, cleaning and validation | Complete | Cleaned copies preserve raw files; eight Python quality checks passed. Imported 8 / 100 / 500 / 5,000 / 15,000 / 36,500 rows into the `hospitality_analytics` schema of `hospitality_demand`. Database-side revenue, inventory, label, and row-count validations passed. |
| 4. Exploratory SQL analysis | Complete | Four exploratory queries executed against `hospitality_demand.hospitality_analytics`; actual outputs are saved under `reports/results/`. |
| 5. Advanced mandatory analytical queries | Complete | All six analyses executed against the same schema with CSV exports. The independent cross-analysis validator passed checks for ABC boundaries, category quartiles, stock-out denominators, monthly growth, cohort retention, and KPI rates. |
| 6. Documentation and final submission preparation | Complete | ER diagram, data dictionary, complete README, query-results report, data-quality report, final project report, final testing report, output CSVs, requirements, ignore rules, and this progress report are prepared. |

## Verified database target and preservation

- **Current primary target:** database `hospitality_demand`, schema
  `hospitality_analytics`.
- The existing `hospitality_demand.public` sample tables remain unchanged.
  The six project tables were created in a separate schema and do not collide
  with the public tables.
- The project schema and its imported dataset are additive; no rows were
  deleted, replaced, or truncated.
- A separate database also named `hospitality_analytics` already existed
  from earlier setup. It was not created or used in this revision and was
  left untouched. Do not remove it without explicit approval.
- PostgreSQL credentials are supplied through the process environment only;
  no password was added to project files.
- No GitHub repository was published.

## Dataset contract and assumptions

- Synthetic calendar coverage: 1 January–31 December 2025.
- Tables: 8 categories, 100 products, 500 customers, 5,000 orders, 15,000
  order-detail rows, and 36,500 daily inventory observations.
- Fixed generation seed `20251226`; direct Python dependencies are pinned
  in `requirements.txt`.
- All synthetic table rows carry `is_synthetic = true`; generated email
  addresses use the reserved `.test` domain.
- Completed order-detail units reconcile to `inventory.units_sold` by
  product/date. `stockout_flag` represents a synthetic within-day event with
  unmet demand; zero closing stock is a separate end-of-day state.
- `products.is_slow_moving` is a generator label, not the analytical
  movement criterion. Analytical slow movers are the category-relative
  bottom quartile of positive completed unit sales; zero completed sales
  would be classified non-moving.
- Customer cohorts are based on first completed purchase observed in 2025,
  not signup date or pre-2025 lifetime history.

## Verified results

- PostgreSQL project-schema counts: 8 categories, 100 products, 500
  customers, 5,000 orders, 15,000 order details, 36,500 inventory rows
  (**57,108 total**).
- Completed-order net revenue: **$3,854,111.10**.
- Completed / cancelled orders: **4,874 / 126**; cancellation rate **2.5200%**.
- Completed purchasers / repeat purchasers: **499 / 459** (repeat rate
  **91.9840%**). The earlier CSV validation's count of 462 uses orders of
  any status, so it is a different definition.
- ABC SKU counts: **34 A / 30 B / 36 C**. A contributes **80.1690%** of
  completed revenue under the documented boundary-crossing rule.
- Product movement: **28 slow-moving candidates / 72 regular / 0
  non-moving** under the category-relative bottom-quartile rule.
- Inventory: **600** flagged stock-out days (1.6438% of product-days),
  **35** zero-closing-stock observations, **1,551** simulated unmet
  units, and **95.9105%** estimated fill rate.
- Cohorts: 12 first-purchase months and 499 completed-order customers.
  Weighted age-1 retention is 40.4858% across 11 eligible cohorts.
- Category-month output contains 96 rows; its completed units and revenue
  reconcile to the KPI and sales totals.

## Limitations and pending non-project action

- All findings describe synthetic data and must not be interpreted as
  client results, forecasts, or approved hotel operating targets.
- The period covers one year; no real client data or pre-2025 purchase
  history is available.
- The slow-moving bottom quartile is a screening heuristic because no
  operational reorder points or absolute minimum-sales targets were given.
- Stock-outs and unmet demand are simulated. Cohort retention is monthly
  completed-purchase activity, not cumulative retention.
- GitHub publishing remains intentionally unperformed; it requires the
  project owner's approval.
- Test iterations and resolved failures are recorded in
  `reports/FINAL_TESTING_REPORT.md`.

## Evidence files

- Actual SQL exports and database validation: `reports/results/`
- Python validation summary: `reports/data_quality_report.json`
- Advanced export validation summary: `reports/analysis_validation.json`
- Detailed findings and assumptions: `reports/QUERY_RESULTS_REPORT.md`
- Test history: `reports/FINAL_TESTING_REPORT.md`

## Archived Power BI exploration — historical, superseded

The dashboard extension uses the same primary database,
`hospitality_demand.hospitality_analytics`. It does not create another
database, change the existing source tables, or modify/delete records in the
original `hospitality_demand.public` sample schema.

| Milestone | Status | Evidence |
|---|---|---|
| Earlier Power BI supporting assets | Archived; no PBIX report | Existing DAX/M/theme/report-guide and Power BI-specific documentation were moved to `archive/powerbi_dashboard_2026-12-21/`. No PBIX, screenshot, or PDF was fabricated. |
| PostgreSQL dashboard views and reconciliation | Complete; reused | Nine additive views and their validation were executed and verified in the prior dashboard work; their SQL and actual outputs remain available. |
| Power BI rendering and service deployment | Not performed | Power BI Desktop was unavailable. The user subsequently replaced the active dashboard request with Streamlit. |

### Preserved dashboard SQL assets and actual outputs

- View definitions: `dashboard/sql/dashboard_views.sql`.
- Executable read-only checks: `dashboard/sql/dashboard_validation.sql`.
- Actual validation output: `dashboard/exports/dashboard_validation_output.txt`.
- Actual category/product insight output:
  `dashboard/exports/dashboard_insights_actual.txt`.
- Read-only database and original public-schema verification:
  `dashboard/exports/dashboard_database_verification.txt`.
- Superseded Power BI M, DAX, theme, and report guide:
  `archive/powerbi_dashboard_2026-12-21/dashboard/powerbi/`.
- Platform-independent SQL insights and migration audit remain under
  `dashboard/documentation/`.
- The views returned 365 dates, 12 months, 8 categories, 100 products,
  500 customers, 15,000 sales lines, 36,500 inventory product-days, 96
  category-month rows, and 78 observable cohort/activity-month rows.
- Annual dashboard results reconcile to $3,854,111.10 revenue, 4,874
  completed / 126 cancelled orders, 34/30/36 ABC products, 28 slow-moving /
  72 regular / 0 non-moving products, 600 flagged stock-out days, and
  40.4858% weighted age-one cohort retention from 200/494 customers.
- A read-only rerun verified the original public schema still has its six
  sample tables and 18 sample rows (3 categories, 4 products, 2 customers,
  2 orders, 3 order details, 4 inventory), with six primary / five
  foreign-key constraints. Dashboard SQL contains no DML against public or
  the source tables.
- No `.pbix`, Power BI screenshot, or Power BI PDF has been created. No
  Power BI Service deployment or GitHub publication was performed.

## Active dashboard — Streamlit implementation

The Streamlit application supersedes the Power BI plan without removing
the preserved archive. It reads from the existing PostgreSQL views in Live
mode or checked-in project CSVs/results in Offline demonstration mode.
Dashboard reads are transactional and read-only; the application creates no
database objects and does not change either the project tables or the
original `public` sample.

| Area | Status | Evidence |
|---|---|---|
| Streamlit architecture and configuration | Complete | Requirements, ignored local `.env`, source-mode guard, local-only binding, and launch script are present. |
| Explicit source modes | Offline verified; Live connection pending | Offline renders from saved synthetic data. Live mode requires `PGUSER` and `PGPASSWORD`; neither is configured in the current environment, so no new live dashboard connection is claimed. |
| Ten-page modular dashboard | Complete; offline verified | Executive Overview, ABC, Movement, Inventory, Demand, Cohorts, Data Quality, SQL Explorer, Reports & Downloads, and About pages render with the custom sidebar navigation. |
| Filters, calculations, and exports | Complete; offline verified | Filtered KPI/trend calculations, CSV/Excel exports, fixed allow-listed SQL Explorer, quality checks, and cohort/stock-out denominators are covered by tests. |
| Python/AppTest validation | PASS | `python -m pytest tests -q`: 15 passed. `compileall` and Pylance workspace diagnostics passed. All ten pages were rendered by Streamlit AppTest. |
| Local run/browser smoke test | PASS | Streamlit health endpoint returned `ok`; the app listened only on `127.0.0.1:8501`. Browser smoke test displayed the custom sidebar, synthetic notice, KPI cards, and charts. |
| Live PostgreSQL dashboard execution | Pending | The database and view setup had been verified in the earlier project milestone, but current environment credentials are absent. Re-run Live mode after the owner configures the ignored `.env` or process environment. |
| Permanent archive deletion / publishing | Not performed | Archived Power BI deletion candidates remain listed for owner approval; no GitHub repository was published. |

### Current dashboard references

- Entry point and run command: `dashboard/app.py`, `run_dashboard.ps1`.
- Usage and local configuration: `dashboard/documentation/USER_GUIDE.md`.
- Data flow and read-only behavior: `dashboard/documentation/ARCHITECTURE.md`.
- Current validation outcomes and limitations:
  `dashboard/documentation/DASHBOARD_TESTING_REPORT.md`.
- Ten query scripts and actual SQL exports remain under `sql/analysis/` and
  `reports/results/`.
- Project-level run, database target, and preservation notes are in
  `README.md`.

## Milestone 7 | 23 December 2026
Checkpoint and migration recorded in docs/MIGRATION.md. Verified live database and seven views. Retired legacy platforms.
## Milestone 8 | 23 December 2026
FastAPI services added. Both modes exercised against the six analytical modules. Class contribution calculated from unrounded revenue.
## Milestone 9 | 23 December 2026
React routes, visualizations, controls, exports and tools implemented. Browser verification follows in milestone 10.
## Milestone 10 | 23 December 2026
See reports/HOSPITALITYIQ_TESTING.md for benchmark and coverage details. 16 Pytest and 2 Vitest tests passed, production build and Chrome workflow passed, 25 checks passed in each mode. Default API port reserved here. Launcher verified on 8800 with Vite on 5173. Screenshots captured. No publication.

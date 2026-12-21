# Demand Queries – Hospitality

Synthetic hospitality demand analysis project for MaMo TechnoLabs and a
heritage-hotel-group client scenario. Every generated row and finding is
synthetic, not a record or result from a real hotel.

## Project status

The PostgreSQL dataset, six required analytical SQL queries, actual result
exports, reports, and a modular ten-page Streamlit dashboard are maintained
in this workspace. See [PROGRESS.md](PROGRESS.md) for milestones and verified
counts, and [reports/FINAL_PROJECT_REPORT.md](reports/FINAL_PROJECT_REPORT.md)
for findings and limitations.

The active dashboard is a local Python application, not a hosted service.
It offers two explicit modes:

- **Offline demonstration** (default): reads the synthetic CSVs and saved
  outputs from earlier PostgreSQL executions. It does not execute SQL.
- **Live PostgreSQL**: reads approved dashboard views from the existing
  database. Dashboard transactions are read-only.

The application never silently changes source modes. No public deployment or
GitHub publication has been performed.

## Database target and data preservation

The verified PostgreSQL 18 primary database is **`hospitality_demand`**.
Project tables and data are isolated in schema
**`hospitality_demand.hospitality_analytics`**. The pre-existing sample
tables in `hospitality_demand.public` remain separate and untouched by this
dashboard.

A separate database also named `hospitality_analytics` existed from earlier
setup. It is not the current project target and was not altered or removed.
Do not delete databases or project data without explicit approval.

Live dashboard access requires the existing `vw_dashboard_*` read-only views
in the project schema. The application does not create, replace, or delete
database objects.

## Synthetic dataset

The Python generator uses fixed seed `20251226` and produces six CSV datasets
covering 1 January–31 December 2025:

| Dataset / table | Rows |
|---|---:|
| categories | 8 |
| products | 100 |
| customers | 500 |
| orders | 5,000 |
| order_details | 15,000 |
| inventory | 36,500 |

All rows are labeled `is_synthetic = true`. Guest emails use the reserved
`example.test` domain. See the [data dictionary](docs/DATA_DICTIONARY.md)
and [dataset quality report](reports/DATA_QUALITY_REPORT.md) for field
definitions and limitations.

## Dashboard pages

1. **Executive Overview** — selected-period business KPIs, monthly revenue,
   category contribution, and generated insights.
2. **ABC Classification** — annual completed-revenue share, cumulative
   thresholds, and product-level classes.
3. **Product Movement** — category-relative slow-moving candidates,
   regular movers, and zero-sale non-moving products.
4. **Inventory Intelligence** — stock-out events, zero closing stock, unmet
   demand, fill rate, and product-level risk.
5. **Demand Trends** — category-month units/revenue and month-over-month
   changes.
6. **Customer Cohorts** — first-observed purchase cohorts, retention heatmap,
   and eligibility-weighted retention.
7. **Data Quality** — row counts, uniqueness, synthetic labels, references,
   2025 coverage, cancelled revenue handling, and sales/inventory
   reconciliation.
8. **SQL Explorer** — inspect and run only the ten approved analysis SQL
   scripts; arbitrary SQL input is not supported.
9. **Reports & Downloads** — project documents, six synthetic input files,
   SQL files, and actual saved result exports.
10. **About & Data Guide** — rendered schema diagram, definitions, source
    modes, provenance, and limitations.

Global filters appear on applicable sales and inventory pages. Customer
cohort denominators are not filtered by a daily date range. ABC and movement
classes are based on the verified full-year outputs and are not recalculated
from ad hoc page selections. Monthly trend values use the exact date range;
growth is omitted when either month in the comparison is partial or the
prior value is zero.

## Requirements

- PostgreSQL 18 with the already verified `hospitality_demand` database and
  `hospitality_analytics` schema.
- Python 3.14.2 (the existing project environment).
- PowerShell on Windows to use the convenience launch script.

Python packages are listed in [requirements.txt](requirements.txt).

## Run locally (PowerShell)

From the project root:

```powershell
py -3.14 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

For **Offline demonstration**, launch without configuring PostgreSQL:

```powershell
.\run_dashboard.ps1
```

Open `http://localhost:8501`. The default selected source is Offline
demonstration; choose **Live PostgreSQL** in the sidebar only when valid
connection variables and the required views are available.

For **Live PostgreSQL**, edit the ignored `.env` file or set these process
environment variables securely:

```text
PGHOST=localhost
PGPORT=5432
PGUSER=<your PostgreSQL role>
PGPASSWORD=<your PostgreSQL password>
PGDATABASE=hospitality_demand
```

Never commit `.env`, share its contents, or put credentials in scripts or
tracked configuration. `.gitignore` excludes `.env`. The app rejects any
`PGDATABASE` other than `hospitality_demand`, verifies access to
`hospitality_analytics`, and reports connection failures without falling
back to offline data.

To launch without the helper script:

```powershell
& .\.venv\Scripts\python.exe -m streamlit run dashboard\app.py --server.address 127.0.0.1 --server.port 8501
```

To stop the local server, press `Ctrl+C` in the PowerShell window.

## Test

Run the focused Python and Streamlit AppTest suite:

```powershell
& .\.venv\Scripts\python.exe -m pytest tests -q
```

The suite covers filters, KPI denominators, partial-month growth handling,
cohort retention denominator semantics, SQL catalog restrictions, quality
checks, reconciliation against the saved PostgreSQL exports, and offline
rendering of all ten pages. It does not substitute for a live PostgreSQL
connection test when credentials or the database service are unavailable.

## Analytical SQL and actual outputs

The ten approved analysis scripts are in `sql/analysis/`; their actual
outputs are in `reports/results/`. The [query-results report](reports/QUERY_RESULTS_REPORT.md)
explains each business question, SQL logic, measured findings, recommended
actions, assumptions, and limitations. The export validator is
`scripts/validate_analysis_exports.py`.

The dashboard uses:

- `dashboard/sql/dashboard_views.sql` — previously verified additive
  read-only views.
- `dashboard/sql/dashboard_validation.sql` — read-only reconciliation
  checks.
- `dashboard/exports/` — retained actual view validation and insight output.

The app's Live mode only reads those views. It does not import, update, or
delete project records, and it does not write to the original public sample
tables.

## Project structure

```text
.env.example
.gitignore
requirements.txt
run_dashboard.ps1
dashboard/
  app.py
  analytics.py
  config.py
  context.py
  data_quality.py
  data_service.py
  database.py
  filters.py
  query_catalog.py
  ui.py
  app_pages/              Ten modular page renderers
  sql/                    Existing PostgreSQL views and validation
  documentation/          Architecture, guide, testing, migration audit
data/
  raw/                    Six synthetic CSV datasets
  cleaned/                Regenerable cleaned copies; git-ignored
docs/                     ER diagram and data dictionary
reports/                  Project, quality, query, test reports and outputs
scripts/                  Generation, import, validation, SQL export
sql/
  analysis/                Ten individual query files
tests/                    Analytics, safety, data, and AppTest coverage
archive/
  powerbi_dashboard_2026-12-21/  Preserved superseded Power BI assets
```

Power BI-specific assets were moved to the archive, not permanently deleted.
The [migration audit](dashboard/documentation/FILE_MIGRATION_AUDIT.md) lists
deletion candidates; none may be removed without owner approval.

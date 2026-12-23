<div align="center">

# HospitalityIQ
**Demand & Inventory Intelligence**

[Quick start](#quick-start) · [Findings](#findings) · [Dashboard tour](#dashboard-tour) · [Architecture](#architecture) · [Verification](#verification)

</div>

HospitalityIQ helps hotel purchasing teams decide which products to prioritize, where demand went unfilled, and how often guests returned. Explore the 2025 Heritage Hotel Group scenario in a browser, then trace each finding to its SQL query and saved results.

> **Synthetic demonstration dataset — not actual hotel performance.** All figures cover January through December 2025.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="screenshots/live-dark.png">
  <img alt="Executive Overview showing annual revenue, order status, monthly sales and product rankings" src="screenshots/overview.png" width="100%">
</picture>

## Quick start

**Try the dashboard without PostgreSQL.** The repository includes the synthetic CSVs and verified SQL exports. The project was tested on Windows with Python 3.14 and Node.js 22.17.

```powershell
git clone https://github.com/Jatinpatel321/hospitality_demand_analysis.git
cd hospitality_demand_analysis
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
.\run_project.ps1
```

Open [HospitalityIQ](http://localhost:5173). **Offline demo** is selected on first use. For subsequent launches, run only `.\run_project.ps1` from the project root. The launcher reuses running services and prints the API and Swagger URLs.

**First walkthrough** — Open **Inventory Intelligence** and compare stock-out events with zero closing stock. Filter to one quarter, inspect the product heatmap, then open **SQL Query Explorer** and select query 07 to review the annual calculation.

<details>
<summary><strong>Connect an existing PostgreSQL database</strong></summary>

The live integration was tested with PostgreSQL 18.1. Before starting the backend, copy [`.env.example`](.env.example) to `.env` if you do not already have one. Enter credentials for a read-only role with schema usage and SELECT access. Keep this file local.

| Setting | Expected value |
|---|---|
| Host and port | `localhost` · `5432` |
| Database | `hospitality_demand` |
| Schema | `hospitality_analytics` |
| Required objects | [Six project tables](docs/DATA_DICTIONARY.md) and [seven dashboard views](sql/dashboard_views.sql) |

The separate database named `hospitality_analytics` is rejected. Startup leaves the original `public` samples untouched. Avoid running historical schema, import or generation scripts against an existing installation.

Select **Live PostgreSQL** in the header and run **Data Quality → Run Validation**. The browser remembers the source. If the connection fails, the dashboard shows an error and leaves the source selection unchanged.

</details>

<details>
<summary><strong>Start the services manually or change the API port</strong></summary>

The launcher defaults to port 8000 and falls back to 8800 when Windows reserves 8000. To run manually, use two PowerShell terminals in the repository root. Keep the API port consistent in both commands.

**Terminal 1 · FastAPI**

```powershell
.\.venv\Scripts\python -m uvicorn backend.app.main:app --reload --port 8800
```

**Terminal 2 · Vite**

```powershell
$env:IQ_PORT = '8800'
npm.cmd --prefix frontend run dev
```

Open [Swagger UI](http://localhost:8800/docs) for this configuration. Use Ctrl+C in each terminal to stop the services. The application has no authentication. Keep both services on loopback.

</details>

## Findings

The annual analysis covers **57,108 records**, including 5,000 orders, 15,000 order lines and 36,500 daily inventory observations.

| Business question | Annual result | Interpretation |
|---|---|---|
| Which products deserve the closest review? | [34 of 100 products generated 80.17% of net revenue](reports/results/05_abc_classification.csv) | Prioritize availability checks for Class A items. Revenue share alone does not establish profitability. |
| Where did supply fall short? | [600 stock-out product-days and 1,551 unmet units](reports/results/07_stockout_inventory_performance.csv) | Only 35 observations ended at zero stock. Closing balances alone miss much of the simulated within-day shortage. |
| Which items moved slowly? | [28 products fell in their category’s lowest sales quartile](reports/results/06_slow_moving_products.csv) | Review seasonality and reorder quantities before changing the assortment. |
| How quickly did customers return? | [200 of 494 eligible customers returned the next month](reports/results/09_customer_cohort_retention.csv) | Month-one retention was 40.49%. December entrants had no observable following month. |

[Annual KPI export](reports/results/10_business_kpis.csv) · [Business insights](docs/BUSINESS_INSIGHTS.md) · [Full reconciliation](reports/HOSPITALITYIQ_TESTING.md)

## Dashboard tour

| Inventory Intelligence | Customer Retention |
|---|---|
| [![Monthly stock-out frequency and fill rates](screenshots/inventory.png)](screenshots/inventory.png) | [![Cohort retention by month since acquisition](screenshots/retention.png)](screenshots/retention.png) |

[SQL explorer](screenshots/sql.png) · [Dark theme](screenshots/live-dark.png) · [Mobile view](screenshots/mobile.png)

| Workspace | What to explore |
|---|---|
| **Executive Overview** | Compare completed revenue, units, order mix and category rankings. Click a category bar to narrow the selection. |
| **ABC Classification** | Follow the Pareto curve. Products crossing the 80% or 95% threshold remain in the preceding class. |
| **Product Movement** | Compare positive sellers within each category. Zero sellers form a separate non-moving group. |
| **Inventory Intelligence** | Compare stock-out product-days with observed product-days. Fill rate divides fulfilled units by fulfilled plus unmet units. |
| **Demand Trends** | Switch between revenue and units. Growth requires adjacent full months and a positive baseline. One year cannot establish a forecast. |
| **Customer Retention** | Track cohorts from the first completed purchase observed in 2025. Weighted rates use eligible customers only. Dashes mark unobservable periods. |
| **Data Quality** | Run checks for counts, missing values, duplicates, references, prices, quantities and reconciliation. |
| **SQL Query Explorer** | Inspect ten predefined queries and their business logic. Run them live or review saved outputs offline. |
| **Reports and Exports** | Download SQL, result files, project reports and documentation. |
| **About Project** | Review the workflow, entity relationships, scope and limitations. |

**Filter scope.** ABC and movement labels stay fixed for the year. Retention keeps the full cohort denominators. Cancellation rate includes both order statuses. Months without sales may be absent from filtered trends.

**Exports.** The page header exports the detail table. Use the table controls to export searched and sorted rows as CSV or Excel. Chart download buttons save SVG plots. Print captures the current view.

## Architecture

```mermaid
flowchart LR
    DB[(PostgreSQL)] --> SQL[Read-only views and queries]
    SQL --> API[FastAPI]
    CSV[CSV datasets and verified exports] --> API
    API --> UI[React dashboard]
```

| Layer | Implementation |
|---|---|
| [Frontend](frontend/src) | React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query and Table, Recharts and Motion |
| [Backend](backend/app) | FastAPI, Pydantic, Pandas and OpenPyXL. SQLAlchemy and Psycopg provide pooled read-only transactions with a 15-second SQL timeout. |
| [Live analytics](sql/analysis) | PostgreSQL views and approved SQL queries for ranking, time series, cohorts and reconciliation |
| [Offline analytics](data/raw) | Synthetic source files and [verified outputs](reports/results), including the text profile for query 01 |

<details>
<summary><strong>REST API reference</strong></summary>

Use `mode=offline` or `mode=live` on source-dependent endpoints. The browser sends requests through the Vite proxy. Database credentials stay on the backend.

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` · `/api/filters` | Source status and product catalog |
| GET | `/api/dashboard/{page}` | `overview`, `abc`, `movement`, `inventory`, `demand` or `retention` |
| POST | `/api/data-quality/validate` | Run read-only validation |
| GET | `/api/sql/queries` | Approved query catalog and source code |
| POST | `/api/sql/execute` | Execute a catalog entry selected by `query` |
| GET | `/api/reports` · `/api/reports/download` | List or download approved files by `file` |
| POST | `/api/excel` | Export a JSON `records` array as an Excel workbook |

Dashboard filters include `start`, `end`, `product`, `category`, `abc`, `movement` and `status` where applicable. See [endpoint definitions](backend/app/main.py) for parameter validation.

</details>

## Verification

The [23 December 2026 test report](reports/HOSPITALITYIQ_TESTING.md) records **16 passing backend tests**, **2 passing frontend tests** and **25 successful validation checks per source**. The production build and Chrome walkthrough also passed.

```powershell
.\.venv\Scripts\python -m pytest -q
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run e2e
```

Pytest skips live integration when credentials are absent. The Playwright walkthrough requires both services, local Chrome and configured PostgreSQL.

## Project documentation

[Data dictionary](docs/DATA_DICTIONARY.md) · [ER diagram](docs/ER_DIAGRAM.md) · [SQL guide](sql/analysis/README.md) · [Query results](reports/QUERY_RESULTS_REPORT.md) · [Final project report](reports/FINAL_PROJECT_REPORT.md) · [Migration audit](docs/MIGRATION.md) · [Progress log](PROGRESS.md)

---

**Jatin Patel** · MaMo TechnoLabs · Demand Queries – Hospitality · Internship submission due 26 December 2026

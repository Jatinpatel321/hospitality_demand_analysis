# HospitalityIQ — Demand & Inventory Intelligence

Jatin Patel · MaMo TechnoLabs · Heritage Hotel Group · Submission 26 December 2026

Synthetic demonstration dataset — not actual hotel performance.

Use 2025 sales, customer and product-day observations to prioritize replenishment, review low movement, assess unmet demand and compare observed repeat purchases.

## Run on Windows

Use Python 3.14 and Node 22.17 or compatible newer Node 22. From the repository root, create the environment only if missing.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
.\run_project.ps1
~~~

Open [the dashboard](http://localhost:5173). The launcher checks existing services and reports process IDs for new ones. Stop those processes after the demo or use Ctrl+C with manual startup. The default API is on port 8000. When Windows reserves it, the launcher uses [port 8800](http://localhost:8800/docs). The API root serves endpoints under /api and Swagger at /docs.

Manual startup in two terminals, using the alternate port on this computer. Use 8000 in both places where available.

~~~powershell
.\.venv\Scripts\python -m uvicorn backend.app.main:app --reload --port 8800
~~~
~~~powershell
$env:IQ_PORT = '8800'
cd frontend
npm.cmd run dev
~~~

## Data sources

Offline demo is the first-run default. It needs no database. It uses data/raw and reports/results, including the original text profile for query 01. The source selector persists in this browser. A live connection failure displays an error. Switch modes explicitly.

For live operation configure the ignored root .env from .env.example before startup. Use a role with SELECT and schema usage only. The existing PostgreSQL 18.1 server on localhost port 5432 must already have hospitality_demand, schema hospitality_analytics and [the seven views](sql/dashboard_views.sql). The separate database named hospitality_analytics is rejected. The original public samples remain separate. No setup DDL, import or generation is part of launch. Do not run the historical schema or import scripts against an existing installation.

## Workflow

React Router, TypeScript, Tailwind, Motion, Recharts and TanStack Query/Table consume FastAPI through the Vite proxy. The backend reuses pooled SQLAlchemy/Psycopg read-only transactions, a 15-second SQL timeout and Pandas summaries. Tables support search, sorting, paging, CSV and Excel. Heading exports contain the page detail table. Use chart icons for SVG plots and the printer for the current view. Use Refresh after changing data. Offline files should stay fixed during a demo.

* Executive Overview shows completed sales and order mix. Use Filters for month, quarter, product, category, class, movement and status. Click category bars to narrow results. Cancellation rate always uses all statuses. Registered customers are a catalog count.
* ABC Classification uses prior cumulative revenue at 80% and 95% so the crossing product stays in its class. Product Movement uses category-relative bottom quartiles of positive sellers and separate zero sellers. Both retain annual labels under filtering.
* Inventory Intelligence separates simulated within-day events from empty closing balances. Frequency divides events by product-days. Fill divides fulfilled units by fulfilled plus unmet units.
* Demand Trends compares monthly units and revenue. Growth requires adjacent full observed months and a positive baseline. Sparse selections omit inactive months. One year cannot establish a forecast.
* Customer Retention uses the first observed completed purchase of 2025 and keeps full cohorts fixed. Future periods are blank. Weighted retention divides retained customers by eligible customers.
* Data Quality runs source checks on demand. SQL Query Explorer runs only the ten catalog entries or reads their saved output. Reports and Exports provides allow-listed files. About Project explains the pipeline.

## API

GET /api/health and /api/filters identify the source and catalog. GET /api/dashboard/{page} serves overview, abc, movement, inventory, demand and retention. Use mode=live or mode=offline. Optional query parameters include start, end, product, category, abc, movement and status.

POST /api/data-quality/validate runs checks. GET /api/sql/queries returns the source catalog. POST /api/sql/execute accepts query and mode parameters. GET /api/reports and GET /api/reports/download?file=... serve the library. POST /api/excel accepts a JSON records array. This local demonstration has no authentication. Keep it on loopback.

## Evidence

[Data dictionary](docs/DATA_DICTIONARY.md) · [ER diagram](docs/ER_DIAGRAM.md) · [Original SQL](sql/analysis/README.md) · [Findings](docs/BUSINESS_INSIGHTS.md) · [Migration](docs/MIGRATION.md) · [Testing](reports/HOSPITALITYIQ_TESTING.md) · [Screenshots](screenshots)

Class A accounts for 80.1690% of completed revenue across 34 products. Review replenishment for high-contribution items alongside the 600 stock-out days. Only 35 observations ended with zero stock. Month-one retention was 40.4858% among eligible cohorts.

~~~powershell
.\.venv\Scripts\python -m pytest -q
cd frontend
npm.cmd test
npm.cmd run build
npm.cmd run e2e
~~~

Browser tests require running services, local Chrome and configured PostgreSQL. Pytest skips live integration without credentials. Historical internship reports and PROGRESS.md describe earlier phases.

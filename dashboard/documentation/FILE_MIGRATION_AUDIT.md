# Dashboard platform migration and file disposition

**Migration date:** 21 December 2026  
**Previous platform:** Power BI (supporting assets only; no PBIX report)  
**Active platform:** Streamlit

## Reused and retained in the active dashboard

- `dashboard/sql/dashboard_views.sql` — validated read-only analytical views.
- `dashboard/sql/dashboard_validation.sql` — PostgreSQL reconciliation
  checks.
- `dashboard/exports/dashboard_validation_output.txt` — actual view checks.
- `dashboard/exports/dashboard_insights_actual.txt` — actual query output.
- `dashboard/exports/dashboard_database_verification.txt` — target and
  original-schema verification.
- `dashboard/documentation/BUSINESS_INSIGHTS.md` — platform-independent,
  SQL-derived insights.
- Existing datasets, SQL analyses, result exports, reports, and database
  records remain in their original locations.

## Archived assets

Power BI-specific files were moved, not deleted, to
`archive/powerbi_dashboard_2026-12-21/`:

- Former `dashboard/README.md`.
- Former `dashboard/powerbi/` contents: DAX measures, Power Query M,
  Power BI theme JSON, and Power BI report build guide.
- Former Power BI-specific dashboard architecture, model, user guide, and
  testing report.
- Former Power BI-specific export and screenshot status instructions.

The archive includes an `ARCHIVE_NOTICE.md`. It is outside the active
`dashboard/` tree and is not imported by the application.

## Proposed deletion list — approval required

The following archived paths are candidates for eventual removal because
they describe or configure the superseded Power BI implementation:

1. `archive/powerbi_dashboard_2026-12-21/dashboard/README.md`
2. `archive/powerbi_dashboard_2026-12-21/dashboard/powerbi/`
3. `archive/powerbi_dashboard_2026-12-21/dashboard/documentation/DASHBOARD_ARCHITECTURE.md`
4. `archive/powerbi_dashboard_2026-12-21/dashboard/documentation/DATA_MODEL.md`
5. `archive/powerbi_dashboard_2026-12-21/dashboard/documentation/DASHBOARD_USER_GUIDE.md`
6. `archive/powerbi_dashboard_2026-12-21/dashboard/documentation/DASHBOARD_TESTING_REPORT.md`
7. `archive/powerbi_dashboard_2026-12-21/dashboard/exports/README.md`
8. `archive/powerbi_dashboard_2026-12-21/dashboard/screenshots/README.md`

No proposed deletion has been performed. The source SQL views and actual
query outputs are not candidates for deletion. Historical progress entries
will remain accurate and identify the Power BI assets as superseded.

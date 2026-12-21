"""Streamlit entry point for the Hospitality Demand Analysis dashboard."""

from __future__ import annotations

import streamlit as st
import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

from dashboard.config import (
    EXPECTED_DATABASE,
    LIVE_MODE,
    OFFLINE_MODE,
    PROJECT_SCHEMA,
    ConfigurationError,
)
from dashboard.context import DashboardContext
from dashboard.database import connection_status
from dashboard.filters import (
    FILTERS_BY_PAGE,
    DashboardFilters,
    render_sidebar_filters,
)
from dashboard.app_pages import (
    about,
    abc,
    cohorts,
    demand,
    inventory,
    movement,
    overview,
    quality,
    reports,
    sql_explorer,
)


PAGE_RENDERERS = {
    "Executive Overview": overview.render,
    "ABC Classification": abc.render,
    "Product Movement": movement.render,
    "Inventory Intelligence": inventory.render,
    "Demand Trends": demand.render,
    "Customer Cohorts": cohorts.render,
    "Data Quality": quality.render,
    "SQL Explorer": sql_explorer.render,
    "Reports & Downloads": reports.render,
    "About & Data Guide": about.render,
}


def _show_connection_error(error: Exception) -> None:
    if isinstance(error, ConfigurationError):
        st.error(f"Live PostgreSQL mode is not configured: {error}")
    elif isinstance(error, SQLAlchemyError):
        st.error(
            "Live PostgreSQL connection or query failed. Check the PostgreSQL "
            "service, network access, and PGHOST/PGPORT/PGUSER/PGPASSWORD/"
            "PGDATABASE configuration. No offline fallback was used."
        )
    else:
        st.error(f"Live PostgreSQL mode could not start: {error}")
    st.stop()


def _live_status() -> dict:
    status = connection_status()
    if status.get("database_name") != EXPECTED_DATABASE:
        raise RuntimeError(
            f"Connected database is {status.get('database_name')!r}; "
            f"expected {EXPECTED_DATABASE!r}."
        )
    if not status.get("project_schema_exists"):
        raise RuntimeError(
            f"Required schema '{PROJECT_SCHEMA}' is not available."
        )
    if not status.get("project_schema_usage"):
        raise RuntimeError(
            "The configured PostgreSQL role does not have schema USAGE permission."
        )
    return status


def _prepare_context(page_name: str, mode: str, live_status: dict | None) -> DashboardContext:
    context = DashboardContext(
        mode=mode,
        page_name=page_name,
        filters=DashboardFilters(),
        connection_info=live_status,
    )
    enabled = FILTERS_BY_PAGE.get(page_name)
    if not enabled:
        return context

    context.categories = context.dataset("categories")
    context.products = context.dataset("products")
    if page_name == "Inventory Intelligence":
        period_data = context.dataset("inventory")
        date_column = "observation_date"
    elif enabled.get("date") or enabled.get("month") or enabled.get("quarter"):
        period_data = context.dataset("sales")
        date_column = "order_date"
    else:
        period_data = pd.DataFrame()
        date_column = "order_date"

    context.filters = render_sidebar_filters(
        page_name,
        context.categories,
        context.products,
        period_data,
        date_column,
    )
    return context


def main() -> None:
    st.set_page_config(
        page_title="Hospitality Demand Analysis",
        page_icon="🏨",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.sidebar.title("HospitalityIQ")
    st.sidebar.caption("Synthetic demand & inventory analytics")
    mode = st.sidebar.radio(
        "Data source",
        options=[OFFLINE_MODE, LIVE_MODE],
        index=0,
        key="dashboard_data_mode",
        help=(
            "Live mode connects read-only to hospitality_demand. "
            "Offline mode uses saved synthetic CSVs and PostgreSQL result exports."
        ),
    )
    page_name = st.sidebar.radio(
        "Navigate",
        options=list(PAGE_RENDERERS),
        key="dashboard_page",
    )
    st.sidebar.divider()
    st.sidebar.caption(
        "All records and business findings shown here are synthetic."
    )
    if mode == OFFLINE_MODE:
        st.sidebar.info(
            "Offline demonstration mode is active. SQL Explorer displays saved "
            "PostgreSQL outputs and does not execute SQL."
        )

    live_status = None
    if mode == LIVE_MODE:
        try:
            live_status = _live_status()
        except (ConfigurationError, SQLAlchemyError, RuntimeError) as error:
            _show_connection_error(error)
        st.sidebar.success(
            f"Connected read-only to {live_status['database_name']} "
            f"({live_status['server_version'].split()[1]})"
        )

    try:
        context = _prepare_context(page_name, mode, live_status)
        PAGE_RENDERERS[page_name](context)
    except (ConfigurationError, SQLAlchemyError) as error:
        _show_connection_error(error)
    except (FileNotFoundError, KeyError, ValueError, RuntimeError) as error:
        st.error(f"Could not load this page: {error}")
        st.stop()


if __name__ == "__main__":
    main()

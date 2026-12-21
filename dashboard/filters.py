"""Shared filter state and Streamlit sidebar controls."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd
import streamlit as st


@dataclass(frozen=True)
class DashboardFilters:
    start_date: date | None = None
    end_date: date | None = None
    month_numbers: tuple[int, ...] = ()
    quarter_numbers: tuple[int, ...] = ()
    category_names: tuple[str, ...] = ()
    product_ids: tuple[int, ...] = ()
    abc_classes: tuple[str, ...] = ()
    movement_statuses: tuple[str, ...] = ()
    order_statuses: tuple[str, ...] | None = None


FILTER_KEYS = (
    "filter_date_range",
    "filter_months",
    "filter_quarters",
    "filter_categories",
    "filter_products",
    "filter_abc_classes",
    "filter_movement",
    "filter_order_status",
)
PERSISTED_FILTER_KEYS = {key: f"saved_{key}" for key in FILTER_KEYS}

FILTERS_BY_PAGE = {
    "Executive Overview": {
        "date": True,
        "month": True,
        "quarter": True,
        "category": True,
        "product": True,
        "abc": True,
        "movement": True,
        "status": True,
    },
    "ABC Classification": {
        "category": True,
        "product": True,
        "abc": True,
    },
    "Product Movement": {
        "category": True,
        "product": True,
        "movement": True,
    },
    "Inventory Intelligence": {
        "date": True,
        "month": True,
        "quarter": True,
        "category": True,
        "product": True,
        "abc": True,
        "movement": True,
    },
    "Demand Trends": {
        "date": True,
        "month": True,
        "quarter": True,
        "category": True,
        "product": True,
        "status": True,
    },
}


def _option_values(frame: pd.DataFrame, column: str) -> list[str]:
    if column not in frame.columns:
        return []
    return sorted(frame[column].dropna().astype(str).unique().tolist())


def _available_dates(frame: pd.DataFrame, date_column: str) -> tuple[date, date]:
    if date_column not in frame:
        raise ValueError(f"Date filter column '{date_column}' is missing.")
    dates = pd.to_datetime(frame[date_column], errors="coerce").dropna()
    if dates.empty:
        raise ValueError("No dates are available in the selected data source.")
    return dates.min().date(), dates.max().date()


def reset_filter_state() -> None:
    for key in FILTER_KEYS:
        st.session_state.pop(key, None)
        st.session_state.pop(PERSISTED_FILTER_KEYS[key], None)


def _persist_filter(widget_key: str) -> None:
    st.session_state[PERSISTED_FILTER_KEYS[widget_key]] = st.session_state[
        widget_key
    ]


def render_sidebar_filters(
    page_name: str,
    categories: pd.DataFrame,
    products: pd.DataFrame,
    period_data: pd.DataFrame,
    period_date_column: str = "order_date",
) -> DashboardFilters:
    enabled = FILTERS_BY_PAGE.get(page_name)
    if not enabled:
        return DashboardFilters()

    st.sidebar.divider()
    st.sidebar.subheader("Filters")
    if st.sidebar.button("Reset filters", key="reset_all_filters"):
        reset_filter_state()
        st.rerun()

    start_date: date | None = None
    end_date: date | None = None
    month_numbers: tuple[int, ...] = ()
    quarter_numbers: tuple[int, ...] = ()
    if enabled.get("date") or enabled.get("month") or enabled.get("quarter"):
        minimum, maximum = _available_dates(period_data, period_date_column)
        if enabled.get("date"):
            selected = st.sidebar.date_input(
                "Date range",
                value=st.session_state.get(
                    PERSISTED_FILTER_KEYS["filter_date_range"],
                    (minimum, maximum),
                ),
                min_value=minimum,
                max_value=maximum,
                key="filter_date_range",
                on_change=_persist_filter,
                args=("filter_date_range",),
            )
            if isinstance(selected, (tuple, list)):
                if len(selected) == 2:
                    start_date, end_date = selected
                elif len(selected) == 1:
                    start_date = end_date = selected[0]
            elif isinstance(selected, date):
                start_date = end_date = selected

        if enabled.get("month"):
            month_labels = {
                1: "Jan",
                2: "Feb",
                3: "Mar",
                4: "Apr",
                5: "May",
                6: "Jun",
                7: "Jul",
                8: "Aug",
                9: "Sep",
                10: "Oct",
                11: "Nov",
                12: "Dec",
            }
            chosen_months = st.sidebar.multiselect(
                "Month",
                options=list(month_labels.values()),
                default=st.session_state.get(
                    PERSISTED_FILTER_KEYS["filter_months"],
                    [],
                ),
                key="filter_months",
                on_change=_persist_filter,
                args=("filter_months",),
            )
            month_numbers = tuple(
                month
                for month, label in month_labels.items()
                if label in chosen_months
            )

        if enabled.get("quarter"):
            quarter_labels = {1: "Q1", 2: "Q2", 3: "Q3", 4: "Q4"}
            chosen_quarters = st.sidebar.multiselect(
                "Quarter",
                options=list(quarter_labels.values()),
                default=st.session_state.get(
                    PERSISTED_FILTER_KEYS["filter_quarters"],
                    [],
                ),
                key="filter_quarters",
                on_change=_persist_filter,
                args=("filter_quarters",),
            )
            quarter_numbers = tuple(
                quarter
                for quarter, label in quarter_labels.items()
                if label in chosen_quarters
            )

    category_names: tuple[str, ...] = ()
    if enabled.get("category"):
        category_options = _option_values(categories, "category_name")
        category_names = tuple(
            st.sidebar.multiselect(
                "Product category",
                options=category_options,
                default=st.session_state.get(
                    PERSISTED_FILTER_KEYS["filter_categories"],
                    [],
                ),
                key="filter_categories",
                on_change=_persist_filter,
                args=("filter_categories",),
            )
        )

    selected_products: tuple[int, ...] = ()
    if enabled.get("product"):
        product_names = products[["product_id", "product_name"]].drop_duplicates()
        product_names = product_names.sort_values("product_name")
        labels: dict[str, int] = {}
        for row in product_names.itertuples(index=False):
            labels[f"{row.product_name} · {int(row.product_id)}"] = int(row.product_id)
        chosen = st.sidebar.multiselect(
            "Product name",
            options=list(labels),
            default=st.session_state.get(
                PERSISTED_FILTER_KEYS["filter_products"],
                [],
            ),
            key="filter_products",
            on_change=_persist_filter,
            args=("filter_products",),
        )
        selected_products = tuple(labels[label] for label in chosen)

    abc_classes: tuple[str, ...] = ()
    if enabled.get("abc"):
        abc_classes = tuple(
            st.sidebar.multiselect(
                "ABC classification",
                options=["A", "B", "C"],
                default=st.session_state.get(
                    PERSISTED_FILTER_KEYS["filter_abc_classes"],
                    [],
                ),
                key="filter_abc_classes",
                on_change=_persist_filter,
                args=("filter_abc_classes",),
            )
        )

    movement_statuses: tuple[str, ...] = ()
    if enabled.get("movement"):
        movement_statuses = tuple(
            st.sidebar.multiselect(
                "Product movement",
                options=["slow-moving", "regular", "non-moving"],
                default=st.session_state.get(
                    PERSISTED_FILTER_KEYS["filter_movement"],
                    [],
                ),
                key="filter_movement",
                on_change=_persist_filter,
                args=("filter_movement",),
            )
        )

    order_statuses: tuple[str, ...] | None = None
    if enabled.get("status"):
        order_statuses = tuple(
            st.sidebar.multiselect(
                "Order status",
                options=["completed", "cancelled"],
                default=st.session_state.get(
                    PERSISTED_FILTER_KEYS["filter_order_status"],
                    ["completed", "cancelled"],
                ),
                key="filter_order_status",
                on_change=_persist_filter,
                args=("filter_order_status",),
            )
        )

    return DashboardFilters(
        start_date=start_date,
        end_date=end_date,
        month_numbers=month_numbers,
        quarter_numbers=quarter_numbers,
        category_names=category_names,
        product_ids=selected_products,
        abc_classes=abc_classes,
        movement_statuses=movement_statuses,
        order_statuses=order_statuses if enabled.get("status") else None,
    )


def selected_period_label(filters: DashboardFilters) -> str:
    if filters.start_date is None or filters.end_date is None:
        return "all available dates"
    if filters.start_date == filters.end_date:
        return filters.start_date.strftime("%d %b %Y")
    return f"{filters.start_date:%d %b %Y} – {filters.end_date:%d %b %Y}"



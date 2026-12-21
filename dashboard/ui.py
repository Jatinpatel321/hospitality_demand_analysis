"""Shared Streamlit components and chart styling."""

from __future__ import annotations

from io import BytesIO
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.context import DashboardContext
from dashboard.filters import selected_period_label


PALETTE = {
    "navy": "#15324B",
    "teal": "#168C88",
    "gold": "#D6A94D",
    "coral": "#CF6B5A",
    "blue": "#4D83B5",
    "purple": "#7A6FA8",
    "muted": "#667784",
    "background": "#F4F7F9",
}

CHART_TEMPLATE = "plotly_white"


def page_header(
    context: DashboardContext,
    title: str,
    subtitle: str,
) -> None:
    st.title(title)
    st.caption(subtitle)
    mode_label = (
        "Live · PostgreSQL"
        if context.mode == "Live PostgreSQL"
        else "Offline · saved synthetic data"
    )
    st.caption(
        f"Source: {mode_label}  |  Period: "
        f"{selected_period_label(context.filters)}  |  Synthetic dataset"
    )


def metric_row(items: list[tuple[str, Any, str | None]], columns: int = 4) -> None:
    layout = st.columns(columns)
    for index, (label, value, help_text) in enumerate(items):
        layout[index % columns].metric(label, value, help=help_text)


def money(value: Any, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "—"
    number = float(value)
    if abs(number) >= 1_000_000:
        return f"${number / 1_000_000:,.2f}M"
    if abs(number) >= 10_000:
        return f"${number / 1_000:,.1f}K"
    return f"${number:,.{decimals}f}"


def percent(value: Any, decimals: int = 2) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{float(value):.{decimals}%}"


def dataframe_table(
    frame: pd.DataFrame,
    *,
    height: int = 420,
    hide_index: bool = True,
    column_config: dict[str, Any] | None = None,
) -> None:
    st.dataframe(
        frame,
        width="stretch",
        height=height,
        hide_index=hide_index,
        column_config=column_config,
    )


def csv_download(frame: pd.DataFrame, filename: str, label: str = "Download CSV") -> None:
    content = frame.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label,
        data=content,
        file_name=f"{filename}.csv",
        mime="text/csv",
        width="stretch",
    )


def excel_download(
    sheets: dict[str, pd.DataFrame],
    filename: str,
    label: str = "Download Excel",
) -> None:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for sheet_name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=sheet_name[:31], index=False)
    st.download_button(
        label,
        data=buffer.getvalue(),
        file_name=f"{filename}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )


def download_row(title: str, frame: pd.DataFrame, filename: str) -> None:
    st.subheader(title)
    csv_col, excel_col = st.columns(2)
    with csv_col:
        csv_download(frame, filename)
    with excel_col:
        excel_download({"Data": frame}, filename)


def styled_plot(figure: go.Figure, height: int = 390) -> go.Figure:
    figure.update_layout(
        template=CHART_TEMPLATE,
        height=height,
        margin={"l": 12, "r": 12, "t": 42, "b": 12},
        legend_title_text="",
        font={"family": "Arial, sans-serif", "color": PALETTE["navy"]},
    )
    return figure


def line_chart(
    frame: pd.DataFrame,
    x: str,
    y: str,
    *,
    color: str | None = None,
    title: str = "",
    y_label: str | None = None,
    percent_axis: bool = False,
) -> go.Figure:
    figure = px.line(
        frame,
        x=x,
        y=y,
        color=color,
        markers=True,
        title=title,
        color_discrete_sequence=[
            PALETTE["teal"],
            PALETTE["gold"],
            PALETTE["blue"],
            PALETTE["coral"],
            PALETTE["purple"],
            PALETTE["navy"],
        ],
        labels={y: y_label or y.replace("_", " ").title()},
    )
    if percent_axis:
        figure.update_yaxes(ticksuffix="%")
    return styled_plot(figure)


def bar_chart(
    frame: pd.DataFrame,
    x: str,
    y: str,
    *,
    color: str | None = None,
    title: str = "",
    horizontal: bool = False,
    y_label: str | None = None,
) -> go.Figure:
    figure = px.bar(
        frame,
        x=y if horizontal else x,
        y=x if horizontal else y,
        color=color,
        orientation="h" if horizontal else "v",
        title=title,
        color_discrete_sequence=[
            PALETTE["teal"],
            PALETTE["gold"],
            PALETTE["blue"],
            PALETTE["coral"],
            PALETTE["purple"],
        ],
        labels={y: y_label or y.replace("_", " ").title()},
    )
    if horizontal:
        figure.update_yaxes(categoryorder="total ascending")
    return styled_plot(figure)


def scatter_chart(
    frame: pd.DataFrame,
    x: str,
    y: str,
    *,
    color: str | None = None,
    size: str | None = None,
    hover_name: str | None = None,
    title: str = "",
) -> go.Figure:
    figure = px.scatter(
        frame,
        x=x,
        y=y,
        color=color,
        size=size,
        hover_name=hover_name,
        title=title,
        color_discrete_sequence=[
            PALETTE["teal"],
            PALETTE["gold"],
            PALETTE["blue"],
            PALETTE["coral"],
            PALETTE["purple"],
        ],
    )
    return styled_plot(figure)


def empty_state(message: str) -> None:
    st.info(message)


def source_warning(context: DashboardContext) -> None:
    if context.mode == "Offline demonstration":
        st.info(
            "Offline demonstration mode uses checked-in synthetic CSVs and "
            "saved PostgreSQL analysis exports. It does not execute queries "
            "against a database."
        )



"""Data quality page."""

from __future__ import annotations

import streamlit as st

from dashboard.context import DashboardContext
from dashboard.data_quality import run_quality_checks
from dashboard.ui import csv_download, dataframe_table, excel_download, metric_row, page_header


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "Data Quality",
        "Run row-count, key, referential-integrity, synthetic-label, and sales-to-inventory checks.",
    )
    st.warning(
        "All source data are synthetic. These checks validate the dashboard "
        "inputs and their expected data contract; they do not prove that the "
        "model represents real hotel operations."
    )
    if st.button("Run quality checks", type="primary"):
        st.session_state["quality_report"] = run_quality_checks(context)

    report = st.session_state.get("quality_report")
    if report is None:
        report = run_quality_checks(context)
        st.session_state["quality_report"] = report

    passed = int(report["status"].eq("PASS").sum())
    failed = int(report["status"].eq("FAIL").sum())
    metric_row(
        [
            ("Checks passed", f"{passed:,}"),
            ("Checks failed", f"{failed:,}"),
            ("Source mode", context.mode),
        ],
        columns=3,
    )
    if failed:
        st.error("One or more data-quality checks failed. Review the details below.")
    else:
        st.success("All implemented data-quality checks passed for the selected source.")
    dataframe_table(report, height=500)
    csv_col, excel_col = st.columns(2)
    with csv_col:
        csv_download(report, "dashboard_data_quality_checks")
    with excel_col:
        excel_download({"Quality checks": report}, "dashboard_data_quality_checks")

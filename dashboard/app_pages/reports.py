"""Project documents, SQL scripts, and verified output downloads."""

from __future__ import annotations

import streamlit as st

from dashboard.config import PROJECT_ROOT
from dashboard.context import DashboardContext
from dashboard.data_service import RESULT_FILES, RAW_FILES
from dashboard.query_catalog import QUERY_CATALOG
from dashboard.ui import page_header


DOCUMENTS = {
    "Project README": "README.md",
    "Progress report": "PROGRESS.md",
    "ER diagram": "docs/ER_DIAGRAM.md",
    "Data dictionary": "docs/DATA_DICTIONARY.md",
    "Dataset quality report": "reports/DATA_QUALITY_REPORT.md",
    "Query-results report": "reports/QUERY_RESULTS_REPORT.md",
    "Final project report": "reports/FINAL_PROJECT_REPORT.md",
    "Final testing report": "reports/FINAL_TESTING_REPORT.md",
    "Streamlit user guide": "dashboard/documentation/USER_GUIDE.md",
    "Dashboard architecture": "dashboard/documentation/ARCHITECTURE.md",
    "File migration audit": "dashboard/documentation/FILE_MIGRATION_AUDIT.md",
}


def _download_file(label: str, relative_path: str) -> None:
    path = PROJECT_ROOT / relative_path
    if not path.is_file():
        st.warning(f"{label} is not available in this workspace.")
        return
    content = path.read_bytes()
    st.download_button(
        f"Download {label}",
        data=content,
        file_name=path.name,
        mime="text/markdown" if path.suffix.lower() == ".md" else "application/octet-stream",
        key=f"download_doc_{relative_path}",
    )


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "Reports & Downloads",
        "Download the project documentation, generated datasets, SQL analyses, and actual saved query outputs.",
    )
    st.caption(
        "Saved analysis exports are actual outputs from the verified PostgreSQL "
        "execution. In Offline demonstration mode, these are read locally and "
        "not recomputed."
    )
    st.subheader("Project documentation")
    for label, path in DOCUMENTS.items():
        _download_file(label, path)

    st.subheader("Synthetic raw datasets")
    for dataset_name, filename in RAW_FILES.items():
        _download_file(dataset_name.replace("_", " ").title(), f"data/raw/{filename}")

    st.subheader("Actual analysis outputs")
    for result_key, filename in RESULT_FILES.items():
        _download_file(result_key.replace("_", " ").title(), f"reports/results/{filename}")

    st.subheader("SQL analysis scripts")
    for query_id in QUERY_CATALOG:
        _download_file(
            query_id.replace("_", " ").title(),
            f"sql/analysis/{query_id}.sql",
        )

    st.subheader("Dashboard SQL views and checks")
    for filename in ("dashboard_views.sql", "dashboard_validation.sql"):
        _download_file(
            filename.replace("_", " ").replace(".sql", "").title(),
            f"dashboard/sql/{filename}",
        )

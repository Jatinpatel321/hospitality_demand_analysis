"""Fixed-catalog, read-only SQL explorer."""

from __future__ import annotations

import streamlit as st

from dashboard.context import DashboardContext
from dashboard.query_catalog import (
    QUERY_CATALOG,
    get_query_source,
    run_approved_query,
)
from dashboard.ui import (
    dataframe_table,
    download_row,
    page_header,
    source_warning,
)


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "SQL Explorer",
        "Inspect and run only the project's approved analytical SQL; arbitrary SQL input is disabled.",
    )
    source_warning(context)
    query_id = st.selectbox(
        "Approved analysis",
        options=list(QUERY_CATALOG),
        format_func=lambda key: QUERY_CATALOG[key]["title"],
        key="selected_approved_query",
    )
    spec = QUERY_CATALOG[query_id]
    st.markdown(f"**Business question:** {spec['question']}")
    st.markdown(f"**SQL logic:** {spec['explanation']}")
    st.markdown(f"**SQL concepts:** {', '.join(spec['concepts'])}")
    st.markdown(f"**Interpretation:** {spec['interpretation']}")
    with st.expander("View approved SQL source"):
        st.code(get_query_source(query_id), language="sql")

    if st.button(
        "Load saved result" if context.mode == "Offline demonstration" else "Execute approved SQL",
        type="primary",
    ):
        output = run_approved_query(query_id, context.mode)
        st.session_state["approved_query_output"] = {
            "query_id": query_id,
            "mode": context.mode,
            **output,
        }

    output = st.session_state.get("approved_query_output")
    if output is None or output.get("query_id") != query_id or output.get("mode") != context.mode:
        st.info("Select the approved analysis and use the button to load its result.")
        return

    if output["executed"]:
        duration = output["duration_seconds"]
        st.success(f"Query executed in PostgreSQL in {duration:.3f} seconds.")
    else:
        st.info(
            "This is a saved result export produced by the earlier verified "
            "PostgreSQL run. Offline mode did not execute SQL."
        )
    if output["text_output"] is not None:
        st.code(output["text_output"], language="text")
    for index, frame in enumerate(output["frames"], start=1):
        if frame is None:
            continue
        st.subheader(
            "Result"
            if len(output["frames"]) == 1
            else f"Result set {index}"
        )
        dataframe_table(frame)
        download_row(
            "Export this result set",
            frame,
            f"{query_id}_result_{index}",
        )

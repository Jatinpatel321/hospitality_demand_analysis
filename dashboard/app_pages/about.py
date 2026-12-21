"""About page and schema guide."""

from __future__ import annotations

import streamlit as st

from dashboard.config import EXPECTED_DATABASE, PROJECT_SCHEMA, PROJECT_ROOT
from dashboard.context import DashboardContext
from dashboard.ui import page_header


ER_GRAPH = """
digraph HospitalityAnalytics {
  graph [rankdir=LR, bgcolor="transparent", pad="0.25", nodesep="0.45", ranksep="0.8"];
  node [shape=plain, fontname="Arial"];
  edge [fontname="Arial", fontsize=10, color="#667784", arrowsize=0.8];
  categories [label=<
    <TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="7">
      <TR><TD BGCOLOR="#15324B"><FONT COLOR="white"><B>categories</B></FONT></TD></TR>
      <TR><TD ALIGN="LEFT"><B>PK</B> category_id</TD></TR>
      <TR><TD ALIGN="LEFT">category_name</TD></TR>
      <TR><TD ALIGN="LEFT">description</TD></TR>
      <TR><TD ALIGN="LEFT">is_synthetic</TD></TR>
    </TABLE>
  >];
  products [label=<
    <TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="7">
      <TR><TD BGCOLOR="#15324B"><FONT COLOR="white"><B>products</B></FONT></TD></TR>
      <TR><TD ALIGN="LEFT"><B>PK</B> product_id</TD></TR>
      <TR><TD ALIGN="LEFT"><B>FK</B> category_id</TD></TR>
      <TR><TD ALIGN="LEFT">sku, product_name, unit_cost, unit_price</TD></TR>
      <TR><TD ALIGN="LEFT">is_slow_moving, is_synthetic</TD></TR>
    </TABLE>
  >];
  customers [label=<
    <TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="7">
      <TR><TD BGCOLOR="#15324B"><FONT COLOR="white"><B>customers</B></FONT></TD></TR>
      <TR><TD ALIGN="LEFT"><B>PK</B> customer_id</TD></TR>
      <TR><TD ALIGN="LEFT">first_name, last_name, email</TD></TR>
      <TR><TD ALIGN="LEFT">guest_segment</TD></TR>
      <TR><TD ALIGN="LEFT">loyalty_tier, signup_date</TD></TR>
      <TR><TD ALIGN="LEFT">is_synthetic</TD></TR>
    </TABLE>
  >];
  orders [label=<
    <TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="7">
      <TR><TD BGCOLOR="#15324B"><FONT COLOR="white"><B>orders</B></FONT></TD></TR>
      <TR><TD ALIGN="LEFT"><B>PK</B> order_id</TD></TR>
      <TR><TD ALIGN="LEFT"><B>FK</B> customer_id</TD></TR>
      <TR><TD ALIGN="LEFT">order_date, order_channel, order_status</TD></TR>
      <TR><TD ALIGN="LEFT">is_synthetic</TD></TR>
    </TABLE>
  >];
  order_details [label=<
    <TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="7">
      <TR><TD BGCOLOR="#15324B"><FONT COLOR="white"><B>order_details</B></FONT></TD></TR>
      <TR><TD ALIGN="LEFT"><B>PK</B> order_detail_id</TD></TR>
      <TR><TD ALIGN="LEFT"><B>FK</B> order_id, product_id</TD></TR>
      <TR><TD ALIGN="LEFT">quantity, unit_price, discount_pct, line_total</TD></TR>
      <TR><TD ALIGN="LEFT">UNIQUE (order_id, product_id)</TD></TR>
    </TABLE>
  >];
  inventory [label=<
    <TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="7">
      <TR><TD BGCOLOR="#15324B"><FONT COLOR="white"><B>inventory</B></FONT></TD></TR>
      <TR><TD ALIGN="LEFT"><B>PK</B> inventory_id</TD></TR>
      <TR><TD ALIGN="LEFT"><B>FK</B> product_id</TD></TR>
      <TR><TD ALIGN="LEFT">observation_date, opening_stock, receipts</TD></TR>
      <TR><TD ALIGN="LEFT">units_sold, unmet_demand_units, closing_stock</TD></TR>
      <TR><TD ALIGN="LEFT">stockout_flag, is_synthetic</TD></TR>
      <TR><TD ALIGN="LEFT">UNIQUE (product_id, observation_date)</TD></TR>
    </TABLE>
  >];
  categories -> products [label="1 to many"];
  products -> order_details [label="1 to many"];
  customers -> orders [label="1 to many"];
  orders -> order_details [label="1 to many"];
  products -> inventory [label="1 to many"];
}
"""


def render(context: DashboardContext) -> None:
    page_header(
        context,
        "About & Data Guide",
        "Project provenance, database scope, schema relationships, definitions, and limitations.",
    )
    st.info(
        "All datasets and findings in this project are synthetic. They are "
        "for analytics demonstration only and do not describe a real hotel or its guests."
    )
    st.markdown(
        f"**Primary database:** `{EXPECTED_DATABASE}`  \n"
        f"**Project schema:** `{PROJECT_SCHEMA}`  \n"
        "**Observation period:** 1 January–31 December 2025  \n"
        "**Generator seed:** `20251226`"
    )

    st.subheader("Entity relationship diagram")
    st.graphviz_chart(ER_GRAPH, width="stretch")
    diagram = PROJECT_ROOT / "docs" / "ER_DIAGRAM.md"
    if diagram.is_file():
        with st.expander("View the maintained ER diagram document"):
            st.markdown(diagram.read_text(encoding="utf-8"))

    st.subheader("Analytical definitions")
    st.markdown(
        "- **ABC:** annual completed net-revenue contribution with cumulative boundaries at 80% and 95%; a boundary-crossing product remains in the class it entered.\n"
        "- **Slow-moving:** category-relative bottom quartile of positive completed unit sales; zero-sales products are non-moving.\n"
        "- **Stock-out frequency:** flagged product-days divided by all observed product-days; zero closing stock is reported separately.\n"
        "- **Estimated fill rate:** fulfilled units / (fulfilled units + synthetic unmet-demand units).\n"
        "- **Cohort:** first completed-order month observed in 2025; retention is monthly activity over a fixed original cohort denominator."
    )

    st.subheader("Source modes")
    st.markdown(
        "- **Live PostgreSQL:** read-only access to the existing `hospitality_demand` database and `hospitality_analytics` schema.\n"
        "- **Offline demonstration:** checked-in synthetic CSVs and saved outputs from earlier PostgreSQL runs; no database execution.\n"
        "- Choosing one mode never silently switches to the other."
    )
    st.subheader("Known limitations")
    st.markdown(
        "- One synthetic calendar year cannot support real-world forecasting or multi-year seasonality claims.\n"
        "- Inventory stock-outs, unmet demand, and fill rates are simulated metrics.\n"
        "- Category-relative product movement is a review heuristic, not a procurement or delisting rule.\n"
        "- Customer activity has no pre-2025 transaction history, so cohorts are first-observed, not lifetime-first.\n"
        "- Power BI assets are preserved in the archive and are not part of this active Streamlit application."
    )

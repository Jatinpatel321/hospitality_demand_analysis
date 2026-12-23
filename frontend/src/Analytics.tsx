import React, { useState, useEffect } from "react";
import { animate } from "framer-motion";
import {
  Banknote,
  ShoppingBag,
  Boxes,
  PackageCheck,
  Lightbulb,
} from "lucide-react";
import { Chart, Heat } from "./charts";
import { Table, fmt, label, Row } from "./common";
function Value({ k, v }: { k: string; v: any }) {
  const [n, set] = useState(v);
  useEffect(() => {
    if (typeof v !== "number") {
      set(v);
      return;
    }
    const a = animate(0, v, { duration: 0.45, onUpdate: set });
    return () => a.stop();
  }, [v]);
  const ratio = [
    "inventory_fill_rate",
    "repeat_purchase_rate",
    "stockout_frequency",
    "cancellation_rate",
  ].includes(k);
  return (
    <strong title={ratio && v != null ? (100 * v).toFixed(4) + "%" : fmt(v, k)}>
      {n == null
        ? "—"
        : ratio || k.includes("%")
          ? (n * (ratio ? 100 : 1)).toFixed(2) + "%"
          : typeof n === "number" &&
              Number.isInteger(v) &&
              !k.includes("revenue")
            ? fmt(Math.round(n))
            : fmt(n, k)}
    </strong>
  );
}
export default function Analytics({
  page,
  d,
  select,
}: {
  page: string;
  d: Row;
  select: (v: string) => void;
}) {
  const [unit, set] = useState("units");
  const { k, monthly: m, categories: c, table: t } = d;
  function chart(
    title: string,
    data: Row[],
    x: string,
    y: string,
    type = "bar",
    drill = false,
  ) {
    return (
      <Chart
        {...{ title, data, x, y, type }}
        onSelect={drill ? select : undefined}
      />
    );
  }
  const split = (col: string) =>
    Object.keys(c[0] || {})
      .filter((x) => x !== col)
      .join(",");
  const entries = Object.entries(k);
  const overview = page === "overview";
  const cards = (start: number, end: number) => (
    <div className="metrics">
      {entries.slice(start, end).map(([key, val], i) => {
        const Icon = [Banknote, ShoppingBag, Boxes, PackageCheck][i % 4];
        return (
          <section key={key}>
            <div className="row">
              <span>
                {label(
                  (
                    {
                      total_revenue: "Net revenue",
                      completed_customers: "Completed purchasers",
                      observed_inventory_days: "Inventory observations",
                    } as Row
                  )[key] || key,
                )}
              </span>
              <em>
                <Icon />
              </em>
            </div>
            <Value k={key} v={val} />
          </section>
        );
      })}
    </div>
  );
  const insight: Row = {
    overview: c?.length
      ? c[0].category_name +
        " led completed sales at " +
        fmt(c[0].revenue, "revenue") +
        ". " +
        t[0]?.product_name +
        " was the top product by revenue."
      : "No completed sales in this selection.",
    abc: "Annual ABC classes include the product crossing each 80% and 95% boundary. Shares use the full catalog.",
    movement:
      "Review order cadence and safety stock for the lowest unit quartile in each category. Check seasonality before changing the assortment.",
    inventory:
      "Events capture unmet demand during the day. Zero closing stock is tracked separately. Fill rate uses total fulfilled units divided by total estimated demand.",
    demand:
      "Monthly changes compare adjacent full months. One synthetic year shows seasonal variation only and cannot validate a forecast.",
    retention:
      "Cohorts start at the first completed purchase observed in 2025. Dashes mark unobservable months. The curve weights eligible cohorts by size.",
  };
  return (
    <>
      {cards(0, overview ? 4 : entries.length)}
      {overview && (
        <div className="grid2 lead">
          {chart("Monthly net revenue", m, "month", "revenue", "area")}
          {chart(
            "Order status",
            [...d.status].reverse(),
            "order_status",
            "orders",
            "pie",
          )}
        </div>
      )}
      <div className="note">
        <Lightbulb />
        {insight[page]}
      </div>
      {page === "demand" && (
        <div className="row">
          {["units", "revenue"].map((v) => (
            <button
              key={v}
              className={v === unit ? "primary" : ""}
              onClick={() => set(v)}
            >
              {label(v)}
            </button>
          ))}
        </div>
      )}
      <div className="grid2">
        {overview && (
          <>
            {chart(
              "Revenue by category",
              c,
              "category_name",
              "revenue",
              "horizontal",
              true,
            )}
            {chart(
              "Top 10 products by revenue",
              t.slice(0, 10),
              "product_name",
              "revenue",
              "horizontal",
            )}
            {chart("Completed orders", m, "month", "orders", "line")}
            {chart("Monthly units sold", m, "month", "units")}
            {chart("Quarterly revenue", d.quarterly, "quarter", "revenue")}
            <Table title="Monthly performance" data={m} />
          </>
        )}
        {page === "abc" && (
          <>
            {chart(
              "Pareto · annual revenue and cumulative %",
              t,
              "annual_revenue_rank",
              "annual_completed_revenue,annual_cumulative_revenue_pct",
              "pareto",
            )}
            {chart("Classification", d.groups, "abc_class", "products", "pie")}
            {chart("Revenue by class", d.groups, "abc_class", "revenue")}
            {chart(
              "Product count by category",
              c,
              "category_name",
              split("category_name"),
            )}
          </>
        )}
        {page === "movement" && (
          <>
            {chart(
              "Movement distribution",
              d.groups,
              "movement_status",
              "products",
              "pie",
            )}
            {chart(
              "Lowest unit sales",
              t.slice(0, 8),
              "product_name",
              "completed_units_sold",
              "horizontal",
            )}
            {chart(
              "Movement by category",
              c,
              "category_name",
              split("category_name"),
            )}
            {chart(
              "Units sold × annual revenue",
              t,
              "completed_units_sold",
              "annual_completed_revenue",
              "scatter",
            )}
          </>
        )}
        {page === "inventory" && (
          <>
            {chart(
              "Stock-out frequency (%)",
              m,
              "month",
              "frequency_pct",
              "line",
            )}
            {chart(
              "Availability and fill rate (%)",
              m,
              "month",
              "availability_pct,fill_pct",
              "line",
            )}
            {chart(
              "Most affected products (%)",
              t.slice(0, 10),
              "product_name",
              "frequency_pct",
              "horizontal",
            )}
            {chart(
              "Stock-out frequency by category (%)",
              c,
              "category_name",
              "frequency_pct",
              "horizontal",
              true,
            )}
            <Heat
              title="Stock-out events by product and month"
              data={d.heat}
              x="month"
              y="product_name"
              v="events"
            />
          </>
        )}
        {page === "demand" && (
          <>
            {chart("Monthly units", m, "month", "units", "line")}
            {chart("Monthly revenue", m, "month", "revenue", "area")}
            {chart(
              "Category " + unit,
              c,
              "category_name",
              unit,
              "horizontal",
              true,
            )}
            {chart(
              "Monthly " + unit + " growth (%)",
              m,
              "month",
              unit + "_growth_pct",
            )}
            {chart("Quarterly " + unit, d.quarterly, "quarter", unit)}
            <Heat
              title={"Seasonal " + unit}
              data={t}
              x="month"
              y="category_name"
              v={unit}
            />
          </>
        )}
        {page === "retention" && (
          <>
            <Heat
              title="Retention (%) · months since acquisition"
              data={t}
              x="cohort_age_month"
              y="cohort_month"
              v="retention_pct"
            />
            {chart(
              "Weighted retention (%)",
              d.curve,
              "cohort_age_month",
              "eligible_cohorts_weighted_retention_pct",
              "line",
            )}
            {chart("Active customers", d.mix, "month", "New,Returning")}
            {chart("Purchase frequency", d.frequency, "orders", "customers")}
            {chart("Cohort size", d.sizes, "cohort_month", "cohort_size")}
            {chart(
              "Revenue by guest segment",
              d.segments,
              "guest_segment",
              "revenue",
            )}
          </>
        )}
      </div>
      {overview && cards(4, 12)}
      <Table
        data={t}
        title={
          page === "retention"
            ? "Cohort details"
            : page === "demand"
              ? "Category demand"
              : "Product performance"
        }
      />
    </>
  );
}

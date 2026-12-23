import React, { useState } from "react";
import hljs from "highlight.js/lib/core";
import sql from "highlight.js/lib/languages/sql";
import "highlight.js/styles/github-dark.css";
import { useQuery } from "@tanstack/react-query";
import { Download, Play } from "lucide-react";
import { Table, Row, api } from "./common";
hljs.registerLanguage("sql", sql);
const link = (f: string) =>
  "/api/reports/download?file=" + encodeURIComponent(f);
export default function Tools({
  page,
  mode,
  health,
}: {
  page: string;
  mode: string;
  health: Row;
}) {
  const [idx, set] = useState(0),
    [search, find] = useState("");
  const catalog = useQuery({
    queryKey: ["catalog"],
    queryFn: () => api("sql/queries"),
    enabled: page === "sql",
  });
  const item = catalog.data?.[idx];
  const result = useQuery({
    queryKey: [page, mode, idx],
    queryFn: () =>
      page === "sql"
        ? api("sql/execute?query=" + item.id + "&mode=" + mode, true)
        : page === "quality"
          ? api("data-quality/validate?mode=" + mode, true)
          : api("reports"),
    enabled:
      page === "reports" || (page === "sql" && !!item && mode === "offline"),
    retry: false,
  });
  const d = result.data;
  const run = (
    <button
      className="primary"
      disabled={result.isFetching}
      onClick={() => result.refetch()}
    >
      <Play />
      {page === "sql"
        ? mode === "live"
          ? "Run Query"
          : "Load export"
        : "Run Validation"}
    </button>
  );
  return (
    <>
      {(result.error || catalog.error) && (
        <p role="alert">{(result.error || catalog.error)?.message}</p>
      )}
      {page === "quality" && (
        <>
          <section>
            <div className="row">
              <h2>
                {health
                  ? health.database + " / " + health.schema_name
                  : "Source unavailable"}
              </h2>
              {run}
            </div>
            {!d
              ? "Not executed"
              : new Date(d.time).toLocaleString() +
                " · " +
                d.table.filter((r: Row) => r.status === "PASS").length +
                " of " +
                d.table.length +
                " passed"}
          </section>
          {d && <Table data={d.table} title="Validation checks" />}
        </>
      )}
      {item && page === "sql" && (
        <>
          <section>
            <div className="row">
              <select
                aria-label="Analysis"
                value={idx}
                onChange={(e) => set(+e.target.value)}
              >
                {catalog.data.map((r: Row, i: number) => (
                  <option value={i} key={i}>
                    {i + 1}. {r.title}
                  </option>
                ))}
              </select>
              {run}
            </div>
            <h2>{item.question}</h2>
            <p>{item.explanation}</p>
            <div className="row">
              {item.concepts.map((s: string) => (
                <small key={s}>{s}</small>
              ))}
            </div>
            <pre
              className="hljs"
              dangerouslySetInnerHTML={{
                __html: hljs.highlight(item.sql, { language: "sql" }).value,
              }}
            />
            <p>{item.interpretation}</p>
            {d &&
              (d.executed
                ? (1000 * d.duration_seconds).toFixed(1) + " ms"
                : "Verified export")}
          </section>
          {d?.text_output && <pre>{d.text_output}</pre>}
          {d?.frames.map((frame: Row[], i: number) => (
            <Table key={idx + "-" + i} data={frame} />
          ))}
        </>
      )}
      {page === "reports" && (
        <section>
          <input
            placeholder="Search library"
            value={search}
            onChange={(e) => find(e.target.value)}
          />
          {d
            ?.filter((f: string) =>
              f.toLowerCase().includes(search.toLowerCase()),
            )
            .map((f: string) => (
              <a key={f} className="file" href={link(f)}>
                <Download />
                {f}
              </a>
            ))}
        </section>
      )}
      {page === "about" && (
        <>
          <section>
            <h2>Demand Queries – Hospitality</h2>
            <p>
              Jatin Patel · MaMo TechnoLabs · Heritage Hotel Group · Due 26
              December 2026
            </p>
            <p>
              Prioritize products, diagnose lost demand and evaluate repeat
              purchases using synthetic orders and daily inventory from January
              through December 2025.
            </p>
            <div className="row">
              {[
                "Dataset generation",
                "Cleaning",
                "PostgreSQL 18.1",
                "SQL views",
                "FastAPI",
                "React",
                "Business insights",
              ].map((s) => (
                <small key={s}>→ {s}</small>
              ))}
            </div>
            <p>
              React, TypeScript and Recharts consume read-only results from
              SQLAlchemy and Psycopg or local CSV exports through FastAPI. The
              hospitality_analytics schema in hospitality_demand keeps project
              records separate from public samples.
            </p>
          </section>
          <section>
            <h2>Entity relationships</h2>
            <pre>
              Customers 1 ── ∞ Orders 1 ── ∞ Order details{"\n"} ∞{"\n"} │{"\n"}{" "}
              1{"\n"}Categories 1 ────────────────── ∞ Products 1 ── ∞ Inventory
            </pre>
            <a className="file" href={link("docs/ER_DIAGRAM.md")}>
              Download detailed ER diagram
            </a>
            <p>
              ABC uses cumulative revenue with boundary crossing. Movement uses
              within-category sales quartiles. Cohorts start at the first
              completed purchase observed in 2025. Simulated unmet demand and
              one year of observations limit inference about future demand or
              real hotels.
            </p>
          </section>
        </>
      )}
      {(result.isFetching || catalog.isFetching) && (
        <div className="skeleton" />
      )}
    </>
  );
}

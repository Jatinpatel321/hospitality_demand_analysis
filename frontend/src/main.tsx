import React, { useState, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, NavLink, useLocation } from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  Building2,
  LayoutDashboard,
  Layers,
  ArrowLeftRight,
  Boxes,
  ChartNoAxesCombined,
  Users,
  ShieldCheck,
  CodeXml,
  Files,
  Info,
  PanelLeft,
  Moon,
  Sun,
  RefreshCw,
  Printer,
  SlidersHorizontal,
  Database,
  CalendarDays,
} from "lucide-react";
import { api, Row, Exports } from "./common";
import "@fontsource-variable/inter/index.css";
import "./styles.css";
const Analytics = lazy(() => import("./Analytics")),
  Tools = lazy(() => import("./Tools"));
const pages = [
  "overview",
  "abc",
  "movement",
  "inventory",
  "demand",
  "retention",
  "quality",
  "sql",
  "reports",
  "about",
];
const names = [
  "Executive Overview",
  "ABC Classification",
  "Product Movement",
  "Inventory Intelligence",
  "Demand Trends",
  "Customer Retention",
  "Data Quality",
  "SQL Query Explorer",
  "Reports and Exports",
  "About Project",
];
const icons = [
  LayoutDashboard,
  Layers,
  ArrowLeftRight,
  Boxes,
  ChartNoAxesCombined,
  Users,
  ShieldCheck,
  CodeXml,
  Files,
  Info,
];
const client = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 60000, retry: false, refetchOnWindowFocus: false },
  },
});
const defaults = {
  start: "2025-01-01",
  end: "2025-12-31",
  category: "",
  product: "",
  abc: "",
  movement: "",
  status: "",
};
function App() {
  const idx = Math.max(0, pages.indexOf(useLocation().pathname.slice(1))),
    page = pages[idx];
  const [mode, change] = useState(localStorage.mode || "offline"),
    [dark, theme] = useState(localStorage.dark === "true"),
    [mini, toggle] = useState(false),
    [open, show] = useState(false),
    [f, set] = useState<Row>(defaults);
  const dynamic = [0, 3, 4].includes(idx);
  const params = new URLSearchParams({ mode });
  Object.entries(f).forEach(([k, v]) => {
    if (
      v &&
      idx < 5 &&
      (dynamic || !["start", "end"].includes(k)) &&
      (!idx || k !== "status")
    )
      params.set(k, v);
  });
  const health = useQuery({
    queryKey: ["health", mode],
    queryFn: () => api("health?mode=" + mode),
  });
  const products = useQuery({
    queryKey: ["filters", mode],
    queryFn: () => api("filters?mode=" + mode),
    enabled: idx < 5,
  });
  const q = useQuery({
    queryKey: [page, params.toString()],
    queryFn: () => api("dashboard/" + page + "?" + params),
    enabled: idx < 6,
  });
  function period(v: string) {
    if (!v) return;
    const n = +v.slice(1),
      size = v.startsWith("Q") ? 3 : v === "year" ? 12 : 1,
      start = size === 12 ? 0 : (n - 1) * size;
    const date = (m: number, d: number) =>
      new Date(Date.UTC(2025, m, d)).toISOString().slice(0, 10);
    set({ ...f, start: date(start, 1), end: date(start + size, 0) });
  }
  const filters: Row = {
    category: "category_name",
    product: "product_name",
    abc: "abc_class",
    movement: "movement_status",
    status: "order_status",
  };
  return (
    <div className={(mini ? "mini " : "") + (dark ? "dark" : "")}>
      <aside>
        <div className="brand">
          <Building2 />
          <span>
            Hospitality<b>IQ</b>
          </span>
        </div>
        <p>Demand & Inventory Intelligence</p>
        {pages.map((v, i) => {
          const Icon = icons[i];
          return (
            <React.Fragment key={v}>
              {[0, 6].includes(i) && <h3>{i ? "Workspace" : "Analytics"}</h3>}
              <NavLink
                to={"/" + v}
                title={names[i]}
                className={i === idx ? "chosen" : ""}
                onClick={() => {
                  if (innerWidth < 900) toggle(false);
                  window.scrollTo(0, 0);
                }}
              >
                <Icon />
                <span>{names[i]}</span>
              </NavLink>
            </React.Fragment>
          );
        })}
        <footer>
          <Building2 />
          <span>Heritage Hotel Group</span>
        </footer>
      </aside>
      <main>
        <header className="row">
          <button title="Toggle navigation" onClick={() => toggle(!mini)}>
            <PanelLeft />
          </button>
          <span className="crumb">
            {idx < 6 ? "Analytics" : "Workspace"}　/　<b>{names[idx]}</b>
          </span>
          <div className={"source " + (health.error ? "bad" : "")}>
            <Database />
            <select
              aria-label="Data source"
              value={mode}
              onChange={(e) => {
                change(e.target.value);
                localStorage.mode = e.target.value;
              }}
            >
              <option value="offline">Offline demo</option>
              <option value="live">Live PostgreSQL</option>
            </select>
          </div>
          <button title="Refresh" onClick={() => client.invalidateQueries()}>
            <RefreshCw className={q.isFetching ? "animate-spin" : ""} />
          </button>
          <button
            title="Switch theme"
            onClick={() => {
              theme(!dark);
              localStorage.dark = !dark;
            }}
          >
            {dark ? <Sun /> : <Moon />}
          </button>
          <button title="Print" onClick={() => print()}>
            <Printer />
          </button>
        </header>
        <motion.article
          key={page}
          initial={{ opacity: 0, y: 5 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="row heading">
            <div>
              <h1>{names[idx]}</h1>
              <p>
                Synthetic demonstration dataset — not actual hotel performance.
              </p>
            </div>
            {dynamic && (
              <div className="row dates">
                <CalendarDays />
                {["start", "end"].map((k) => (
                  <input
                    key={k}
                    aria-label={k}
                    type="date"
                    min={defaults.start}
                    max={defaults.end}
                    value={f[k]}
                    onChange={(e) => set({ ...f, [k]: e.target.value })}
                  />
                ))}
              </div>
            )}
            {idx < 5 && (
              <button onClick={() => show(!open)}>
                <SlidersHorizontal />
                Filters
                {Object.keys(f).some(
                  (k) => f[k] && (defaults as Row)[k] !== f[k],
                )
                  ? " •"
                  : ""}
              </button>
            )}
            {idx < 6 && <Exports data={q.data?.table} />}
          </div>
          {idx < 5 && open && (
            <section className="row">
              {dynamic && (
                <select
                  value=""
                  aria-label="Period"
                  onChange={(e) => period(e.target.value)}
                >
                  <option value="">Choose period</option>
                  <option value="year">Full year</option>
                  {Array.from({ length: 16 }, (_, i) => (
                    <option
                      key={i}
                      value={i < 4 ? "Q" + (i + 1) : "M" + (i - 3)}
                    >
                      {i < 4
                        ? "Q" + (i + 1)
                        : new Date(2025, i - 4).toLocaleString("en", {
                            month: "long",
                          })}
                    </option>
                  ))}
                </select>
              )}
              {Object.keys(filters)
                .filter((k) => !idx || k !== "status")
                .map((k) => (
                  <select
                    key={k}
                    aria-label={k}
                    value={f[k]}
                    onChange={(e) => set({ ...f, [k]: e.target.value })}
                  >
                    <option value="">All · {k}</option>
                    {k === "product"
                      ? products.data?.map((r: Row) => (
                          <option value={r.product_id} key={r.product_id}>
                            {r.product_name}
                          </option>
                        ))
                      : (k === "status"
                          ? ["completed", "cancelled"]
                          : [
                              ...new Set<string>(
                                products.data?.map((r: Row) => r[filters[k]]),
                              ),
                            ]
                        ).map((v) => <option key={v}>{v}</option>)}
                  </select>
                ))}
              <button onClick={() => set(defaults)}>Reset filters</button>
            </section>
          )}
          {idx === 0 && f.status && (
            <p>
              Cancellation rate includes both statuses. Inventory and registered
              customers are independent of order status.
            </p>
          )}
          {(health.error || q.error || products.error) && (
            <section role="alert">
              {(health.error || q.error || products.error)?.message}
            </section>
          )}
          <Suspense fallback={<div className="skeleton" />}>
            {idx < 6 ? (
              q.data ? (
                <Analytics
                  key={page}
                  page={page}
                  d={q.data}
                  select={(v) => {
                    set({ ...f, category: v });
                    show(true);
                  }}
                />
              ) : (
                q.isLoading && <div className="skeleton" />
              )
            ) : (
              <Tools
                key={page + mode}
                page={page}
                mode={mode}
                health={health.data}
              />
            )}
          </Suspense>
        </motion.article>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);

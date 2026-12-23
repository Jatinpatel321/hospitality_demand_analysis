import React, { useState, useId, useRef } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  Bar,
  BarChart,
  CartesianGrid,
  Tooltip,
  XAxis,
  YAxis,
  PieChart,
  Pie,
  Cell,
  Line,
  ComposedChart,
  Scatter,
  ScatterChart,
} from "recharts";
import { Download } from "lucide-react";
import { Row, label, fmt, save } from "./common";
export const colors = [
  "#0a988a",
  "#e5ad48",
  "#6379d4",
  "#39bfc3",
  "#ac70b7",
  "#ba6948",
];
const tick = (v: any) =>
  typeof v === "number"
    ? Intl.NumberFormat("en", { notation: "compact" }).format(v)
    : /^2025-/.test(v)
      ? "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ")[
          +v.slice(5, 7) - 1
        ]
      : String(v)
          .replace(/ item (\d+)$/, " #$1")
          .replace(/^(.{10}).*( #\d+)$/, "$1?$2")
          .slice(0, 19);
export function Chart({
  title,
  data,
  x,
  y,
  type = "bar",
  onSelect,
}: {
  title: string;
  data: Row[];
  x: string;
  y: string;
  type?: string;
  onSelect?: (v: string) => void;
}) {
  const id = "g" + useId().replace(/\W/g, ""),
    ref = useRef<HTMLElement>(null);
  const [hidden, hide] = useState<string[]>([]);
  const keys = y.split(","),
    donut = type === "pie",
    horizontal = type === "horizontal";
  const total = data.reduce((sum, r) => sum + r[y], 0);
  const tip = (
    <Tooltip
      cursor={{ fill: "#8598ad14" }}
      contentStyle={{
        background: "var(--panel)",
        border: "1px solid var(--border)",
        borderRadius: 10,
      }}
      formatter={(v: any, k: any) => [fmt(v, k), label(String(k))]}
    />
  );
  function download() {
    const svg = ref.current?.querySelector(".recharts-surface");
    if (svg)
      save(
        new Blob([new XMLSerializer().serializeToString(svg)], {
          type: "image/svg+xml",
        }),
        title + ".svg",
      );
  }
  const axes = [
    <CartesianGrid
      key="grid"
      vertical={false}
      strokeDasharray="4 4"
      stroke="var(--border)"
    />,
    <XAxis
      key="x"
      type={horizontal ? "number" : "category"}
      dataKey={horizontal ? undefined : x}
      tickFormatter={tick}
      axisLine={false}
      tickLine={false}
      minTickGap={6}
    />,
    <YAxis
      key="y"
      width={horizontal ? 132 : 48}
      type={horizontal ? "category" : "number"}
      dataKey={horizontal ? x : undefined}
      tickFormatter={tick}
      axisLine={false}
      tickLine={false}
    />,
  ];
  return (
    <section ref={ref}>
      <div className="row">
        <h2>{title}</h2>
        <button className="icon" title="Download plot SVG" onClick={download}>
          <Download />
        </button>
      </div>
      {!data.length ? (
        <p>No observations in this selection.</p>
      ) : (
        <>
          <ResponsiveContainer
            width="100%"
            height={donut ? 186 : horizontal ? 310 : 255}
            minWidth={0}
          >
            {donut ? (
              <PieChart>
                <Pie
                  data={data.filter((r) => !hidden.includes(r[x]))}
                  dataKey={y}
                  nameKey={x}
                  innerRadius={66}
                  outerRadius={87}
                  paddingAngle={2}
                  stroke="none"
                >
                  {data
                    .filter((r) => !hidden.includes(r[x]))
                    .map((r) => (
                      <Cell key={r[x]} fill={colors[data.indexOf(r) % 6]} />
                    ))}
                </Pie>
                {tip}
                <text
                  x="50%"
                  y="49%"
                  textAnchor="middle"
                  fontSize={23}
                  fill="currentColor"
                  fontWeight={700}
                >
                  {fmt(total)}
                </text>
                <text x="50%" y="61%" textAnchor="middle" fill="currentColor">
                  Total {y}
                </text>
              </PieChart>
            ) : type === "scatter" ? (
              <ScatterChart>
                <XAxis type="number" dataKey={x} name={x} />
                <YAxis dataKey={y} name={y} tickFormatter={tick} />
                {tip}
                <Scatter data={data} fill={colors[0]} />
              </ScatterChart>
            ) : (
              <ComposedChart
                data={data}
                layout={horizontal ? "vertical" : "horizontal"}
                margin={{ top: 12, right: 14, left: 0, bottom: 0 }}
              >
                {axes}
                {tip}
                <defs>
                  <linearGradient id={id} x1="0" x2="0" y1="0" y2="1">
                    <stop
                      offset="0%"
                      stopColor={colors[0]}
                      stopOpacity={0.31}
                    />
                    <stop
                      offset="100%"
                      stopColor={colors[0]}
                      stopOpacity={0.015}
                    />
                  </linearGradient>
                </defs>
                {type === "pareto" && (
                  <YAxis
                    yAxisId="right"
                    orientation="right"
                    domain={[0, 100]}
                    width={32}
                  />
                )}
                {keys.map((k, i) =>
                  type === "area" ? (
                    <Area
                      key={k}
                      dataKey={k}
                      type="monotone"
                      strokeWidth={3}
                      stroke={colors[0]}
                      fill={"url(#" + id + ")"}
                      dot={{ r: 3, fill: "white", strokeWidth: 2 }}
                    />
                  ) : type === "line" || (i && type === "pareto") ? (
                    <Line
                      key={k}
                      hide={hidden.includes(k)}
                      yAxisId={type === "pareto" ? "right" : 0}
                      dataKey={k}
                      stroke={colors[i]}
                      strokeWidth={3}
                      dot={type !== "pareto"}
                    />
                  ) : (
                    <Bar
                      key={k}
                      hide={hidden.includes(k)}
                      dataKey={k}
                      fill={colors[i % 6]}
                      radius={4}
                      maxBarSize={36}
                      cursor={onSelect ? "pointer" : "default"}
                      onClick={(r: any) => onSelect?.(r.payload[x])}
                    />
                  ),
                )}
              </ComposedChart>
            )}
          </ResponsiveContainer>
          {(donut || keys.length > 1) && (
            <div className="legend">
              {(donut ? data.map((r) => r[x]) : keys).map((k, i) => (
                <button
                  key={k}
                  style={{ opacity: hidden.includes(k) ? 0.4 : 1 }}
                  onClick={() =>
                    hide(
                      hidden.includes(k)
                        ? hidden.filter((v) => v !== k)
                        : [...hidden, k],
                    )
                  }
                >
                  <i style={{ background: colors[i % 6] }} />
                  {label(k)}{" "}
                  {donut && (
                    <b>
                      {fmt(data[i][y])} ·{" "}
                      {total ? ((100 * data[i][y]) / total).toFixed(1) : 0}%
                    </b>
                  )}
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}
export function Heat({
  data,
  x,
  y,
  v,
  title,
}: {
  data: Row[];
  x: string;
  y: string;
  v: string;
  title: string;
}) {
  const xs = [...new Set(data.map((r) => r[x]))].sort((a, b) =>
    typeof a === "number" ? a - b : a.localeCompare(b),
  );
  const max = Math.max(1, ...data.map((r) => r[v]));
  const ys = [...new Set(data.map((r) => r[y]))];
  const lookup = new Map(data.map((r) => [r[y] + "|" + r[x], r[v]]));
  return (
    <section className="wide">
      <h2>{title}</h2>
      <div className="scroll max-h-96">
        <table>
          <thead>
            <tr>
              <th>{label(y)}</th>
              {xs.map((a) => (
                <th key={a}>{tick(a)}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ys.map((b) => (
              <tr key={b}>
                <td>{fmt(b)}</td>
                {xs.map((a) => {
                  const n = lookup.get(b + "|" + a);
                  return (
                    <td
                      key={a}
                      title={b + " • " + a + " • " + fmt(n, v)}
                      style={{
                        background:
                          "rgba(7,148,131," +
                          (n == null ? 0 : 0.08 + (0.9 * n) / max) +
                          ")",
                        color: n > max * 0.58 ? "white" : undefined,
                      }}
                    >
                      {n == null ? "—" : tick(+n.toFixed(1))}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

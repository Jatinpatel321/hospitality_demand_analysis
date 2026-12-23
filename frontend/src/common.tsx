import React, { useState, useMemo, useEffect } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  flexRender,
} from "@tanstack/react-table";
import { Download, ArrowUpDown, ChevronRight, ChevronLeft } from "lucide-react";
import { Button } from "./button";
export type Row = Record<string, any>;
export const label = (x: string) =>
  x.replaceAll("_", " ").replace(/^./, (s) => s.toUpperCase());
export const fmt = (v: any, k = "") =>
  v == null
    ? "—"
    : typeof v != "number"
      ? String(v).replace(/T00:00:00.000$/, "")
      : (/revenue|order_value/i.test(k) && !/pct|rank/.test(k) ? "$" : "") +
        v.toLocaleString("en-US", {
          minimumFractionDigits:
            /revenue|order_value/i.test(k) && !/pct|rank/.test(k) ? 2 : 0,
          maximumFractionDigits: k.includes("pct") ? 4 : 2,
        }) +
        (k.includes("pct") ? "%" : "");
export async function api(path: string, post = false) {
  const r = await fetch("/api/" + path, {
    method: post ? "POST" : "GET",
    signal: AbortSignal.timeout(35000),
  });
  if (!r.ok) {
    const d = await r.json().catch(() => ({}));
    throw Error(
      typeof d.detail === "string"
        ? d.detail
        : "Request failed. Check filters and source.",
    );
  }
  return r.json();
}
export function save(b: Blob, name: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(b);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
export function Exports({ data }: { data: Row[] }) {
  if (!data?.length) return null;
  function csv() {
    const keys = Object.keys(data[0]);
    save(
      new Blob(
        [
          "\uFEFF" +
            [keys, ...data.map((r) => keys.map((k) => r[k]))]
              .map((r) =>
                r
                  .map(
                    (v) =>
                      '"' +
                      String(v ?? "")
                        .replace(/^[=+@-]/, "'$&")
                        .replaceAll('"', '""') +
                      '"',
                  )
                  .join(","),
              )
              .join("\r\n"),
        ],
        { type: "text/csv" },
      ),
      "HospitalityIQ.csv",
    );
  }
  async function excel() {
    try {
      const r = await fetch("/api/excel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ records: data }),
      });
      if (!r.ok) throw Error();
      save(await r.blob(), "HospitalityIQ.xlsx");
    } catch {
      alert("Excel export failed. Try CSV.");
    }
  }
  return (
    <>
      <Button onClick={csv}>
        <Download size={15} /> CSV
      </Button>
      <button onClick={excel}>Excel</button>
    </>
  );
}
export function Table({
  data,
  title = "Detailed results",
}: {
  data: Row[];
  title?: string;
}) {
  const [q, set] = useState(""),
    [filter, apply] = useState("");
  useEffect(() => {
    let t = setTimeout(() => apply(q), 180);
    return () => clearTimeout(t);
  }, [q]);
  const columns = useMemo(
    () =>
      Object.keys(data[0] || {}).map((k) => ({
        accessorKey: k,
        header: label(k),
      })),
    [data],
  );
  const t = useReactTable({
    data,
    columns,
    state: { globalFilter: filter },
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
  });
  const all = t.getPrePaginationRowModel().rows;
  return (
    <section className="wide">
      <div className="row">
        <h2>
          {title} · {all.length}
        </h2>
        <input
          placeholder="Search results…"
          value={q}
          onChange={(e) => set(e.target.value)}
        />
        <Exports data={all.map((r) => r.original)} />
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {t.getHeaderGroups()[0]?.headers.map((h) => (
                <th key={h.id} onClick={h.column.getToggleSortingHandler()}>
                  {flexRender(h.column.columnDef.header, h.getContext())}{" "}
                  {h.column.getIsSorted() === "asc" ? (
                    "↑"
                  ) : h.column.getIsSorted() ? (
                    "↓"
                  ) : (
                    <ArrowUpDown size={12} />
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {t.getRowModel().rows.map((r) => (
              <tr key={r.id}>
                {r.getVisibleCells().map((c) => {
                  let k = c.column.id,
                    v: any = c.getValue();
                  return (
                    <td
                      key={c.id}
                      className={
                        v === "FAIL" || (k === "frequency_pct" && v > 0)
                          ? "warn"
                          : v === "PASS"
                            ? "pass"
                            : ""
                      }
                    >
                      {fmt(v, k)}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!all.length ? (
        "No matching rows"
      ) : (
        <div className="row justify-end">
          <button
            disabled={!t.getCanPreviousPage()}
            onClick={() => t.previousPage()}
          >
            <ChevronLeft />
          </button>
          {t.getState().pagination.pageIndex + 1} / {t.getPageCount()}
          <button disabled={!t.getCanNextPage()} onClick={() => t.nextPage()}>
            <ChevronRight />
          </button>
        </div>
      )}
    </section>
  );
}

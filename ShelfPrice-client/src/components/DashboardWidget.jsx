import { useState } from "react";
import { SERIES, formatValue, columnFormat } from "./chartFormat";
import { Line, Bar, Pie, Doughnut } from "react-chartjs-2";
import {
  Chart as ChartJS,
  LineElement,
  PointElement,
  BarElement,
  ArcElement,
  CategoryScale,
  LinearScale,
  Filler,
  Tooltip,
  Legend,
} from "chart.js";

ChartJS.register(LineElement, PointElement, BarElement, ArcElement, CategoryScale, LinearScale, Filler, Tooltip, Legend);

const SURFACE = "#121826";
const TEXT = "#efefef";
const TEXT_2 = "#9c9c9c";
const GRID = "rgba(255,255,255,0.08)";

const humanize = (c) => c.replace(/_/g, " ").replace(/\b\w/g, (m) => m.toUpperCase());

const ISO_DATE = /^\d{4}-\d{2}-\d{2}(T[\d:.]+)?$/;
function axisLabels(values) {
  if (!values.every((v) => typeof v === "string" && ISO_DATE.test(v))) return values.map(String);
  const monthly = values.every((v) => v.slice(8, 10) === "01");
  return values.map((v) => {
    const d = new Date(v.slice(0, 10) + "T00:00:00");
    return monthly
      ? d.toLocaleDateString(undefined, { month: "short", year: "numeric" })
      : d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "2-digit" });
  });
}

function chartFor(w) {
  const xi = w.columns.indexOf(w.x);
  const labels = axisLabels(w.rows.map((r) => r[xi]));
  const col = (name) => w.rows.map((r) => r[w.columns.indexOf(name)]);
  const multi = w.series.length > 1;
  const fmt = (v) => formatValue(v, w.format, true);
  const tooltip = {
    backgroundColor: "#0b0f19",
    borderColor: "rgba(255,255,255,0.15)",
    borderWidth: 1,
    titleColor: TEXT,
    bodyColor: TEXT,
    padding: 10,
    callbacks: {
      label: (ctx) => {
        const v = ctx.parsed?.y ?? ctx.parsed?.x ?? ctx.parsed;
        const val = typeof ctx.parsed === "object" && w.chart === "horizontal_bar" ? ctx.parsed.x : v;
        return ` ${ctx.dataset.label}: ${formatValue(val, w.format)}`;
      },
    },
  };
  const legend = { display: multi, position: "top", align: "start", labels: { color: TEXT, boxWidth: 10, boxHeight: 10, usePointStyle: true } };

  if (w.chart === "pie" || w.chart === "doughnut") {
    const values = col(w.series[0]);
    const data = {
      labels,
      datasets: [{ label: humanize(w.series[0]), data: values, backgroundColor: labels.map((_, i) => SERIES[i % SERIES.length]), borderColor: SURFACE, borderWidth: 2 }],
    };
    const total = values.reduce((a, b) => a + Number(b || 0), 0);
    const options = {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "right", labels: { color: TEXT, boxWidth: 10, boxHeight: 10, usePointStyle: true } },
        tooltip: { ...tooltip, callbacks: { label: (ctx) => ` ${ctx.label}: ${formatValue(ctx.parsed, w.format)} (${((ctx.parsed / total) * 100).toFixed(1)}%)` } },
      },
    };
    const C = w.chart === "pie" ? Pie : Doughnut;
    return <C data={data} options={options} />;
  }

  const horizontal = w.chart === "horizontal_bar";
  const stacked = w.chart === "stacked_bar";
  const isLine = w.chart === "line" || w.chart === "area";
  const datasets = w.series.map((s, i) => ({
    label: humanize(s),
    data: col(s),
    borderColor: SERIES[i % SERIES.length],
    backgroundColor: isLine ? SERIES[i % SERIES.length] + (w.chart === "area" ? "33" : "") : SERIES[i % SERIES.length],
    borderWidth: isLine ? 2 : 0,
    fill: w.chart === "area" ? (stacked ? true : "origin") : false,
    tension: 0.25,
    pointRadius: 0,
    pointHoverRadius: 5,
    pointHoverBorderColor: SURFACE,
    pointHoverBorderWidth: 2,
    borderRadius: isLine ? 0 : 4,
    borderSkipped: "start",
    categoryPercentage: 0.8,
    barPercentage: 0.9,
  }));
  const valueAxis = { beginAtZero: true, stacked, grid: { color: GRID }, border: { display: false }, ticks: { color: TEXT_2, callback: fmt, maxTicksLimit: 6 } };
  const catAxis = { stacked, grid: { display: false }, border: { color: GRID }, ticks: { color: TEXT_2, maxRotation: 0, autoSkip: !horizontal, autoSkipPadding: 12 } };
  const options = {
    responsive: true,
    maintainAspectRatio: false,
    indexAxis: horizontal ? "y" : "x",
    interaction: { mode: isLine || multi ? "index" : "nearest", intersect: false, axis: horizontal ? "y" : "x" },
    plugins: { legend, tooltip },
    scales: horizontal ? { x: valueAxis, y: catAxis } : { x: catAxis, y: valueAxis },
  };
  const C = isLine ? Line : Bar;
  return <C data={{ labels, datasets }} options={options} />;
}

function DataTable({ w, limit = 100 }) {
  const cols = w.chart === "table" && w.series.length ? w.series : w.columns;
  const idx = cols.map((c) => w.columns.indexOf(c));
  return (
    <div className="overflow-auto max-h-80 rounded border border-white/10">
      <table className="w-full text-sm">
        <thead className="sticky top-0 bg-[#1b2333] text-gray-300">
          <tr>{cols.map((c) => <th key={c} className={`px-3 py-2 font-medium whitespace-nowrap ${typeof w.rows[0]?.[w.columns.indexOf(c)] === "number" ? "text-right" : "text-left"}`}>{humanize(c)}</th>)}</tr>
        </thead>
        <tbody>
          {w.rows.slice(0, limit).map((r, i) => (
            <tr key={i} className="border-t border-white/5 text-gray-100">
              {idx.map((j, k) => (
                <td key={k} className={`px-3 py-1.5 whitespace-nowrap ${typeof r[j] === "number" ? "text-right tabular-nums" : ""}`}>
                  {typeof r[j] === "number" ? formatValue(r[j], columnFormat(cols[k], w.format)) : String(r[j] ?? "–")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const WIDTH = { full: "md:col-span-6", half: "md:col-span-3", third: "md:col-span-2" };

export default function DashboardWidget({ w }) {
  const [view, setView] = useState("chart"); // chart | table | sql
  const isKpi = w.chart === "kpi";
  const span = WIDTH[w.width] || (isKpi ? WIDTH.third : WIDTH.half);

  return (
    <section className={`col-span-6 ${span} bg-[#121826] rounded-lg border border-white/10 p-4 flex flex-col`} data-testid="widget">
      <header className="flex items-start justify-between gap-3 mb-2">
        <div>
          <h3 className="text-white font-semibold leading-tight">{w.title}</h3>
          {w.note && !isKpi && <p className="text-xs text-gray-400 mt-0.5">{w.note}</p>}
        </div>
        <div className="flex gap-1 text-xs shrink-0">
          {(isKpi || w.chart === "table" ? ["chart", "sql"] : ["chart", "table", "sql"]).map((v) => (
            <button
              key={v}
              onClick={() => setView(v)}
              className={`px-2 py-0.5 rounded ${view === v ? "bg-white/15 text-white" : "text-gray-400 hover:text-white"}`}
            >
              {v === "chart" ? (isKpi ? "Value" : w.chart === "table" ? "Table" : "Chart") : v === "sql" ? "SQL" : "Table"}
            </button>
          ))}
        </div>
      </header>

      {view === "sql" ? (
        <pre className="text-xs text-gray-300 bg-black/40 rounded p-3 overflow-auto max-h-80 whitespace-pre-wrap">{w.sql}</pre>
      ) : w.error ? (
        <div className="text-sm text-[#eb6263] bg-[#eb6263]/10 rounded p-3">
          <span className="font-semibold">⚠ Query failed:</span> {w.error}
        </div>
      ) : !w.rows.length ? (
        <p className="text-sm text-gray-400 py-6 text-center">No rows for this query.</p>
      ) : isKpi ? (
        <div className="flex flex-wrap gap-6 mt-1">
          {w.series.map((s) => (
            <div key={s}>
              <div className="text-3xl font-bold text-white tabular-nums">{formatValue(w.rows[0][w.columns.indexOf(s)], w.format, true)}</div>
              {w.series.length > 1 && <div className="text-xs text-gray-400 mt-1">{humanize(s)}</div>}
            </div>
          ))}
        </div>
      ) : view === "table" || w.chart === "table" ? (
        <DataTable w={w} />
      ) : (
        <div className={w.width === "full" ? "h-80" : "h-64"}>{chartFor(w)}</div>
      )}
      {isKpi && w.note && <p className="text-xs text-gray-400 mt-2">{w.note}</p>}
    </section>
  );
}

// Categorical slots in fixed order, dark-mode steps. Checked with the dataviz
// palette validator against the card surface #121826: all checks pass.
export const SERIES = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"];

export function formatValue(v, format, compact = false) {
  if (v === null || v === undefined || v === "") return "–";
  const n = Number(v);
  if (!Number.isFinite(n)) return String(v);
  if (n === 0) return format === "currency" ? "$0" : format === "percent" ? "0%" : "0";
  const opts = compact && Math.abs(n) >= 10000 ? { notation: "compact", maximumFractionDigits: 1 } : {};
  if (format === "currency")
    return n.toLocaleString(undefined, { style: "currency", currency: "USD", maximumFractionDigits: Math.abs(n) < 100 ? 2 : 0, ...opts });
  if (format === "percent")
    return (Math.abs(n) <= 1.5 ? n : n / 100).toLocaleString(undefined, { style: "percent", maximumFractionDigits: 1 });
  return n.toLocaleString(undefined, { maximumFractionDigits: Math.abs(n) < 10 ? 2 : 0, ...opts });
}


// A table mixes columns: only money-like columns take the widget's currency format.
export function columnFormat(column, format) {
  if (/(rate|pct|percent|share|ratio)/i.test(column)) return format === "percent" ? "percent" : "number";
  if (/(revenue|margin|price|cost|sales|amount|value|profit|spend|aov)/i.test(column))
    return format === "currency" ? "currency" : "number";
  return format === "currency" ? "number" : format;
}

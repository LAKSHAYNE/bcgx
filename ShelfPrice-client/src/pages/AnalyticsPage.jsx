import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/graft";
import DashboardWidget from "../components/DashboardWidget";
import { formatValue } from "../components/chartFormat";

const EXAMPLES = [
  "Monthly revenue and margin for the last 2 years, split by channel",
  "Which categories respond most to discounts? Compare units and margin at each discount level",
  "Top 10 products by revenue this year and how their average selling price changed",
  "Return rates by region and channel",
];

const errText = (e) => e?.message || String(e);

export default function AnalyticsPage() {
  const navigate = useNavigate();
  const [overview, setOverview] = useState(null);
  const [saved, setSaved] = useState([]);
  const [dash, setDash] = useState(null); // current dashboard: plan + data (+ id/is_owner/shared when saved)
  const [dirty, setDirty] = useState(false); // changed since last save
  const [prompt, setPrompt] = useState("");
  const [refine, setRefine] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [saveOpen, setSaveOpen] = useState(false);
  const [saveTitle, setSaveTitle] = useState("");
  const [saveShared, setSaveShared] = useState(false);

  const loadSaved = () => api.listDashboards().then(setSaved).catch((e) => setError(errText(e)));

  useEffect(() => {
    api.dataOverview().then(setOverview).catch(() => setOverview(null));
    loadSaved();
  }, []);

  const run = async (label, fn) => {
    setBusy(label);
    setError("");
    try {
      return await fn();
    } catch (e) {
      setError(errText(e));
    } finally {
      setBusy("");
    }
  };

  const generate = (text) =>
    run("Planning your dashboard with Claude and querying ClickHouse…", async () => {
      const d = await api.generateDashboard(text);
      setDash(d);
      setDirty(true);
      setSaveTitle(d.title);
    });

  const applyRefine = () =>
    run("Updating the dashboard…", async () => {
      const d = await api.refineDashboard(dash, refine);
      setDash({ ...dash, ...d });
      setDirty(true);
      setRefine("");
    });

  const open = (id) =>
    run("Loading dashboard with fresh data…", async () => {
      setDash(await api.openDashboard(id));
      setDirty(false);
    });

  const refresh = () =>
    run("Re-running queries…", async () => setDash({ ...dash, ...(await api.runDashboard(dash)) }));

  const save = () =>
    run("Saving…", async () => {
      const info = dash.id && dash.is_owner
        ? await api.updateDashboard(dash.id, saveTitle, dash)
        : await api.saveDashboard(saveTitle, dash.prompt || prompt, dash, saveShared);
      setDash({ ...dash, id: info.id, title: info.title, is_owner: true, shared: info.shared, owner_name: info.owner_name });
      setDirty(false);
      setSaveOpen(false);
      await loadSaved();
    });

  const toggleShare = (d) =>
    run("", async () => {
      const info = await api.setDashboardShared(d.id, !d.shared);
      if (dash?.id === d.id) setDash({ ...dash, shared: info.shared });
      await loadSaved();
    });

  const remove = (d) => {
    if (!window.confirm(`Delete "${d.title}"? This can't be undone.`)) return;
    run("", async () => {
      await api.deleteDashboard(d.id);
      if (dash?.id === d.id) setDash(null);
      await loadSaved();
    });
  };

  const mine = saved.filter((d) => d.is_owner);
  const shared = saved.filter((d) => !d.is_owner);
  const canSave = dash && (dirty || !dash.id);

  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-800 to-black text-white flex">
      {/* Saved dashboards */}
      <aside className="w-72 shrink-0 border-r border-white/10 p-4 hidden lg:flex flex-col gap-6">
        <button onClick={() => navigate("/home")} className="text-left text-sm text-gray-300 hover:text-primary">‹ Back</button>
        <button
          onClick={() => { setDash(null); setDirty(false); setPrompt(""); }}
          className="bg-primary text-black font-semibold rounded px-3 py-2 text-sm"
        >
          + New dashboard
        </button>
        <SavedList title="My dashboards" items={mine} current={dash?.id} onOpen={open} onShare={toggleShare} onDelete={remove} empty="Nothing saved yet." />
        <SavedList title="Shared with me" items={shared} current={dash?.id} onOpen={open} empty="No shared dashboards." />
      </aside>

      <main className="flex-1 min-w-0 p-6 flex flex-col gap-5">
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold">Analytics</h1>
            <p className="text-sm text-gray-400">Describe the analysis you want; Claude plans it and ClickHouse runs it.</p>
          </div>
          {overview && (
            <p className="text-xs text-gray-400" data-testid="overview">
              {formatValue(overview.sales_rows, "number", true)} sales rows · {overview.products} products ·{" "}
              {overview.first_sale?.slice(0, 10)} → {overview.last_sale?.slice(0, 10)} ·{" "}
              {formatValue(overview.revenue, "currency", true)} revenue
            </p>
          )}
        </div>

        {!dash && (
          <section className="bg-[#121826] border border-white/10 rounded-lg p-5">
            <textarea
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey) && prompt.trim()) generate(prompt); }}
              rows={3}
              placeholder="e.g. Weekly revenue by category for this year, and which products sell best on promotion"
              className="w-full bg-black/30 border border-white/15 rounded p-3 text-white placeholder-gray-500 outline-none focus:border-primary"
              aria-label="Dashboard prompt"
            />
            <div className="flex flex-wrap items-center justify-between gap-3 mt-3">
              <div className="flex flex-wrap gap-2">
                {EXAMPLES.map((ex) => (
                  <button key={ex} onClick={() => setPrompt(ex)} className="text-xs border border-white/15 rounded-full px-3 py-1 text-gray-300 hover:border-primary hover:text-white">
                    {ex}
                  </button>
                ))}
              </div>
              <button
                disabled={!prompt.trim() || !!busy}
                onClick={() => generate(prompt)}
                className="bg-primary text-black font-semibold rounded px-5 py-2 disabled:opacity-40"
              >
                Generate dashboard
              </button>
            </div>
          </section>
        )}

        {busy && <div className="text-sm text-primary animate-pulse" role="status">{busy}</div>}
        {error && <div className="text-sm text-[#eb6263] bg-[#eb6263]/10 rounded p-3" role="alert">⚠ {error}</div>}

        {dash && (
          <>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="min-w-0">
                <h2 className="text-xl font-semibold" data-testid="dashboard-title">{dash.title}</h2>
                {dash.summary && <p className="text-sm text-gray-300 max-w-3xl">{dash.summary}</p>}
                <p className="text-xs text-gray-500 mt-1">
                  {dash.id ? (dash.is_owner ? (dash.shared ? "Saved · shared with everyone" : "Saved · private") : `Shared by ${dash.owner_name}`) : "Not saved"}
                  {dirty && dash.id ? " · unsaved changes" : ""}
                  {dash.prompt ? ` · “${dash.prompt}”` : ""}
                </p>
              </div>
              <div className="flex gap-2 shrink-0">
                <button onClick={refresh} disabled={!!busy} className="text-sm border border-white/20 rounded px-3 py-1.5 hover:border-primary">Refresh data</button>
                {canSave && (dash.is_owner || !dash.id) && (
                  <button onClick={() => { setSaveTitle(dash.title); setSaveOpen(true); }} className="text-sm bg-primary text-black font-semibold rounded px-3 py-1.5">
                    {dash.id ? "Save changes" : "Save dashboard"}
                  </button>
                )}
                {dash.id && !dash.is_owner && dirty && (
                  <button onClick={() => { setDash({ ...dash, id: undefined, is_owner: true }); setSaveTitle(`${dash.title} (copy)`); setSaveOpen(true); }} className="text-sm bg-primary text-black font-semibold rounded px-3 py-1.5">
                    Save a copy
                  </button>
                )}
              </div>
            </div>

            {saveOpen && (
              <div className="bg-[#121826] border border-primary/40 rounded-lg p-4 flex flex-wrap items-center gap-3">
                <input value={saveTitle} onChange={(e) => setSaveTitle(e.target.value)} aria-label="Dashboard title"
                  className="flex-1 min-w-60 bg-black/30 border border-white/15 rounded px-3 py-2 outline-none focus:border-primary" />
                {!dash.id && (
                  <label className="flex items-center gap-2 text-sm text-gray-300">
                    <input type="checkbox" checked={saveShared} onChange={(e) => setSaveShared(e.target.checked)} />
                    Share with everyone
                  </label>
                )}
                <button onClick={save} disabled={!saveTitle.trim() || !!busy} className="bg-primary text-black font-semibold rounded px-4 py-2 disabled:opacity-40">Save</button>
                <button onClick={() => setSaveOpen(false)} className="text-sm text-gray-400">Cancel</button>
              </div>
            )}

            <div className="grid grid-cols-6 gap-4">
              {dash.widgets.map((w, i) => <DashboardWidget key={`${i}-${w.title}`} w={w} />)}
            </div>

            <section className="bg-[#121826] border border-white/10 rounded-lg p-4 flex flex-wrap gap-3 items-center">
              <input
                value={refine}
                onChange={(e) => setRefine(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter" && refine.trim() && !busy) applyRefine(); }}
                placeholder="Change this dashboard, e.g. “add a chart of discount depth by month” or “only Europe”"
                aria-label="Refine dashboard"
                className="flex-1 min-w-60 bg-black/30 border border-white/15 rounded px-3 py-2 placeholder-gray-500 outline-none focus:border-primary"
              />
              <button onClick={applyRefine} disabled={!refine.trim() || !!busy} className="border border-primary text-primary rounded px-4 py-2 disabled:opacity-40">Apply</button>
            </section>
          </>
        )}
      </main>
    </div>
  );
}

function SavedList({ title, items, current, onOpen, onShare, onDelete, empty }) {
  return (
    <div>
      <h2 className="text-xs uppercase tracking-wide text-gray-400 mb-2">{title}</h2>
      {!items.length && <p className="text-xs text-gray-500">{empty}</p>}
      <ul className="flex flex-col gap-1">
        {items.map((d) => (
          <li key={d.id} className={`group rounded px-2 py-1.5 ${current === d.id ? "bg-white/10" : "hover:bg-white/5"}`}>
            <button onClick={() => onOpen(d.id)} className="text-left w-full">
              <div className="text-sm text-white truncate">{d.title}</div>
              <div className="text-xs text-gray-500">
                {d.widget_count} widgets{d.is_owner ? (d.shared ? " · shared" : " · private") : ` · by ${d.owner_name}`}
              </div>
            </button>
            {onShare && (
              <div className="flex gap-3 text-xs mt-1 opacity-0 group-hover:opacity-100 focus-within:opacity-100">
                <button onClick={() => onShare(d)} className="text-gray-400 hover:text-primary">{d.shared ? "Make private" : "Share"}</button>
                <button onClick={() => onDelete(d)} className="text-gray-400 hover:text-[#eb6263]">Delete</button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

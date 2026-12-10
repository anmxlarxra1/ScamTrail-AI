import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, Download, Eye, FileDown, History as HistoryIcon, Search, Trash2 } from "lucide-react";
import { Card, EmptyState, ErrorState, PageHeader, RiskBadge, Skeleton } from "../components/ui";
import { DemoLoader } from "./Dashboard";
import { useApi } from "../hooks/useApi";
import { useToast } from "../components/Toast";
import { api } from "../services/api";
import { formatDate, pct } from "../utils/format";

const PAGE_SIZE = 15;

export default function HistoryPage() {
  const { notify } = useToast();
  const [search, setSearch] = useState("");
  const [debounced, setDebounced] = useState("");
  const [level, setLevel] = useState("");
  const [sort, setSort] = useState("desc");
  const [page, setPage] = useState(1);

  useEffect(() => {
    const t = setTimeout(() => { setDebounced(search); setPage(1); }, 300);
    return () => clearTimeout(t);
  }, [search]);

  const { data, error, loading, reload } = useApi(
    (o) => api.history({ search: debounced, risk_level: level, sort, page, page_size: PAGE_SIZE }, o),
    [debounced, level, sort, page],
  );

  const remove = async (id) => {
    if (!window.confirm(`Delete analysis #${id}?`)) return;
    try {
      await api.deleteHistory(id);
      notify(`Analysis #${id} deleted.`, "success");
      reload();
    } catch (e) {
      notify(e.message, "error");
    }
  };

  const pages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <div className="animate-fade-up">
      <PageHeader title="Analysis History" subtitle="Every analysis is stored in the local SQLite database. Search, filter, open reports or export them."
        actions={<a className="btn-ghost" href={api.csvUrl({ search: debounced, risk_level: level })}><Download className="h-4 w-4" /> Export CSV</a>} />

      <Card className="mb-4 flex flex-col gap-3 p-4 md:flex-row md:items-center">
        <div className="relative flex-1">
          <Search className="muted pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2" />
          <input className="input pl-9" placeholder="Search by company or job title..." value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search" />
        </div>
        <select className="input md:w-44" value={level} onChange={(e) => { setLevel(e.target.value); setPage(1); }} aria-label="Filter by risk level">
          <option value="">All risk levels</option><option value="HIGH">High risk</option><option value="MEDIUM">Medium risk</option><option value="LOW">Low risk</option>
        </select>
        <select className="input md:w-48" value={sort} onChange={(e) => { setSort(e.target.value); setPage(1); }} aria-label="Sort">
          <option value="desc">Newest first</option><option value="asc">Oldest first</option>
          <option value="risk_desc">Highest risk first</option><option value="risk_asc">Lowest risk first</option>
        </select>
      </Card>

      {error ? <ErrorState error={error} onRetry={reload} /> : (
        <Card className="overflow-hidden p-0">
          {loading && !data ? (
            <div className="space-y-2 p-4">{Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-12" />)}</div>
          ) : data.items.length === 0 ? (
            <EmptyState icon={HistoryIcon} title={debounced || level ? "No matching analyses" : "No analyses yet"}
              message={debounced || level ? "Try a different search or filter." : "Analyses you run will appear here."}
              action={!debounced && !level && <div className="flex gap-2"><DemoLoader onLoaded={reload} /><Link className="btn-primary" to="/analyze">Analyze a job</Link></div>} />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[760px] text-sm">
                <thead className="bg-slate-100/80 text-left text-xs uppercase tracking-wide text-slate-500 dark:bg-white/[0.03] dark:text-slate-400">
                  <tr>
                    <th className="px-4 py-3">#</th><th className="px-4 py-3">Job / company</th><th className="px-4 py-3">Risk</th>
                    <th className="px-4 py-3">Model p</th><th className="px-4 py-3">Signs</th><th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Analysed</th><th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className={`divide-y divide-slate-200 dark:divide-white/5 ${loading ? "opacity-60" : ""}`}>
                  {data.items.map((a) => (
                    <tr key={a.id} className="transition hover:bg-slate-50 dark:hover:bg-white/[0.03]">
                      <td className="muted px-4 py-3 font-mono text-xs">{a.id}</td>
                      <td className="max-w-xs px-4 py-3">
                        <Link to={`/results/${a.id}`} className="block truncate font-medium text-slate-900 hover:text-brand-purple dark:text-white">{a.job_title || "Untitled"}</Link>
                        <span className="muted block truncate text-xs">{a.company_name || "Unknown company"}</span>
                      </td>
                      <td className="px-4 py-3"><RiskBadge level={a.risk_level} score={a.risk_score} /></td>
                      <td className="px-4 py-3">{pct(a.ml_probability, 0)}</td>
                      <td className="px-4 py-3">{a.indicator_count}</td>
                      <td className="px-4 py-3"><span className="chip bg-slate-500/10 text-slate-500">{a.scan_type}</span></td>
                      <td className="muted whitespace-nowrap px-4 py-3 text-xs">{formatDate(a.created_at)}</td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-1">
                          <Link to={`/results/${a.id}`} className="rounded-lg p-2 hover:bg-slate-200 dark:hover:bg-white/10" title="Open report"><Eye className="h-4 w-4" /></Link>
                          <a href={api.pdfUrl(a.id)} target="_blank" rel="noreferrer" className="rounded-lg p-2 hover:bg-slate-200 dark:hover:bg-white/10" title="Download PDF"><FileDown className="h-4 w-4" /></a>
                          <button onClick={() => remove(a.id)} className="rounded-lg p-2 text-rose-500 hover:bg-rose-500/10" title="Delete"><Trash2 className="h-4 w-4" /></button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {data && data.total > 0 && (
            <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-sm dark:border-white/5">
              <span className="muted">{data.total} result(s) · page {page} of {pages}</span>
              <div className="flex gap-2">
                <button className="btn-ghost px-2 py-1.5" disabled={page <= 1} onClick={() => setPage((p) => p - 1)} aria-label="Previous page"><ChevronLeft className="h-4 w-4" /></button>
                <button className="btn-ghost px-2 py-1.5" disabled={page >= pages} onClick={() => setPage((p) => p + 1)} aria-label="Next page"><ChevronRight className="h-4 w-4" /></button>
              </div>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}

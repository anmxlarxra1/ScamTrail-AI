import { Link } from "react-router-dom";
import {
  Activity, AlertTriangle, ArrowRight, CheckCircle2, FileSearch, Gauge, ScanSearch, ShieldAlert, Sparkles,
} from "lucide-react";
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { useEffect, useState } from "react";
import { Card, EmptyState, ErrorState, DataProvenance, PageHeader, RiskBadge, SectionTitle, Skeleton, StatCard, Spinner } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { useToast } from "../components/Toast";
import { api } from "../services/api";
import { LEVEL_STYLES, formatDate, shortDate } from "../utils/format";

export const tooltipStyle = {
  contentStyle: { background: "rgba(10,15,36,.95)", border: "1px solid rgba(148,163,184,.25)", borderRadius: 12, color: "#d8d1c2", fontSize: 12 },
  itemStyle: { color: "#d8d1c2" },
  labelStyle: { color: "#8b8576" },
};
export const axisProps = { stroke: "#8b8576", fontSize: 11, tickLine: false, axisLine: false };

export function DemoLoader({ onLoaded }) {
  const { notify } = useToast();
  const [busy, setBusy] = useState(false);
  const load = async () => {
    setBusy(true);
    try {
      const r = await api.demoLoad();
      notify(`Demo Mode: analysed ${r.created} synthetic example postings.`, "success");
      onLoaded?.();
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setBusy(false);
    }
  };
  const [publicDemo, setPublicDemo] = useState(false);
  useEffect(() => { api.scamtrailStatus().then((s) => setPublicDemo(!!s.public_demo)).catch(() => {}); }, []);
  if (publicDemo) return <span className="eyebrow self-center">Public demo · read-only</span>;
  return (
    <button className="btn-ghost" onClick={load} disabled={busy}>
      {busy ? <Spinner /> : <Sparkles className="h-4 w-4" />} Load demo data
    </button>
  );
}

export default function Dashboard() {
  const { data, error, loading, reload } = useApi((o) => api.dashboard(o));

  if (error) return <ErrorState error={error} onRetry={reload} />;
  const empty = data && data.total_analyzed === 0;
  const pie = (data?.risk_distribution || []).filter((d) => d.count > 0);

  return (
    <div className="animate-fade-up">
      <PageHeader
        title="Security Dashboard"
        subtitle="Overview of postings stored on this installation (classic analyzer). Figures come from the database; see the note below for what they contain."
        actions={<>
          <DemoLoader onLoaded={reload} />
          <Link to="/analyze" className="btn-primary"><ScanSearch className="h-4 w-4" /> Quick analyze</Link>
        </>}
      />
      <div className="mb-5"><DataProvenance total={data?.total_analyzed} demo={data?.demo_records} /></div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard loading={loading} icon={FileSearch} label="Postings analysed" value={data?.total_analyzed ?? 0}
          hint={data?.average_risk_score != null ? `Average risk score ${data.average_risk_score}` : "No analyses yet"} accent="#b97f0a" />
        <StatCard loading={loading} icon={ShieldAlert} label="High risk" value={data?.high_risk ?? 0} hint="Score 60–100" accent={LEVEL_STYLES.HIGH.color} />
        <StatCard loading={loading} icon={AlertTriangle} label="Medium risk" value={data?.medium_risk ?? 0} hint="Score 30–59" accent={LEVEL_STYLES.MEDIUM.color} />
        <StatCard loading={loading} icon={CheckCircle2} label="Low risk" value={data?.low_risk ?? 0} hint="Score 0–29 (not a guarantee)" accent={LEVEL_STYLES.LOW.color} />
      </div>

      {empty ? (
        <Card className="mt-6">
          <EmptyState icon={Gauge} title="No analyses yet"
            message="Analyse your first job posting, or load the 35 clearly-labelled synthetic demo examples to explore the dashboard."
            action={<div className="flex gap-2"><DemoLoader onLoaded={reload} /><Link to="/analyze" className="btn-primary">Analyze a job</Link></div>} />
        </Card>
      ) : (
        <>
          <div className="mt-6 grid gap-6 lg:grid-cols-3">
            <Card>
              <SectionTitle icon={Gauge} title="Risk distribution" subtitle="Share of postings per risk level" />
              {loading ? <Skeleton className="h-56" /> : (
                <div className="relative h-56">
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie data={pie} dataKey="count" nameKey="level" innerRadius={58} outerRadius={88} paddingAngle={3} stroke="none">
                        {pie.map((d) => <Cell key={d.level} fill={LEVEL_STYLES[d.level].color} />)}
                      </Pie>
                      <Tooltip {...tooltipStyle} />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                    <span className="font-display text-2xl font-bold text-slate-900 dark:text-white">{data.total_analyzed}</span>
                    <span className="muted text-xs">total</span>
                  </div>
                </div>
              )}
              <div className="mt-2 flex justify-center gap-4 text-xs">
                {["LOW", "MEDIUM", "HIGH"].map((l) => (
                  <span key={l} className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full" style={{ background: LEVEL_STYLES[l].color }} />{l}</span>
                ))}
              </div>
            </Card>

            <Card className="min-w-0 lg:col-span-2">
              <SectionTitle icon={Activity} title="Weekly scanning activity" subtitle="Analyses per day over the last 7 days" />
              {loading ? <Skeleton className="h-64" /> : (
                <div className="h-64">
                  <ResponsiveContainer>
                    <AreaChart data={data.weekly_activity.map((d) => ({ ...d, day: shortDate(d.date) }))}>
                      <defs>
                        <linearGradient id="wk" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#b97f0a" stopOpacity={0.5} />
                          <stop offset="100%" stopColor="#b97f0a" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,.12)" vertical={false} />
                      <XAxis dataKey="day" {...axisProps} />
                      <YAxis allowDecimals={false} {...axisProps} width={30} />
                      <Tooltip {...tooltipStyle} />
                      <Area type="monotone" dataKey="total" name="Total" stroke="#b97f0a" strokeWidth={2.5} fill="url(#wk)" />
                      <Area type="monotone" dataKey="HIGH" name="High risk" stroke="#c8372d" strokeWidth={2} fill="transparent" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-5">
            <Card className="min-w-0 lg:col-span-3">
              <SectionTitle icon={FileSearch} title="Recent analyses"
                action={<Link to="/history" className="text-sm font-semibold text-brand-purple hover:underline">View all</Link>} />
              {loading ? <div className="space-y-2">{[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-12" />)}</div> : (
                <div className="divide-y divide-slate-200 dark:divide-white/5">
                  {data.recent_analyses.map((a) => (
                    <Link key={a.id} to={`/results/${a.id}`}
                      className="-mx-2 flex items-center justify-between gap-3 rounded-lg px-2 py-3 transition hover:bg-slate-100 dark:hover:bg-white/5">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-slate-900 dark:text-white">{a.job_title || "Untitled posting"}</p>
                        <p className="muted truncate text-xs">{a.company_name || "Unknown company"} · {formatDate(a.created_at)} · {a.indicator_count} signs</p>
                      </div>
                      <div className="flex shrink-0 items-center gap-2">
                        <RiskBadge level={a.risk_level} score={a.risk_score} />
                        <ArrowRight className="muted h-4 w-4" />
                      </div>
                    </Link>
                  ))}
                </div>
              )}
            </Card>

            <Card className="min-w-0 lg:col-span-2">
              <SectionTitle icon={AlertTriangle} title="Most common fraud indicators" />
              {loading ? <Skeleton className="h-64" /> : data.top_indicators.length === 0 ? (
                <EmptyState title="No indicators yet" message="Warning signs will appear here once detected." />
              ) : (
                <div className="h-64">
                  <ResponsiveContainer>
                    <BarChart data={data.top_indicators} layout="vertical" margin={{ left: 0, right: 16 }}>
                      <XAxis type="number" allowDecimals={false} {...axisProps} />
                      <YAxis type="category" dataKey="rule_id" {...axisProps} width={36} />
                      <Tooltip {...tooltipStyle} formatter={(v, n, p) => [v, p.payload.rule_name]} />
                      <Bar dataKey="count" radius={[0, 6, 6, 0]} fill="#12151b" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  );
}

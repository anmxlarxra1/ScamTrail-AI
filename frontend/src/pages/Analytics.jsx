import { useState } from "react";
import { BarChart3, Building2, CalendarRange, PieChart as PieIcon, Sigma, TrendingUp } from "lucide-react";
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { Card, DataProvenance, EmptyState, ErrorState, PageHeader, SectionTitle, Skeleton } from "../components/ui";
import { DemoLoader, axisProps, tooltipStyle } from "./Dashboard";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { LEVEL_STYLES, categoryLabel, shortDate } from "../utils/format";

const PALETTE = ["#b97f0a", "#2a2f39", "#e8a317", "#12151b", "#e8a317", "#7a6a45", "#5f6673", "#b0a48a", "#d9b25c", "#8b8f99"];

function ChartCard({ icon, title, subtitle, children, className = "", loading, h = "h-72" }) {
  return (
    <Card className={className}>
      <SectionTitle icon={icon} title={title} subtitle={subtitle} />
      {loading ? <Skeleton className={h} /> : <div className={h}>{children}</div>}
    </Card>
  );
}

export default function Analytics() {
  const [days, setDays] = useState(30);
  const { data, error, loading, reload } = useApi((o) => api.analytics(days, o), [days]);
  const { data: stats } = useApi((o) => api.dashboard(o));

  if (error) return <ErrorState error={error} onRetry={reload} />;
  const daily = (data?.daily_trends || []).map((d) => ({ ...d, day: shortDate(d.date) }));
  const pie = (data?.risk_distribution || []).filter((d) => d.count);

  return (
    <div className="animate-fade-up">
      <PageHeader title="Analytics" subtitle="Charts built from the analyses stored in your database. Check the note below for how much of it is demonstration data."
        actions={<>
          <select className="input w-40" value={days} onChange={(e) => setDays(Number(e.target.value))} aria-label="Time range">
            <option value={7}>Last 7 days</option><option value={30}>Last 30 days</option><option value={90}>Last 90 days</option>
          </select>
          <DemoLoader onLoaded={reload} />
        </>} />
      <div className="mb-5"><DataProvenance total={stats?.total_analyzed} demo={stats?.demo_records} /></div>

      {data && data.total_analyzed === 0 ? (
        <Card><EmptyState icon={BarChart3} title="No data to chart yet" message="Analyse postings or load the synthetic demo data to populate these charts." action={<DemoLoader onLoaded={reload} />} /></Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <ChartCard loading={loading} icon={PieIcon} title="Risk distribution" subtitle={`${data?.total_analyzed ?? 0} analyses in total`}>
            <ResponsiveContainer>
              <PieChart>
                <Pie data={pie} dataKey="count" nameKey="level" outerRadius={100} innerRadius={55} paddingAngle={3} stroke="none" label={({ level, count }) => `${level} ${count}`}>
                  {pie.map((d) => <Cell key={d.level} fill={LEVEL_STYLES[d.level].color} />)}
                </Pie>
                <Tooltip {...tooltipStyle} />
              </PieChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard loading={loading} icon={CalendarRange} title="Daily analysis trends" subtitle={`Analyses per day, last ${days} days`}>
            <ResponsiveContainer>
              <BarChart data={daily}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,.12)" vertical={false} />
                <XAxis dataKey="day" {...axisProps} interval="preserveStartEnd" minTickGap={20} />
                <YAxis allowDecimals={false} {...axisProps} width={30} />
                <Tooltip {...tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="LOW" stackId="a" fill={LEVEL_STYLES.LOW.color} name="Low" />
                <Bar dataKey="MEDIUM" stackId="a" fill={LEVEL_STYLES.MEDIUM.color} name="Medium" />
                <Bar dataKey="HIGH" stackId="a" fill={LEVEL_STYLES.HIGH.color} name="High" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard loading={loading} icon={TrendingUp} title="High-risk vs low-risk trend" subtitle="Daily counts and average score" className="lg:col-span-2">
            <ResponsiveContainer>
              <LineChart data={daily}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,.12)" vertical={false} />
                <XAxis dataKey="day" {...axisProps} interval="preserveStartEnd" minTickGap={20} />
                <YAxis yAxisId="c" allowDecimals={false} {...axisProps} width={30} />
                <YAxis yAxisId="s" orientation="right" domain={[0, 100]} {...axisProps} width={30} />
                <Tooltip {...tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line yAxisId="c" type="monotone" dataKey="HIGH" name="High risk" stroke={LEVEL_STYLES.HIGH.color} strokeWidth={2.5} dot={false} />
                <Line yAxisId="c" type="monotone" dataKey="LOW" name="Low risk" stroke={LEVEL_STYLES.LOW.color} strokeWidth={2.5} dot={false} />
                <Line yAxisId="s" type="monotone" dataKey="avg_score" name="Avg score" stroke="#b97f0a" strokeDasharray="5 4" strokeWidth={2} dot={false} connectNulls />
              </LineChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard loading={loading} icon={BarChart3} title="Fraud indicator frequency" subtitle="How often each rule fired" h="h-96">
            <ResponsiveContainer>
              <BarChart data={data?.indicator_frequency || []} layout="vertical" margin={{ left: 8, right: 16 }}>
                <XAxis type="number" allowDecimals={false} {...axisProps} />
                <YAxis type="category" dataKey="rule_name" {...axisProps} width={190} tickFormatter={(v) => (v.length > 24 ? `${v.slice(0, 24)}…` : v)} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="count" name="Detections" radius={[0, 6, 6, 0]}>
                  {(data?.indicator_frequency || []).map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard loading={loading} icon={Building2} title="Company-wise analysis" subtitle="Companies with most analyses and their average risk" h="h-96">
            {data?.company_analysis?.length ? (
              <ResponsiveContainer>
                <BarChart data={data.company_analysis} layout="vertical" margin={{ left: 8, right: 16 }}>
                  <XAxis type="number" domain={[0, 100]} {...axisProps} />
                  <YAxis type="category" dataKey="company" {...axisProps} width={150} tickFormatter={(v) => (v.length > 22 ? `${v.slice(0, 22)}…` : v)} />
                  <Tooltip {...tooltipStyle} formatter={(v, n, p) => [`${v} (n=${p.payload.count}, max ${p.payload.max_score})`, "Avg risk score"]} />
                  <Bar dataKey="avg_score" radius={[0, 6, 6, 0]}>
                    {data.company_analysis.map((c) => <Cell key={c.company} fill={c.avg_score >= 60 ? LEVEL_STYLES.HIGH.color : c.avg_score >= 30 ? LEVEL_STYLES.MEDIUM.color : LEVEL_STYLES.LOW.color} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : <EmptyState title="No company names yet" message="Company names appear when provided in a Detailed Scan or found in the text." />}
          </ChartCard>

          <ChartCard loading={loading} icon={Sigma} title="Risk score histogram" subtitle="Distribution of scores in 10-point bins">
            <ResponsiveContainer>
              <BarChart data={data?.score_histogram || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,.12)" vertical={false} />
                <XAxis dataKey="range" {...axisProps} />
                <YAxis allowDecimals={false} {...axisProps} width={30} />
                <Tooltip {...tooltipStyle} />
                <Bar dataKey="count" name="Analyses" radius={[6, 6, 0, 0]}>
                  {(data?.score_histogram || []).map((b, i) => <Cell key={b.range} fill={i < 3 ? LEVEL_STYLES.LOW.color : i < 6 ? LEVEL_STYLES.MEDIUM.color : LEVEL_STYLES.HIGH.color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard loading={loading} icon={PieIcon} title="Warning signs by category" subtitle="Detections grouped by fraud category">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={(data?.category_frequency || []).map((c) => ({ ...c, name: categoryLabel(c.category) }))} dataKey="count" nameKey="name" outerRadius={100} stroke="none">
                  {(data?.category_frequency || []).map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}
                </Pie>
                <Tooltip {...tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
              </PieChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>
      )}
    </div>
  );
}

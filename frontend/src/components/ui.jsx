import { Link } from "react-router-dom";
import { AlertOctagon, Inbox, RefreshCw } from "lucide-react";
import { LEVEL_STYLES, SEVERITY_STYLES } from "../utils/format";

export function Logo({ compact = false }) {
  return (
    <Link to="/" className="flex items-center gap-2.5">
      <img src="/scamtrail.svg" alt="" className="h-8 w-8" />
      {!compact && (
        <span className="font-display text-lg font-bold tracking-tight text-ink dark:text-white">ScamTrail</span>
      )}
    </Link>
  );
}

export function Card({ className = "", children, ...rest }) {
  return (
    <div className={`glass p-5 ${className}`} {...rest}>
      {children}
    </div>
  );
}

export function SectionTitle({ icon: Icon, title, subtitle, action }) {
  return (
    <div className="mb-4 flex items-start justify-between gap-3">
      <div className="flex items-start gap-3">
        {Icon && (
          <div className="rounded-xl bg-brand-purple/10 p-2 text-brand-purple dark:text-brand-violet">
            <Icon className="h-5 w-5" />
          </div>
        )}
        <div>
          <h3 className="text-base font-semibold text-slate-900 dark:text-white">{title}</h3>
          {subtitle && <p className="muted text-sm">{subtitle}</p>}
        </div>
      </div>
      {action}
    </div>
  );
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white md:text-3xl">{title}</h1>
        {subtitle && <p className="muted mt-1 max-w-2xl text-sm">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

export function RiskBadge({ level, score }) {
  const s = LEVEL_STYLES[level] || LEVEL_STYLES.LOW;
  return (
    <span className={`chip ${s.chip}`}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: s.color }} />
      {level}
      {score !== undefined && <span className="opacity-70">· {score}</span>}
    </span>
  );
}

export function SeverityBadge({ severity }) {
  return <span className={`chip ${SEVERITY_STYLES[severity] || SEVERITY_STYLES.LOW}`}>{severity}</span>;
}

export function Skeleton({ className = "" }) {
  return <div className={`skeleton ${className}`} />;
}

export function EmptyState({ title, message, action, icon: Icon = Inbox }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
      <div className="mb-3 rounded-2xl bg-brand-purple/10 p-4 text-brand-purple">
        <Icon className="h-7 w-7" />
      </div>
      <h4 className="font-semibold text-slate-900 dark:text-white">{title}</h4>
      {message && <p className="muted mt-1 max-w-sm text-sm">{message}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({ error, onRetry }) {
  return (
    <div className="glass flex flex-col items-center gap-3 border-rose-500/30 p-8 text-center">
      <AlertOctagon className="h-8 w-8 text-rose-500" />
      <div>
        <p className="font-semibold text-slate-900 dark:text-white">Something went wrong</p>
        <p className="muted mt-1 max-w-md text-sm">{error?.message || String(error)}</p>
      </div>
      {onRetry && (
        <button className="btn-ghost" onClick={onRetry}>
          <RefreshCw className="h-4 w-4" /> Retry
        </button>
      )}
    </div>
  );
}

export function StatCard({ icon: Icon, label, value, hint, accent = "#b97f0a", loading }) {
  return (
    <div className="glass glass-hover relative overflow-hidden p-5">
      <div className="absolute inset-y-0 left-0 w-1" style={{ background: accent }} />
      <div className="flex items-center justify-between">
        <p className="muted text-xs font-semibold uppercase tracking-wider">{label}</p>
        {Icon && (
          <div className="rounded-lg p-2" style={{ background: `${accent}1f`, color: accent }}>
            <Icon className="h-4 w-4" />
          </div>
        )}
      </div>
      {loading ? (
        <Skeleton className="mt-3 h-9 w-20" />
      ) : (
        <p className="mt-2 font-display text-3xl font-bold text-slate-900 dark:text-white">{value}</p>
      )}
      {hint && <p className="muted mt-1 text-xs">{hint}</p>}
    </div>
  );
}

export function Spinner({ className = "h-4 w-4" }) {
  return <span className={`inline-block animate-spin rounded-full border-2 border-current border-t-transparent ${className}`} />;
}

/** Shown on Dashboard/Analytics: says how much of the stored data is synthetic demo examples. */
export function DataProvenance({ total, demo }) {
  if (total == null) return null;
  if (!total) return <p className="eyebrow">No analyses stored yet</p>;
  const allDemo = demo >= total;
  return (
    <p role="note" className={`rounded-sm border-l-4 px-3 py-2 text-sm ${demo ? "border-trail bg-trail/10" : "border-safe bg-safe/[0.08]"}`}>
      {allDemo
        ? <>All {total} records here are <strong>synthetic demonstration examples</strong> (Demo Mode), not real user analyses. Charts show how the dashboard works, not real-world fraud rates.</>
        : demo
          ? <>{demo} of {total} records are synthetic demonstration examples; the rest were analysed on this installation.</>
          : <>All {total} records were analysed on this installation.</>}
    </p>
  );
}

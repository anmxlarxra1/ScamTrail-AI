import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle, BadgeCheck, BrainCircuit, Building2, Calculator, CheckCircle2, ClipboardCopy, FileDown,
  IndianRupee, Info, Lightbulb, Quote, ScanSearch, ThumbsDown, ThumbsUp, Trash2, UserRound, XCircle, FileWarning,
} from "lucide-react";
import RiskGauge from "../components/RiskGauge";
import { Card, EmptyState, ErrorState, PageHeader, SectionTitle, SeverityBadge, Skeleton, Spinner } from "../components/ui";
import { useToast } from "../components/Toast";
import { api } from "../services/api";
import { categoryLabel, formatDate, pct, resultToText } from "../utils/format";

function IndicatorItem({ ind }) {
  return (
    <div className="rounded-xl border border-slate-200 p-4 dark:border-white/10">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-semibold text-slate-900 dark:text-white">
          <span className="muted mr-2 font-mono text-xs">{ind.rule_id}</span>{ind.rule_name}
        </p>
        <div className="flex items-center gap-2">
          <span className="chip bg-slate-500/10 text-slate-500">{categoryLabel(ind.category)}</span>
          <SeverityBadge severity={ind.severity} />
          <span className="muted text-xs" title="Rule risk weight">w={ind.risk_weight}</span>
        </div>
      </div>
      {ind.matched_text && (
        <p className="mt-3 rounded-lg border-l-4 border-rose-500 bg-rose-500/5 px-3 py-2 font-mono text-xs text-rose-700 dark:text-rose-300">
          Detected: "{ind.matched_text}"
        </p>
      )}
      <p className="mt-3 text-sm"><b className="text-slate-900 dark:text-white">Why this matters: </b><span className="muted">{ind.explanation}</span></p>
      <p className="mt-1.5 text-sm"><b className="text-slate-900 dark:text-white">What to do: </b><span className="muted">{ind.recommended_action}</span></p>
    </div>
  );
}

function WarningGroup({ icon, title, items, emptyText }) {
  return (
    <Card>
      <SectionTitle icon={icon} title={title} subtitle={`${items?.length || 0} warning(s)`} />
      {items?.length ? (
        <ul className="space-y-2 text-sm">
          {items.map((i) => (
            <li key={i.rule_id} className="flex gap-2"><AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />
              <span><b className="text-slate-900 dark:text-white">{i.rule_name}.</b> <span className="muted">{i.matched_text}</span></span></li>
          ))}
        </ul>
      ) : <p className="muted flex items-center gap-2 text-sm"><CheckCircle2 className="h-4 w-4 text-emerald-500" />{emptyText}</p>}
    </Card>
  );
}

function Feedback({ id }) {
  const { notify } = useToast();
  const [sent, setSent] = useState(null);
  const send = async (label, helpful) => {
    try {
      await api.feedback({ analysis_id: id, user_label: label, is_helpful: helpful });
      setSent(label);
      notify("Thanks! Your feedback was saved.", "success");
    } catch (e) {
      notify(e.message, "error");
    }
  };
  if (sent) return <p className="muted text-sm">Feedback recorded: <b>{sent}</b>. Thank you.</p>;
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="muted text-sm">What do you believe this posting is?</span>
      <button className="btn-ghost py-1.5" onClick={() => send("FRAUDULENT", true)}><ThumbsDown className="h-4 w-4" /> Scam</button>
      <button className="btn-ghost py-1.5" onClick={() => send("GENUINE", true)}><ThumbsUp className="h-4 w-4" /> Genuine</button>
      <button className="btn-ghost py-1.5" onClick={() => send("UNSURE", null)}>Not sure</button>
    </div>
  );
}

export default function Results() {
  const { id } = useParams();
  const { state } = useLocation();
  const navigate = useNavigate();
  const { notify } = useToast();
  const [r, setR] = useState(state?.result || null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(!state?.result);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    const ctrl = new AbortController();
    api.historyItem(id, { signal: ctrl.signal })
      .then((d) => { setR(d); setError(null); })
      .catch((e) => e.name !== "AbortError" && setError(e))
      .finally(() => setLoading(false));
    return () => ctrl.abort();
  }, [id]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(resultToText(r));
      notify("Report summary copied to clipboard.", "success");
    } catch {
      notify("Clipboard not available in this browser.", "error");
    }
  };
  const remove = async () => {
    if (!window.confirm("Delete this analysis permanently?")) return;
    setDeleting(true);
    try {
      await api.deleteHistory(id);
      notify("Analysis deleted.", "success");
      navigate("/history");
    } catch (e) {
      notify(e.message, "error");
      setDeleting(false);
    }
  };

  if (error?.status === 404) {
    return <Card><EmptyState icon={FileWarning} title="Report not found" message="This analysis may have been deleted."
      action={<Link className="btn-primary" to="/analyze">Analyze a posting</Link>} /></Card>;
  }
  if (error && !r) return <ErrorState error={error} />;
  if (loading || !r) {
    return <div className="space-y-4"><Skeleton className="h-10 w-72" /><div className="grid gap-4 lg:grid-cols-3"><Skeleton className="h-80" /><Skeleton className="h-80 lg:col-span-2" /></div></div>;
  }

  const bd = r.score_breakdown || {};
  const ml = r.ml_probability;

  return (
    <div className="animate-fade-up space-y-6">
      <PageHeader
        title="AI Detection Results"
        subtitle={`${r.job_title || "Untitled posting"}${r.company_name ? ` · ${r.company_name}` : ""} · Report #${r.id} · ${formatDate(r.created_at)} · ${r.scan_type} scan`}
        actions={<>
          <a className="btn-ghost" href={api.pdfUrl(r.id)} target="_blank" rel="noreferrer"><FileDown className="h-4 w-4" /> PDF report</a>
          <button className="btn-ghost" onClick={copy}><ClipboardCopy className="h-4 w-4" /> Copy</button>
          <button className="btn-danger" onClick={remove} disabled={deleting}>{deleting ? <Spinner /> : <Trash2 className="h-4 w-4" />} Delete</button>
          <Link className="btn-primary" to="/analyze"><ScanSearch className="h-4 w-4" /> Analyze another</Link>
        </>}
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="flex flex-col items-center justify-center text-center">
          <RiskGauge score={r.risk_score} />
          <p className="muted mt-2 max-w-xs text-xs">0–29 Low · 30–59 Medium · 60–100 High. An estimate, not proof of fraud.</p>
        </Card>

        <Card className="lg:col-span-2">
          <SectionTitle icon={BrainCircuit} title="What the AI found" subtitle="Model confidence, heuristic risk and verified evidence are reported separately." />
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl bg-brand-purple/10 p-4">
              <p className="label">Model fraud probability</p>
              <p className="font-display text-3xl font-bold text-slate-900 dark:text-white">{ml == null ? "n/a" : pct(ml, 1)}</p>
              <div className="mt-2 h-1.5 rounded-full bg-slate-200 dark:bg-white/10">
                <div className="h-1.5 rounded-full bg-gradient-to-r from-brand-purple to-brand-blue" style={{ width: `${(ml || 0) * 100}%` }} />
              </div>
            </div>
            <div className="rounded-xl bg-brand-blue/10 p-4">
              <p className="label">Model prediction</p>
              <p className={`font-display text-2xl font-bold ${r.prediction === "FRAUDULENT" ? "text-rose-500" : r.prediction === "GENUINE" ? "text-emerald-500" : "text-slate-500"}`}>{r.prediction}</p>
              <p className="muted mt-1 truncate font-mono text-[10px]" title={r.model_version}>{r.model_version}</p>
            </div>
            <div className="rounded-xl bg-amber-500/10 p-4">
              <p className="label">Rule-based warning signs</p>
              <p className="font-display text-3xl font-bold text-slate-900 dark:text-white">{r.detected_indicators.length}</p>
              <p className="muted text-xs">Verified evidence: none (text-only analysis)</p>
            </div>
          </div>
          <ul className="mt-4 space-y-2 text-sm">
            {r.explanation.slice(0, 4).map((e, i) => <li key={i} className="flex gap-2"><Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-blue" /><span>{e}</span></li>)}
          </ul>
          {r.ml_fraud_terms?.length > 0 && (
            <div className="mt-4">
              <p className="label">Words that pushed the model towards "fraudulent"</p>
              <div className="flex flex-wrap gap-1.5">
                {r.ml_fraud_terms.map((t) => <span key={t.term} className="chip bg-rose-500/10 font-mono text-rose-600 dark:text-rose-400">{t.term}</span>)}
                {r.ml_genuine_terms?.slice(0, 5).map((t) => <span key={t.term} className="chip bg-emerald-500/10 font-mono text-emerald-600 dark:text-emerald-400" title="Pushed towards genuine">{t.term}</span>)}
              </div>
            </div>
          )}
        </Card>
      </div>

      <Card>
        <SectionTitle icon={AlertTriangle} title="Detected suspicious indicators" subtitle="Each warning sign, the text that triggered it, and what it means" />
        {r.detected_indicators.length ? (
          <div className="grid gap-3 lg:grid-cols-2">{r.detected_indicators.map((i) => <IndicatorItem key={i.rule_id} ind={i} />)}</div>
        ) : (
          <EmptyState icon={BadgeCheck} title="No rule-based warning signs detected"
            message="That's a good sign, but not a guarantee. Scams can be well written. Verify the company before sharing documents or paying anything." />
        )}
      </Card>

      {r.suspicious_phrases?.length > 0 && (
        <Card>
          <SectionTitle icon={Quote} title="Suspicious phrases extracted from the posting" />
          <div className="flex flex-col gap-2">
            {r.suspicious_phrases.map((p, i) => <p key={i} className="rounded-lg bg-slate-100 px-3 py-2 font-mono text-xs dark:bg-white/5">"{p}"</p>)}
          </div>
        </Card>
      )}

      <div className="grid gap-6 md:grid-cols-3">
        <WarningGroup icon={UserRound} title="Recruiter & company warnings" items={r.recruiter_warnings} emptyText="No recruiter warnings." />
        <WarningGroup icon={IndianRupee} title="Salary warnings" items={r.salary_warnings} emptyText="No salary warnings." />
        <WarningGroup icon={FileWarning} title="Application requirement warnings" items={r.application_warnings} emptyText="No application warnings." />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <SectionTitle icon={Building2} title="Company credibility indicators" subtitle="Informational only: these never lower the score" />
          <ul className="space-y-2.5 text-sm">
            {(r.company_credibility || []).map((c) => (
              <li key={c.signal} className="flex gap-2">
                {c.positive ? <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-500" /> : <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-500" />}
                <span><b className="text-slate-900 dark:text-white">{c.signal}.</b> <span className="muted">{c.detail}</span></span>
              </li>
            ))}
          </ul>
        </Card>
        <Card>
          <SectionTitle icon={Lightbulb} title="Recommendations for you" />
          <ol className="space-y-2.5 text-sm">
            {r.recommendations.map((x, i) => (
              <li key={i} className="flex gap-3">
                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-purple/15 text-[11px] font-bold text-brand-purple">{i + 1}</span>
                <span>{x}</span>
              </li>
            ))}
          </ol>
        </Card>
      </div>

      <Card>
        <SectionTitle icon={Calculator} title="How this score was calculated" />
        <p className="rounded-lg bg-slate-100 p-3 font-mono text-xs dark:bg-white/5">{bd.formula}</p>
        <div className="mt-3 flex flex-wrap gap-2 text-xs">
          <span className="chip bg-brand-purple/10 text-brand-purple">ML component: {bd.ml_component ?? "n/a"} (weight {bd.ml_weight})</span>
          {Object.entries(bd.category_components || {}).map(([k, v]) => (
            <span key={k} className="chip bg-amber-500/10 text-amber-600 dark:text-amber-400">{categoryLabel(k)}: {v}</span>
          ))}
          <span className="chip bg-slate-500/10 text-slate-600 dark:text-slate-300">Combined: {bd.combined_score}</span>
        </div>
        <p className="muted mt-4 text-xs">{r.evidence_note}</p>
      </Card>

      <div className="flex flex-col gap-4 rounded-2xl border border-slate-200 p-5 dark:border-white/10 md:flex-row md:items-center md:justify-between">
        <Feedback id={r.id} />
      </div>
      <p className="muted rounded-2xl border border-amber-500/30 bg-amber-500/5 p-4 text-xs"><b>Disclaimer:</b> {r.disclaimer}</p>
    </div>
  );
}

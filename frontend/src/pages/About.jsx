import { AlertTriangle, BrainCircuit, Calculator, Database, Gauge, Lock, ListChecks, ShieldQuestion } from "lucide-react";
import { Card, PageHeader, SectionTitle, SeverityBadge, Skeleton } from "../components/ui";
import { useApi } from "../hooks/useApi";
import { api } from "../services/api";
import { categoryLabel, formatDate, pct } from "../utils/format";

function Metric({ label, value }) {
  return (
    <div className="rounded-xl bg-slate-100 p-3 dark:bg-white/5">
      <p className="label">{label}</p>
      <p className="font-display text-2xl font-bold text-slate-900 dark:text-white">{value}</p>
    </div>
  );
}

export default function About() {
  const metrics = useApi((o) => api.modelMetrics(o));
  const rules = useApi((o) => api.rules(o));
  const m = metrics.data?.metrics;
  const tm = m?.test_metrics;
  const cm = tm?.confusion_matrix;

  return (
    <div className="animate-fade-up space-y-6">
      <PageHeader title="About & Methodology" subtitle="How ScamShield AI works, what it analyses, how the score is calculated, and where its limits are." />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <SectionTitle icon={ShieldQuestion} title="Why job fraud detection matters" />
          <div className="muted space-y-3 text-sm">
            <p>Students and job seekers in India are routinely targeted with fake jobs and internships: "registration fees", refundable deposits,
              paid training, Telegram task scams and fake offer letters that harvest Aadhaar, PAN and bank details.</p>
            <p>Losses are financial (fees and deposits), personal (identity theft, loans taken in the victim's name) and emotional. Many victims are first-time
              job seekers who cannot easily tell a real offer from a scam. ScamShield gives them a fast, explainable second opinion <i>before</i> they pay or share anything.</p>
          </div>
        </Card>
        <Card>
          <SectionTitle icon={Database} title="What data is analysed" />
          <ul className="muted list-disc space-y-1.5 pl-5 text-sm">
            <li>Job text: title, description, requirements, benefits, interview process.</li>
            <li>Recruiter details: email domain (free vs corporate), WhatsApp/Telegram-only contact.</li>
            <li>Salary claims, parsed and normalised to ₹/month (hourly, daily, weekly, LPA).</li>
            <li>Application requirements: fees, deposits, kits, documents, OTPs, UPI payments.</li>
            <li>Links: shorteners, raw IPs, free site builders, suspicious TLDs, domain mismatch.</li>
          </ul>
          <p className="muted mt-3 text-xs">Nothing is verified against external registries. All signals come from the text you provide.</p>
        </Card>
      </div>

      <Card>
        <SectionTitle icon={BrainCircuit} title="How the ML model works" subtitle="Live values from the trained model's metrics.json" />
        <div className="grid gap-6 lg:grid-cols-2">
          <ol className="muted list-decimal space-y-1.5 pl-5 text-sm">
            <li>Load the public <b>EMSCAD</b> dataset (Employment Scam Aegean Dataset, Univ. of the Aegean): 17,880 real postings, 866 fraudulent.</li>
            <li>Clean with Pandas: fill missing fields, drop empty and conflicting rows, remove exact duplicates (prevents train/test leakage).</li>
            <li>Normalise text: strip HTML, lowercase, replace URLs, emails, phone numbers and money amounts with tokens.</li>
            <li>Stratified 80/20 train/test split with a fixed seed (42).</li>
            <li>TF-IDF (word 1–2 grams, sublinear TF) fitted <b>only on training data</b> inside a scikit-learn Pipeline.</li>
            <li>Logistic Regression with <code>class_weight="balanced"</code>; C tuned by 5-fold CV on the training set.</li>
            <li>Evaluate once on the untouched test set; save model (Joblib) and metrics (JSON); FastAPI loads it at startup.</li>
          </ol>
          <div>
            {metrics.loading ? <Skeleton className="h-56" /> : !m ? (
              <p className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 text-sm">No trained model metrics found. Run <code>python train_model.py</code> in the backend.</p>
            ) : (
              <>
                {m.is_synthetic && <p className="mb-3 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-sm text-rose-600">This model was trained on the SYNTHETIC demo dataset. Its metrics are NOT real-world validation.</p>}
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <Metric label="Accuracy" value={pct(tm.accuracy, 1)} />
                  <Metric label="Precision (fraud)" value={pct(tm.precision, 1)} />
                  <Metric label="Recall (fraud)" value={pct(tm.recall, 1)} />
                  <Metric label="F1-score" value={pct(tm.f1_score, 1)} />
                  <Metric label="ROC-AUC" value={tm.roc_auc?.toFixed(3) ?? "-"} />
                  <Metric label="PR-AUC" value={tm.pr_auc?.toFixed(3) ?? "-"} />
                </div>
                {cm && (
                  <div className="mt-4 grid grid-cols-[auto_1fr_1fr] gap-1 text-center text-xs">
                    <span /><span className="muted">Pred. genuine</span><span className="muted">Pred. fraud</span>
                    <span className="muted pr-2 text-right">Actual genuine</span>
                    <span className="rounded-lg bg-emerald-500/15 p-2 font-bold">{cm.true_negative}</span>
                    <span className="rounded-lg bg-amber-500/15 p-2 font-bold">{cm.false_positive}</span>
                    <span className="muted pr-2 text-right">Actual fraud</span>
                    <span className="rounded-lg bg-rose-500/15 p-2 font-bold">{cm.false_negative}</span>
                    <span className="rounded-lg bg-emerald-500/15 p-2 font-bold">{cm.true_positive}</span>
                  </div>
                )}
                <p className="muted mt-3 text-xs">
                  {m.dataset_name} · train {m.train_rows?.toLocaleString()} / test {m.test_rows?.toLocaleString()} rows · {m.cleaning?.duplicates_removed} duplicates removed ·
                  best C={m.cross_validation?.best_params?.clf__C} (CV F1 {m.cross_validation?.best_cv_f1}) · trained {formatDate(m.trained_at)} · scikit-learn {m.sklearn_version}
                </p>
                <p className="muted mt-2 font-mono text-[10px]">{m.model_version}</p>
              </>
            )}
          </div>
        </div>
        {m?.top_fraud_terms && (
          <div className="mt-5">
            <p className="label">Terms most associated with fraud in the training data</p>
            <div className="flex flex-wrap gap-1.5">{m.top_fraud_terms.slice(0, 20).map((t) => <span key={t.term} className="chip bg-rose-500/10 font-mono text-rose-600 dark:text-rose-400">{t.term}</span>)}</div>
          </div>
        )}
      </Card>

      <Card>
        <SectionTitle icon={Calculator} title="How risk scoring works" />
        <p className="rounded-xl bg-slate-100 p-4 text-center font-mono text-sm dark:bg-white/5">
          score = 100 × [ 1 − (1 − a·p<sub>ml</sub>) × Π<sub>c</sub> (1 − w<sub>c</sub>) ]
        </p>
        <div className="muted mt-4 grid gap-4 text-sm md:grid-cols-3">
          <p><b className="text-slate-900 dark:text-white">p<sub>ml</sub></b>: the model's fraud probability. <b className="text-slate-900 dark:text-white">a</b> = {rules.data?.scoring?.ml_weight ?? 0.5}, so the model alone contributes at most {Math.round((rules.data?.scoring?.ml_weight ?? 0.5) * 100)} points.</p>
          <p><b className="text-slate-900 dark:text-white">w<sub>c</sub></b>: the weight of the <i>strongest</i> rule fired in category c. Several payment rules (fee + deposit) count once, so the same signal is never double-counted.</p>
          <p>Noisy-OR combination: each independent kind of evidence raises the risk, and the score can never exceed 100. Levels: <b>LOW 0–29</b>, <b>MEDIUM 30–59</b>, <b>HIGH 60–100</b>.</p>
        </div>
        <p className="muted mt-3 text-xs">Weights live in <code>backend/app/config/scoring_config.json</code> and <code>fraud_rules.json</code>. Positive credibility signals are shown but never lower the score, so scammers can't game it by adding a corporate-looking website.</p>
      </Card>

      <Card>
        <SectionTitle icon={ListChecks} title="Configured fraud rules" subtitle={`${rules.data?.rules?.length ?? "…"} India-specific rules`} />
        {rules.loading ? <Skeleton className="h-64" /> : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[700px] text-sm">
              <thead className="text-left text-xs uppercase text-slate-500"><tr><th className="py-2 pr-3">ID</th><th className="py-2 pr-3">Rule</th><th className="py-2 pr-3">Category</th><th className="py-2 pr-3">Severity</th><th className="py-2">Weight</th></tr></thead>
              <tbody className="divide-y divide-slate-200 dark:divide-white/5">
                {(rules.data?.rules || []).map((r) => (
                  <tr key={r.id} title={r.description}>
                    <td className="py-2 pr-3 font-mono text-xs">{r.id}</td>
                    <td className="py-2 pr-3"><span className="text-slate-900 dark:text-white">{r.name}</span><span className="muted block text-xs">{r.description}</span></td>
                    <td className="muted py-2 pr-3 text-xs">{categoryLabel(r.category)}</td>
                    <td className="py-2 pr-3"><SeverityBadge severity={r.severity} /></td>
                    <td className="py-2 font-mono text-xs">{r.weight}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <SectionTitle icon={AlertTriangle} title="Model limitations" />
          <ul className="muted list-disc space-y-1.5 pl-5 text-sm">
            <li>EMSCAD postings are from 2012–2014 and mostly outside India. The model has not been validated on Indian postings; India-specific patterns rely on the rule engine.</li>
            <li>The probability comes from class-balanced training, so it is a relative score, not the real-world chance that a posting is a scam.</li>
            <li>The rules are regex and heuristic based: they can miss cleverly worded scams and flag legitimate postings (e.g. small firms using Gmail).</li>
            <li>The 35 demo examples are synthetic and were written by the developers. Results on them are a sanity check, not evidence of accuracy.</li>
            <li>No external verification (company registry, domain age, recruiter identity) is performed.</li>
            <li>A LOW score never guarantees a posting is genuine.</li>
          </ul>
        </Card>
        <Card>
          <SectionTitle icon={Lock} title="Privacy & security" />
          <ul className="muted list-disc space-y-1.5 pl-5 text-sm">
            <li>Aadhaar, PAN, card, bank-account, IFSC and OTP numbers are redacted <b>before</b> anything is saved.</li>
            <li>Recruiter emails and phones are stored masked (r*****@gmail.com, ******3210); reports and exports show only masked values.</li>
            <li>All database access uses SQLAlchemy ORM parameterised queries; no raw SQL is exposed to users.</li>
            <li>Input length limits, CSV type/size/row validation and CSV formula-injection protection on export.</li>
            <li>API keys are read only from <code>.env</code>; none are hard-coded. Data stays on your machine (SQLite) unless you configure an LLM.</li>
          </ul>
        </Card>
      </div>

      <Card className="flex items-start gap-3">
        <Gauge className="mt-0.5 h-5 w-5 shrink-0 text-brand-purple" />
        <p className="muted text-sm">ScamShield AI was built for <b>Track 01 – AI for Trust & Security, PS 01: Intelligent Detection of Fraudulent Job & Internship Opportunities</b>.
          It is a decision-support tool. Final judgment should always include independent verification through official company channels.</p>
      </Card>
    </div>
  );
}

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight, BarChart3, Bot, BrainCircuit, ClipboardPaste, FileDown, Fingerprint, Gauge, History,
  IndianRupee, Layers, Lock, Moon, ScanSearch, ShieldCheck, Sparkles, Sun, Upload, Workflow,
} from "lucide-react";
import { Logo } from "../components/ui";
import { useTheme } from "../hooks/useTheme";
import { api } from "../services/api";
import { pct } from "../utils/format";

const STEPS = [
  { icon: ClipboardPaste, title: "Paste or fill in", text: "Paste the full job advert for a Quick Scan, or enter recruiter, salary and company details for a Detailed Scan." },
  { icon: BrainCircuit, title: "AI model reads it", text: "A TF-IDF + Logistic Regression model trained on 17,000+ real labelled postings scores how fraud-like the wording is." },
  { icon: Fingerprint, title: "Rules check red flags", text: "20 India-specific rules look for fees, OTP or Aadhaar requests, personal UPI payments, task scams and more." },
  { icon: Gauge, title: "Explainable report", text: "Get a 0–100 risk score, every warning sign in plain English, the exact suspicious phrases and what to do next." },
];

const FEATURES = [
  { icon: IndianRupee, title: "India-specific fraud rules", text: "Registration fees, security deposits, UPI payments, Aadhaar/PAN/OTP requests, WhatsApp-only hiring and task scams." },
  { icon: BrainCircuit, title: "Real ML model", text: "Trained and evaluated on the public EMSCAD dataset with a held-out test set. No invented accuracy numbers." },
  { icon: Layers, title: "Hybrid, transparent scoring", text: "A documented noisy-OR formula combines model probability with rule evidence without double-counting." },
  { icon: Upload, title: "Bulk CSV analysis", text: "Drag and drop a CSV of postings and score hundreds at once." },
  { icon: History, title: "History & reports", text: "Search, filter, export CSV and download a PDF report for any analysis." },
  { icon: BarChart3, title: "Live analytics", text: "Risk distribution, daily trends and the most common fraud indicators, straight from the database." },
  { icon: Bot, title: "Safety assistant", text: "Ask how to verify a recruiter or whether a request is suspicious. It uses an LLM only if you configure one." },
  { icon: Lock, title: "Privacy by design", text: "Aadhaar, PAN, card and OTP numbers are redacted before storage, and recruiter contacts are masked." },
];

export default function Landing() {
  const { theme, toggle } = useTheme();
  const [metrics, setMetrics] = useState(null);
  const [stats, setStats] = useState(null);

  useEffect(() => {
    api.modelMetrics().then(setMetrics).catch(() => {});
    api.dashboard().then(setStats).catch(() => {});
  }, []);

  const m = metrics?.metrics;
  const tm = m?.test_metrics;

  return (
    <div className="app-bg min-h-screen overflow-x-hidden">
      <header className="sticky top-0 z-30 border-b border-slate-200/60 bg-slate-50/70 backdrop-blur-xl dark:border-white/5 dark:bg-navy-950/70">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 md:px-8">
          <Logo />
          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 dark:text-slate-300 md:flex">
            <a href="#how" className="hover:text-brand-purple">How it works</a>
            <a href="#features" className="hover:text-brand-purple">Features</a>
            <a href="#ai" className="hover:text-brand-purple">AI technology</a>
            <Link to="/about" className="hover:text-brand-purple">Methodology</Link>
          </nav>
          <div className="flex items-center gap-2">
            <button className="btn-ghost p-2" onClick={toggle} aria-label="Toggle theme">
              {theme === "dark" ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>
            <Link to="/dashboard" className="btn-ghost hidden sm:inline-flex">Dashboard</Link>
            <Link to="/scamtrail" className="btn-primary">Try ScamTrail</Link>
          </div>
        </div>
      </header>

      {/* HERO */}
      <section className="grid-pattern relative">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 pb-20 pt-16 md:px-8 lg:grid-cols-2 lg:pt-24">
          <div className="animate-fade-up">
            <span className="chip mb-5 bg-brand-purple/10 text-brand-purple ring-1 ring-brand-purple/25 dark:text-brand-violet">
              <Sparkles className="h-3.5 w-3.5" /> AI for Trust & Security
            </span>
            <h1 className="text-4xl font-bold leading-[1.08] text-slate-900 dark:text-white sm:text-5xl lg:text-6xl">
              Don't Let Fake Opportunities <span className="gradient-text">Steal Your Future.</span>
            </h1>
            <p className="muted mt-6 max-w-xl text-lg">
              ScamShield AI checks job and internship postings for signs of fraud before you apply. It combines a machine-learning
              model trained on real postings with India-specific red-flag detection, and explains every warning in simple English.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/scamtrail" className="btn-primary px-6 py-3 text-base">
                <ScanSearch className="h-5 w-5" /> Check a post or recruiter chat <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/analyze" className="btn-ghost px-6 py-3 text-base">Classic analyzer</Link>
            </div>
            <p className="muted mt-6 flex items-center gap-2 text-xs">
              <ShieldCheck className="h-4 w-4 text-emerald-500" />
              A risk score is an estimate, not proof. Always verify employers independently.
            </p>
          </div>

          {/* Hero visual: illustrative sample, clearly labelled */}
          <div className="relative mx-auto w-full max-w-md animate-float">
            <div className="absolute -inset-6 rounded-[2rem] bg-gradient-to-br from-brand-purple/30 to-brand-cyan/20 blur-3xl" />
            <div className="glass relative p-6 dark:bg-navy-900/70">
              <div className="mb-4 flex items-center justify-between">
                <span className="text-sm font-semibold text-slate-900 dark:text-white">Sample report</span>
                <span className="chip bg-slate-500/10 text-slate-500">Illustrative · synthetic posting</span>
              </div>
              <div className="flex items-center gap-5">
                <div className="relative flex h-28 w-28 items-center justify-center rounded-full"
                  style={{ background: "conic-gradient(#ef4444 0 92%, rgba(148,163,184,.15) 92% 100%)" }}>
                  <div className="flex h-[88px] w-[88px] flex-col items-center justify-center rounded-full bg-white dark:bg-navy-900">
                    <span className="font-display text-3xl font-bold text-slate-900 dark:text-white">92</span>
                    <span className="text-[10px] font-bold text-rose-500">HIGH RISK</span>
                  </div>
                </div>
                <div className="space-y-1.5 text-sm">
                  <p className="font-semibold text-slate-900 dark:text-white">Back Office Executive</p>
                  <p className="muted text-xs">Detected warning signs</p>
                  {["Registration fee requested", "Payment to personal UPI", "Guaranteed selection"].map((x) => (
                    <p key={x} className="flex items-center gap-1.5 text-xs"><span className="h-1.5 w-1.5 rounded-full bg-rose-500" />{x}</p>
                  ))}
                </div>
              </div>
              <div className="mt-5 rounded-xl border border-rose-500/20 bg-rose-500/5 p-3 text-xs">
                <p className="font-mono text-rose-500">"Training fee of ₹1,500 must be paid before joining."</p>
                <p className="muted mt-1.5">Employers pay for the training of their own staff. A job that first requires you to pay is usually a scam.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* REAL NUMBERS ONLY */}
      {(tm || stats) && (
        <section className="mx-auto max-w-7xl px-4 md:px-8">
          <div className="glass grid gap-6 p-6 sm:grid-cols-2 lg:grid-cols-4">
            {m && (
              <div>
                <p className="font-display text-3xl font-bold text-slate-900 dark:text-white">
                  {(m.cleaning?.rows_loaded ?? 0).toLocaleString("en-IN")}
                </p>
                <p className="muted text-sm">real labelled postings in the training dataset ({m.cleaning?.class_counts?.fraudulent?.toLocaleString("en-IN")} fraudulent after cleaning)</p>
              </div>
            )}
            {tm && (
              <>
                <div>
                  <p className="font-display text-3xl font-bold gradient-text">{pct(tm.roc_auc, 1)}</p>
                  <p className="muted text-sm">ROC-AUC on {tm.n_samples.toLocaleString("en-IN")} held-out test postings</p>
                </div>
                <div>
                  <p className="font-display text-3xl font-bold text-slate-900 dark:text-white">{pct(tm.recall, 0)} / {pct(tm.precision, 0)}</p>
                  <p className="muted text-sm">recall / precision for the fraudulent class (test set)</p>
                </div>
              </>
            )}
            {stats && (
              <div>
                <p className="font-display text-3xl font-bold text-slate-900 dark:text-white">{stats.total_analyzed.toLocaleString("en-IN")}</p>
                <p className="muted text-sm">postings analysed on this installation ({stats.high_risk} high risk)</p>
              </div>
            )}
            <p className="muted text-xs sm:col-span-2 lg:col-span-4">
              Model figures come from <code>metrics.json</code>, produced by the training script on the public EMSCAD dataset. The dataset is from 2012–2014, mostly
              non-Indian postings; India-specific scams are covered by the rule engine. Installation figures come from your local database.
            </p>
          </div>
        </section>
      )}

      {/* HOW IT WORKS */}
      <section id="how" className="mx-auto max-w-7xl scroll-mt-20 px-4 py-20 md:px-8">
        <div className="mb-10 text-center">
          <h2 className="text-3xl font-bold text-slate-900 dark:text-white md:text-4xl">How it works</h2>
          <p className="muted mx-auto mt-3 max-w-2xl">From a pasted advert to an explainable risk report in a few seconds.</p>
        </div>
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          {STEPS.map(({ icon: Icon, title, text }, i) => (
            <div key={title} className="glass glass-hover relative p-6">
              <span className="absolute right-5 top-4 font-display text-4xl font-bold text-slate-200 dark:text-white/5">0{i + 1}</span>
              <div className="mb-4 inline-flex rounded-xl bg-gradient-to-br from-brand-purple to-brand-blue p-2.5 text-white shadow-lg shadow-indigo-500/30">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="font-semibold text-slate-900 dark:text-white">{title}</h3>
              <p className="muted mt-2 text-sm">{text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* FEATURES */}
      <section id="features" className="mx-auto max-w-7xl scroll-mt-20 px-4 pb-20 md:px-8">
        <div className="mb-10 text-center">
          <h2 className="text-3xl font-bold text-slate-900 dark:text-white md:text-4xl">Built for students and job seekers</h2>
          <p className="muted mx-auto mt-3 max-w-2xl">Everything needed to evaluate a recruitment opportunity, in one place.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <div key={title} className="glass glass-hover p-5">
              <Icon className="mb-3 h-6 w-6 text-brand-purple dark:text-brand-violet" />
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{title}</h3>
              <p className="muted mt-1.5 text-sm">{text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* AI TECHNOLOGY */}
      <section id="ai" className="mx-auto max-w-7xl scroll-mt-20 px-4 pb-24 md:px-8">
        <div className="glass grid gap-10 overflow-hidden p-8 md:p-12 lg:grid-cols-2">
          <div>
            <span className="chip mb-4 bg-brand-blue/10 text-brand-blue"><Workflow className="h-3.5 w-3.5" /> AI technology</span>
            <h2 className="text-3xl font-bold text-slate-900 dark:text-white">A hybrid engine you can explain to anyone</h2>
            <p className="muted mt-4">
              Black-box scores are hard to trust. ScamShield shows its working: the model's probability, which words pushed it towards
              "fraudulent", each rule that fired with the matched sentence, and the exact formula that produced the final score.
            </p>
            <ul className="mt-6 space-y-3 text-sm">
              {[
                ["NLP pipeline", "Text cleaning, normalisation, TF-IDF over word unigrams and bigrams."],
                ["Classifier", "Class-balanced Logistic Regression, tuned with 5-fold cross-validation on training data only."],
                ["Rule engine", "20 configurable JSON rules with severity, weight, explanation and recommended action."],
                ["Scoring", "score = 100 × [1 − (1 − 0.5·p) × Π(1 − wᶜ)], so related signals are never double-counted."],
              ].map(([k, v]) => (
                <li key={k} className="flex gap-3">
                  <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-gradient-to-r from-brand-purple to-brand-cyan" />
                  <span><b className="text-slate-900 dark:text-white">{k}.</b> <span className="muted">{v}</span></span>
                </li>
              ))}
            </ul>
            <Link to="/about" className="btn-ghost mt-8">Read the full methodology <ArrowRight className="h-4 w-4" /></Link>
          </div>
          <div className="relative flex items-center justify-center">
            <div className="grid w-full max-w-sm gap-3 font-mono text-xs">
              {[
                ["Job posting text", "from-slate-500/20 to-slate-500/5"],
                ["Normalise · TF-IDF", "from-brand-blue/25 to-brand-blue/5"],
                ["Logistic Regression → p", "from-brand-purple/25 to-brand-purple/5"],
                ["20 India-specific rules → wᶜ", "from-brand-cyan/25 to-brand-cyan/5"],
                ["Noisy-OR score 0–100", "from-rose-500/25 to-rose-500/5"],
              ].map(([t, g], i) => (
                <div key={t} className={`rounded-xl border border-slate-200 bg-gradient-to-r ${g} px-4 py-3 text-slate-800 dark:border-white/10 dark:text-slate-100`}
                  style={{ marginLeft: `${i * 10}px` }}>
                  {t}
                </div>
              ))}
              <FileDown className="mx-auto mt-2 h-6 w-6 text-brand-purple" />
              <p className="muted text-center">Explainable report · PDF · CSV</p>
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 dark:border-white/5">
        <div className="mx-auto flex max-w-7xl flex-col gap-6 px-4 py-10 md:flex-row md:items-start md:justify-between md:px-8">
          <div className="max-w-sm">
            <Logo />
            <p className="muted mt-3 text-sm">Intelligent Job & Internship Fraud Detection System. Built for Track 01 – AI for Trust & Security (PS 01).</p>
          </div>
          <div className="max-w-xl text-xs text-slate-500 dark:text-slate-400">
            <p className="mb-2 font-semibold text-slate-700 dark:text-slate-300">Disclaimer</p>
            <p>
              ScamShield AI provides automated risk estimates based on text patterns. It does not verify companies or recruiters and cannot
              guarantee that any posting is genuine or fraudulent. Do not paste your own Aadhaar, PAN, bank or OTP details. If you have been
              defrauded, call the National Cyber Crime Helpline <b>1930</b> or report at cybercrime.gov.in.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}

import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  ClipboardList, FileSpreadsheet, FlaskConical, Lock, ScanSearch, ShieldAlert, Upload, X, Zap,
} from "lucide-react";
import { Card, PageHeader, RiskBadge, SectionTitle, Spinner } from "../components/ui";
import { useToast } from "../components/Toast";
import { api } from "../services/api";

const EMPTY = {
  job_title: "", company_name: "", company_website: "", recruiter_name: "", recruiter_email: "", recruiter_phone: "",
  job_text: "", salary_offered: "", job_location: "", employment_type: "", experience_required: "", application_fee: "",
  interview_process: "", application_url: "", additional_requirements: "",
};
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/;
const URL_RE = /^(https?:\/\/)?([\w.-]+\.[A-Za-z]{2,}|\d{1,3}(\.\d{1,3}){3})(:\d+)?(\/\S*)?$/i;
const PHONE_RE = /^[+()\d\s-]{6,20}$/;
const MAX_TEXT = 20000;
const GROUP_LABELS = {
  fraudulent: "Fraudulent (synthetic)", genuine: "Genuine (synthetic)", internship: "Internships",
  entry_level_swe: "Entry-level SWE", work_from_home: "Work-from-home", ambiguous: "Ambiguous (mixed signals)",
};

export function validate(mode, f) {
  const e = {};
  if (mode === "quick") {
    if (f.job_text.trim().length < 30) e.job_text = "Paste the complete job posting (at least 30 characters).";
  } else {
    if (!f.job_title.trim()) e.job_title = "Job title is required.";
    if (f.job_text.trim().length < 20) e.job_text = "Job description is required (at least 20 characters).";
    if (f.recruiter_email && !EMAIL_RE.test(f.recruiter_email.trim())) e.recruiter_email = "Enter a valid email address.";
    if (f.recruiter_phone && !PHONE_RE.test(f.recruiter_phone.trim())) e.recruiter_phone = "Digits, spaces, +, - and ( ) only.";
    if (f.company_website && !URL_RE.test(f.company_website.trim())) e.company_website = "Enter a valid URL.";
    if (f.application_url && !URL_RE.test(f.application_url.trim())) e.application_url = "Enter a valid URL.";
  }
  if (f.job_text.length > MAX_TEXT) e.job_text = `Text is too long (max ${MAX_TEXT.toLocaleString()} characters).`;
  return e;
}

function Field({ label, name, form, setForm, errors, placeholder, type = "text", textarea, rows = 3, hint, list }) {
  const id = `f-${name}`;
  const common = {
    id, name, value: form[name], placeholder,
    onChange: (ev) => setForm((f) => ({ ...f, [name]: ev.target.value })),
    className: `input ${errors[name] ? "border-rose-500 focus:border-rose-500 focus:ring-rose-500/20" : ""}`,
    "aria-invalid": Boolean(errors[name]),
  };
  return (
    <div>
      <label htmlFor={id} className="label">{label}</label>
      {textarea ? <textarea rows={rows} {...common} /> : <input type={type} list={list} {...common} />}
      {errors[name] ? <p className="mt-1 text-xs text-rose-500">{errors[name]}</p> : hint && <p className="muted mt-1 text-xs">{hint}</p>}
    </div>
  );
}

function BulkUpload() {
  const { notify } = useToast();
  const [file, setFile] = useState(null);
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState(null);
  const input = useRef();

  const pick = (f) => {
    if (!f) return;
    if (!f.name.toLowerCase().endsWith(".csv")) return notify("Only .csv files are supported.", "error");
    if (f.size > 5 * 1024 * 1024) return notify("File is larger than 5 MB.", "error");
    setFile(f);
    setRes(null);
  };
  const run = async () => {
    setBusy(true);
    try {
      const r = await api.bulk(file);
      setRes(r);
      notify(`Analysed ${r.analyzed} postings${r.failed ? `, ${r.failed} failed` : ""}.`, r.failed ? "info" : "success");
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]); }}
        onClick={() => input.current?.click()}
        onKeyDown={(e) => e.key === "Enter" && input.current?.click()}
        role="button" tabIndex={0}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-10 text-center transition ${
          drag ? "border-brand-purple bg-brand-purple/10" : "border-slate-300 hover:border-brand-purple/60 dark:border-white/15"}`}>
        <Upload className="mb-3 h-8 w-8 text-brand-purple" />
        <p className="font-semibold text-slate-900 dark:text-white">{file ? file.name : "Drag & drop a CSV file here, or click to browse"}</p>
        <p className="muted mt-1 text-xs">
          Needs a text column named <code>job_description</code>, <code>description</code>, <code>text</code> or <code>job_text</code>. Optional: job_title,
          company_name, salary_offered, recruiter_email, application_url, application_fee… Max 5 MB, 500 rows.
        </p>
        <input ref={input} type="file" accept=".csv,text/csv" hidden onChange={(e) => pick(e.target.files?.[0])} />
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <button className="btn-primary" disabled={!file || busy} onClick={run}>
          {busy ? <Spinner /> : <FileSpreadsheet className="h-4 w-4" />} Analyse CSV
        </button>
        {file && <button className="btn-ghost" onClick={() => { setFile(null); setRes(null); }}><X className="h-4 w-4" /> Clear</button>}
        <span className="muted text-xs">Sample file: <code>backend/data/demo/demo_bulk_upload.csv</code> (synthetic)</span>
      </div>

      {res && (
        <div className="glass overflow-hidden">
          <div className="flex flex-wrap gap-4 border-b border-slate-200 p-4 text-sm dark:border-white/10">
            <span><b>{res.analyzed}</b> analysed</span>
            <span className="text-rose-500"><b>{res.summary.HIGH}</b> high</span>
            <span className="text-amber-500"><b>{res.summary.MEDIUM}</b> medium</span>
            <span className="text-emerald-500"><b>{res.summary.LOW}</b> low</span>
            {res.failed > 0 && <span className="text-rose-500"><b>{res.failed}</b> failed</span>}
          </div>
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-slate-100 text-left text-xs uppercase text-slate-500 dark:bg-navy-800 dark:text-slate-400">
                <tr><th className="px-4 py-2">Row</th><th className="px-4 py-2">Job</th><th className="px-4 py-2">Risk</th><th className="px-4 py-2">Signs</th><th /></tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-white/5">
                {res.results.map((r) => (
                  <tr key={r.row}>
                    <td className="px-4 py-2 muted">{r.row}</td>
                    <td className="px-4 py-2">{r.error ? <span className="text-rose-500">{r.error}</span> : <>{r.job_title}<span className="muted"> {r.company_name && `· ${r.company_name}`}</span></>}</td>
                    <td className="px-4 py-2">{r.risk_level && <RiskBadge level={r.risk_level} score={r.risk_score} />}</td>
                    <td className="px-4 py-2">{r.error ? "" : r.indicator_count}</td>
                    <td className="px-4 py-2 text-right">{r.id && <Link className="text-brand-purple hover:underline" to={`/results/${r.id}`}>Report</Link>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

export default function Analyzer() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { notify } = useToast();
  const [mode, setMode] = useState("quick");
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const [demo, setDemo] = useState([]);
  const [showDemo, setShowDemo] = useState(params.get("demo") === "1");

  useEffect(() => {
    api.demoExamples().then((d) => setDemo(d.examples)).catch(() => {});
  }, []);

  const grouped = useMemo(() => demo.reduce((acc, e) => ((acc[e.group] ||= []).push(e), acc), {}), [demo]);

  const fillDemo = (e) => {
    const next = { ...EMPTY };
    Object.keys(EMPTY).forEach((k) => (next[k] = e[k] || ""));
    if (mode === "quick") {
      next.job_text = [e.job_title, e.company_name && `Company: ${e.company_name}`, e.salary_offered && `Salary: ${e.salary_offered}`,
        e.job_text, e.additional_requirements, e.recruiter_email && `Contact: ${e.recruiter_email}`, e.application_url && `Apply: ${e.application_url}`]
        .filter(Boolean).join("\n");
    }
    setForm(next);
    setErrors({});
    notify(`Loaded synthetic example ${e.id} (${e.label}).`, "info", 2500);
  };

  const submit = async (ev) => {
    ev.preventDefault();
    const e = validate(mode, form);
    setErrors(e);
    if (Object.keys(e).length) return notify("Please fix the highlighted fields.", "error");
    setBusy(true);
    try {
      const payload = mode === "quick" ? { scan_type: "quick", job_text: form.job_text } : { scan_type: "detailed", ...form };
      const result = await api.analyze(payload);
      notify(`Analysis complete: ${result.risk_level} risk (${result.risk_score}/100).`, "success");
      navigate(`/results/${result.id}`, { state: { result } });
    } catch (err) {
      notify(err.message, "error");
      if (err.errors?.length) {
        const fe = {};
        err.errors.forEach((x) => x.field && (fe[x.field] = x.message));
        setErrors(fe);
      }
    } finally {
      setBusy(false);
    }
  };

  const tabs = [
    { id: "quick", label: "Quick Scan", icon: Zap, desc: "Paste the complete posting" },
    { id: "detailed", label: "Detailed Scan", icon: ClipboardList, desc: "Structured job & recruiter info" },
    { id: "bulk", label: "Bulk CSV", icon: FileSpreadsheet, desc: "Analyse many postings" },
  ];
  const fp = { form, setForm, errors };

  return (
    <div className="animate-fade-up">
      <PageHeader title="Job Fraud Analyzer" subtitle="Check a job or internship posting for signs of fraud. Choose how you want to provide it."
        actions={mode !== "bulk" && (
          <button className="btn-ghost" onClick={() => setShowDemo((s) => !s)}><FlaskConical className="h-4 w-4" /> Demo examples</button>
        )} />

      <div className="mb-5 grid gap-3 sm:grid-cols-3">
        {tabs.map(({ id, label, icon: Icon, desc }) => (
          <button key={id} onClick={() => { setMode(id); setErrors({}); }}
            className={`glass flex items-center gap-3 p-4 text-left transition ${mode === id ? "ring-2 ring-brand-purple" : "hover:border-brand-purple/40"}`}>
            <div className={`rounded-xl p-2.5 ${mode === id ? "bg-gradient-to-br from-brand-purple to-brand-blue text-white" : "bg-brand-purple/10 text-brand-purple"}`}>
              <Icon className="h-5 w-5" />
            </div>
            <div><p className="font-semibold text-slate-900 dark:text-white">{label}</p><p className="muted text-xs">{desc}</p></div>
          </button>
        ))}
      </div>

      <div className="mb-5 flex items-start gap-3 rounded-2xl border border-amber-500/30 bg-amber-500/5 p-4 text-sm">
        <Lock className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />
        <p><b className="text-amber-600 dark:text-amber-400">Privacy:</b> don't paste <i>your own</i> Aadhaar, PAN, bank, card or OTP details. ScamShield
          redacts such numbers before saving and masks recruiter email/phone, but it's safest not to include them.</p>
      </div>

      {showDemo && mode !== "bulk" && (
        <Card className="mb-5">
          <SectionTitle icon={FlaskConical} title="Demo Mode: synthetic examples"
            subtitle="All examples are fictional and clearly labelled. Click one to fill the form."
            action={<button className="muted" onClick={() => setShowDemo(false)} aria-label="Close"><X className="h-4 w-4" /></button>} />
          {demo.length === 0 ? <p className="muted text-sm">Demo examples unavailable (is the backend running?).</p> : (
            <div className="space-y-3">
              {Object.entries(grouped).map(([g, items]) => (
                <div key={g}>
                  <p className="label">{GROUP_LABELS[g] || g}</p>
                  <div className="flex flex-wrap gap-2">
                    {items.map((e) => (
                      <button key={e.id} onClick={() => fillDemo(e)} title={e.job_title}
                        className={`chip cursor-pointer py-1 ring-1 transition hover:brightness-125 ${e.label === "FRAUDULENT"
                          ? "bg-rose-500/10 text-rose-600 ring-rose-500/20 dark:text-rose-400" : "bg-emerald-500/10 text-emerald-600 ring-emerald-500/20 dark:text-emerald-400"}`}>
                        {e.id} · {e.job_title.length > 28 ? `${e.job_title.slice(0, 28)}…` : e.job_title}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      {mode === "bulk" ? <Card><BulkUpload /></Card> : (
        <form onSubmit={submit} noValidate>
          <Card>
            {mode === "quick" ? (
              <div>
                <Field label="Complete job posting *" name="job_text" textarea rows={14} {...fp}
                  placeholder={"Paste the entire job advertisement here: title, company, description, salary, contact details, how to apply...\n\nExample: \"Urgent hiring! Data entry work from home. Earn ₹45,000/month. Pay ₹999 registration fee to confirm your seat. WhatsApp only.\""}
                  hint={`${form.job_text.length.toLocaleString()} / ${MAX_TEXT.toLocaleString()} characters`} />
              </div>
            ) : (
              <div className="space-y-6">
                <div>
                  <p className="mb-3 text-sm font-semibold text-slate-900 dark:text-white">Job details</p>
                  <div className="grid gap-4 md:grid-cols-2">
                    <Field label="Job title *" name="job_title" placeholder="e.g. Data Science Intern" {...fp} />
                    <Field label="Company name" name="company_name" placeholder="e.g. Nimbus Analytics Pvt Ltd" {...fp} />
                    <Field label="Company website" name="company_website" placeholder="https://company.com" {...fp} />
                    <Field label="Job location" name="job_location" placeholder="e.g. Pune / Remote" {...fp} />
                    <Field label="Salary offered" name="salary_offered" placeholder="e.g. ₹25,000 per month or 6 LPA" {...fp} />
                    <Field label="Employment type" name="employment_type" placeholder="Full-time / Internship / Part-time" list="emp-types" {...fp} />
                    <Field label="Experience required" name="experience_required" placeholder="e.g. Fresher, 0-2 years" {...fp} />
                    <Field label="Application fee" name="application_fee" placeholder="Leave empty or 'None' if no fee" {...fp} />
                  </div>
                  <datalist id="emp-types">{["Full-time", "Part-time", "Internship", "Contract", "Freelance"].map((x) => <option key={x} value={x} />)}</datalist>
                </div>
                <div>
                  <p className="mb-3 text-sm font-semibold text-slate-900 dark:text-white">Recruiter information</p>
                  <div className="grid gap-4 md:grid-cols-3">
                    <Field label="Recruiter name" name="recruiter_name" {...fp} />
                    <Field label="Recruiter email" name="recruiter_email" type="email" placeholder="hr@company.com" {...fp} />
                    <Field label="Recruiter phone" name="recruiter_phone" placeholder="+91 ..." {...fp} />
                  </div>
                </div>
                <div className="grid gap-4 md:grid-cols-2">
                  <Field label="Job description *" name="job_text" textarea rows={7} {...fp} placeholder="Responsibilities, requirements, benefits..." />
                  <div className="space-y-4">
                    <Field label="Interview process" name="interview_process" textarea rows={2} placeholder="e.g. Coding test + 2 interviews, or 'No interview'" {...fp} />
                    <Field label="Application URL" name="application_url" placeholder="https://..." {...fp} />
                  </div>
                </div>
                <Field label="Additional requirements" name="additional_requirements" textarea rows={2} placeholder="Documents requested, payments, devices, etc." {...fp} />
              </div>
            )}
            <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-5 dark:border-white/10">
              <p className="muted flex items-center gap-2 text-xs"><ShieldAlert className="h-4 w-4" /> The result is a risk estimate, not proof.</p>
              <div className="flex gap-2">
                <button type="button" className="btn-ghost" onClick={() => { setForm(EMPTY); setErrors({}); }}>Clear</button>
                <button type="submit" className="btn-primary px-6" disabled={busy}>
                  {busy ? <><Spinner /> Analysing...</> : <><ScanSearch className="h-4 w-4" /> Analyze posting</>}
                </button>
              </div>
            </div>
          </Card>
        </form>
      )}
    </div>
  );
}

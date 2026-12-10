import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, HelpCircle, ImageUp, PlayCircle, Radar, ShieldAlert } from "lucide-react";
import { api } from "../services/api";
import { Card, PageHeader, Spinner } from "../components/ui";

const STAGES = [
  ["advert", "Advert"], ["first_contact", "First contact"], ["screening", "Screening"],
  ["offer", "Offer"], ["payment_or_data_request", "Money / ID request"], ["post_payment", "After payment"],
];
const VERDICT = {
  likely_scam: { label: "Likely scam", cls: "bg-red-600 text-white", icon: ShieldAlert },
  suspicious: { label: "Suspicious", cls: "bg-amber-500 text-black", icon: AlertTriangle },
  likely_legit: { label: "Likely legitimate", cls: "bg-emerald-600 text-white", icon: CheckCircle2 },
  insufficient_info: { label: "Not enough information", cls: "bg-slate-500 text-white", icon: HelpCircle },
};
const TACTIC_LABEL = {
  fee_or_deposit: "Fee or deposit", personal_payment_channel: "Personal payment channel",
  identity_data_request: "ID / bank / OTP request", unrealistic_pay: "Unrealistic pay",
  no_real_selection: "No real selection", urgency: "Pressure / urgency", channel_shift: "Moves to private chat",
  unverifiable_identity: "Unverifiable recruiter", task_topup: "Pay-to-earn tasks",
  certificate_for_money: "Certificate for money", vague_role: "Vague role",
};
// Demo inputs written for the UI (NOT taken from any evaluation set).
const EXAMPLES = [
  { name: "Hinglish WhatsApp chat", type: "chat", text:
    "[Recruiter]: Hello, aapka CV Naukri pe dekha, back office ke liye select ho gaye ho.\n[Candidate]: Interview kab hai?\n[Recruiter]: Interview ki zarurat nahi, HR ne approve kar diya. Ab WhatsApp pe baat karte hain.\n[Recruiter]: Offer letter ke liye verification charge 1800 lagega, aaj shaam tak bhej do." },
  { name: "Internship posting", type: "job_post", text:
    "Remote Data Science Internship (1 month). Certificate + LOR guaranteed for every participant. Learn at your own pace with recorded videos. Program fee Rs 1,999. Seats closing tonight!" },
  { name: "Genuine startup offer", type: "chat", text:
    "[Recruiter]: Hi Meghna, thanks for the two technical rounds. We'd like to offer you the backend intern role, 20k/month, onsite in Pune.\n[Candidate]: Is there any fee or deposit?\n[Recruiter]: None at all. The offer letter will come from our company email and you can verify the role on our careers page." },
];

function highlight(text, tactics) {
  const quotes = (tactics || []).map((t) => t.evidence).filter(Boolean);
  if (!quotes.length) return [text];
  const lower = text.toLowerCase();
  const marks = [];
  quotes.forEach((q) => {
    const i = lower.indexOf(q.toLowerCase());
    if (i >= 0) marks.push([i, i + q.length]);
  });
  marks.sort((a, b) => a[0] - b[0]);
  const out = [];
  let pos = 0;
  marks.forEach(([s, e], k) => {
    if (s < pos) return;
    out.push(text.slice(pos, s));
    out.push(<mark key={k} className="rounded bg-red-200 px-0.5 text-red-900 dark:bg-red-900/60 dark:text-red-100">{text.slice(s, e)}</mark>);
    pos = e;
  });
  out.push(text.slice(pos));
  return out;
}

function StageBar({ stage }) {
  const idx = STAGES.findIndex(([k]) => k === stage);
  return (
    <ol className="flex flex-wrap gap-1" aria-label="Scam journey stage">
      {STAGES.map(([k, label], i) => (
        <li key={k} aria-current={i === idx ? "step" : undefined}
          className={`rounded-full px-3 py-1 text-xs font-medium ${i === idx ? "bg-violet-600 text-white"
            : i < idx ? "bg-violet-200 text-violet-900 dark:bg-violet-900/50 dark:text-violet-100" : "bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-300"}`}>
          {label}
        </li>
      ))}
    </ol>
  );
}


const SYS_LABEL = { A: "Original ScamShield", B: "Qwen3.5-4B (untrained)", C: "ScamTrail (Adaption-trained)" };
const ROWS = [
  ["Real job postings (EMSCAD) F1", (r) => r.T1_llm?.f1], ["Real postings recall", (r) => r.T1_llm?.recall],
  ["Real postings false-positive rate", (r) => r.T1_llm?.fpr], ["Hinglish + Hindi F1", (r) => r.T3?.f1],
  ["Unseen scam type (task scams) F1", (r) => r.T4?.f1], ["Warned before money request", (r) => r.early_warning?.rate],
];

function ResultsPanel() {
  const [res, setRes] = useState(null);
  useEffect(() => { api.scamtrailResults().then(setRes).catch(() => setRes(null)); }, []);
  if (!res) return null;
  const systems = ["A", "B", "C"].filter((s) => res[s]);
  const fmt = (v) => (v == null ? "–" : `${Math.round(v * 100)}%`);
  return (
    <Card>
      <h2 className="mb-1 font-semibold">Measured results (frozen test sets)</h2>
      <p className="mb-3 text-xs text-slate-500">Real-world numbers come from EMSCAD postings never seen in training. Other sets are synthetic or third-party; see intel/results/RESULTS.md.</p>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead><tr><th className="py-1 text-left">Metric</th>{systems.map((s) => <th key={s} className="px-2 text-right">{SYS_LABEL[s]}</th>)}</tr></thead>
          <tbody>{ROWS.map(([label, get]) => (
            <tr key={label} className="border-t dark:border-slate-700"><td className="py-1">{label}</td>
              {systems.map((s) => <td key={s} className="px-2 text-right font-mono">{fmt(get(res[s]))}</td>)}</tr>
          ))}</tbody>
        </table>
      </div>
      {res.dataset && (
        <p className="mt-3 text-xs text-slate-600 dark:text-slate-300">
          Training data: {res.dataset.unique_rows} rows ({res.dataset.by_source._emscad_partial + (res.dataset.by_source.emscad_v2_adapted || 0)} real EMSCAD postings
          transformed with Adaption Adaptive Data, the rest generated with Invent-a-Dataset) · languages: {Object.entries(res.dataset.languages).map(([k, v]) => `${k} ${v}`).join(", ")}
          · {res.dataset.adaption_credits_used} Adaption credits · trained with AutoScientist.
        </p>
      )}
    </Card>
  );
}

export default function ScamTrail() {
  const [type, setType] = useState("chat");
  const [text, setText] = useState(EXAMPLES[0].text);
  const [status, setStatus] = useState(null);
  const [result, setResult] = useState(null);
  const [baseline, setBaseline] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [ocr, setOcr] = useState("");

  async function onImage(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (!file.type.startsWith("image/") || file.size > 8 * 1024 * 1024) { setError("Please choose an image under 8 MB."); return; }
    setError(""); setOcr("Reading text from the screenshot (English + Hindi)…");
    try {
      const { createWorker } = await import("tesseract.js"); // lazy: only loaded when used
      const worker = await createWorker(["eng", "hin"]);
      const { data } = await worker.recognize(file);
      await worker.terminate();
      const t = (data.text || "").replace(/\n{3,}/g, "\n\n").trim();
      if (!t) { setOcr(""); setError("No readable text found in the image."); return; }
      setText(t); setType("chat"); setResult(null); setTimeline([]); setBaseline(null);
      setOcr("Text extracted. Check it, add [Recruiter]: / [Candidate]: labels if helpful, then analyse.");
    } catch { setOcr(""); setError("Could not read the image. Paste the text instead."); }
  }
  const lines = useMemo(() => text.split("\n").filter((l) => l.trim()), [text]);

  useEffect(() => { api.scamtrailStatus().then(setStatus).catch(() => setStatus({ available: false })); }, []);

  async function runBaseline() {
    try {
      const b = await api.analyze({ scan_type: "quick", job_text: text, save: false });
      setBaseline(b);
    } catch { setBaseline(null); }
  }

  async function analyse() {
    setBusy(true); setError(""); setTimeline([]); setResult(null);
    try {
      const [r] = await Promise.all([api.scamtrail({ artifact_type: type, text }), runBaseline()]);
      setResult(r);
    } catch (e) { setError(e.message || "Analysis failed"); }
    setBusy(false);
  }

  async function replay() {
    setBusy(true); setError(""); setResult(null); setTimeline([]);
    runBaseline();
    try {
      for (let k = 1; k <= lines.length; k++) {
        const r = await api.scamtrail({ artifact_type: "chat", text, upto_turn: k });
        setTimeline((t) => [...t, { k, r }]);
        if (k === lines.length) setResult(r);
      }
    } catch (e) { setError(e.message || "Replay failed"); }
    setBusy(false);
  }

  const firstWarning = timeline.find(({ r }) => ["likely_scam", "suspicious"].includes(r.verdict));
  const firstMoney = result && result.stage && lines.findIndex((l) => /(fee|charge|deposit|pay|bhej|UPI|Aadhaar|PAN|OTP|rupe|Rs|₹)/i.test(l));
  const V = result ? VERDICT[result.verdict] : null;

  return (
    <div className="space-y-6">
      <PageHeader title="ScamTrail: early-warning analysis"
        subtitle="Our own model, trained with Adaption, reads a job post or a recruiter chat (English, Hinglish, Hindi), quotes the exact lines that give a scam away and warns you before the money request." />
      <Card>
        <div className="mb-3 flex flex-wrap items-center gap-2 text-sm">
          <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 ${status?.available ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-900"}`}>
            <Radar className="h-3.5 w-3.5" /> {status?.available ? `Model online: ${status.label}` : "Model server offline (start intel/serve.sh)"}
          </span>
          {EXAMPLES.map((ex) => (
            <button key={ex.name} className="btn-ghost py-1 text-xs" onClick={() => { setType(ex.type); setText(ex.text); setResult(null); setTimeline([]); setBaseline(null); }}>{ex.name}</button>
          ))}
        </div>
        <label className="mb-1 block text-sm font-medium" htmlFor="st-type">What are you checking?</label>
        <select id="st-type" className="input mb-3 w-full sm:w-64" value={type} onChange={(e) => setType(e.target.value)}>
          <option value="job_post">Job / internship posting</option><option value="chat">Recruiter chat (one message per line)</option>
          <option value="offer_letter">Offer letter</option><option value="email">Email</option><option value="sms">SMS</option>
        </select>
        <label className="mb-1 block text-sm font-medium" htmlFor="st-text">Paste the text</label>
        <textarea id="st-text" className="input min-h-[160px] w-full font-mono text-sm" value={text} onChange={(e) => setText(e.target.value)} />
        <div className="mt-3 flex flex-wrap gap-2">
          <button className="btn-primary" disabled={busy || text.trim().length < 10} onClick={analyse}>{busy ? <Spinner /> : <ShieldAlert className="h-4 w-4" />} Analyse</button>
          <label className="btn-ghost cursor-pointer">
            <ImageUp className="h-4 w-4" /> Screenshot
            <input type="file" accept="image/*" className="sr-only" onChange={onImage} aria-label="Upload a screenshot to extract text" />
          </label>
          {type === "chat" && lines.length > 1 && (
            <button className="btn-ghost" disabled={busy} onClick={replay}><PlayCircle className="h-4 w-4" /> Replay message by message</button>
          )}
        </div>
        {ocr && <p className="mt-3 text-sm text-slate-600 dark:text-slate-300" aria-live="polite">{ocr}</p>}
        {error && <p role="alert" className="mt-3 text-sm text-red-600">{error}</p>}
        <p className="mt-3 text-xs text-slate-500">Runs on our own model on this server. Text is not sent to third-party AI services; stored history is redacted.</p>
      </Card>

      {timeline.length > 0 && (
        <Card>
          <h2 className="mb-2 font-semibold">Early warning replay</h2>
          <ol className="space-y-2">
            {lines.map((l, i) => {
              const step = timeline.find((t) => t.k === i + 1);
              const v = step && VERDICT[step.r.verdict];
              return (
                <li key={i} className="flex items-start gap-3 text-sm">
                  <span className={`mt-0.5 w-36 shrink-0 rounded px-2 py-0.5 text-center text-xs ${v ? v.cls : "bg-slate-100 dark:bg-slate-800"}`}>{v ? v.label : "…"}</span>
                  <span className="font-mono">{l}</span>
                </li>
              );
            })}
          </ol>
          {firstWarning && (
            <p className="mt-3 text-sm font-medium">
              First warning after message {firstWarning.k}
              {firstMoney > 0 && firstWarning.k <= firstMoney ? `, before the money/ID request in message ${firstMoney + 1}.` : "."}
            </p>
          )}
        </Card>
      )}

      {result?.status === "ok" && V && (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-2 space-y-4">
            <div className="flex flex-wrap items-center gap-3">
              <span className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-sm font-semibold ${V.cls}`}><V.icon className="h-4 w-4" />{V.label}</span>
              {result.risk_score != null && <span className="text-sm">Risk {result.risk_score}/100</span>}
              <span className="text-xs text-slate-500">Language: {result.language} · {result.latency_s}s</span>
            </div>
            <StageBar stage={result.stage} />
            {result.next_step_warning && <p className="rounded bg-violet-50 p-3 text-sm dark:bg-violet-950/40"><strong>What usually comes next:</strong> {result.next_step_warning}</p>}
            <div>
              <h3 className="mb-1 text-sm font-semibold">Evidence (exact quotes from your text)</h3>
              <p className="whitespace-pre-wrap rounded border p-3 font-mono text-sm dark:border-slate-700">{highlight(text, result.tactics)}</p>
              <ul className="mt-2 flex flex-wrap gap-2">
                {result.tactics.map((t, i) => <li key={i} className="rounded-full bg-red-100 px-2 py-0.5 text-xs text-red-900 dark:bg-red-900/50 dark:text-red-100">{TACTIC_LABEL[t.tactic] || t.tactic}</li>)}
              </ul>
              {result.evidence_dropped_ungrounded > 0 && <p className="mt-1 text-xs text-slate-500">{result.evidence_dropped_ungrounded} model claim(s) hidden because the quote was not found in your text.</p>}
            </div>
            <p className="text-sm">{result.explanation}</p>
            <dl className="grid gap-2 rounded border p-3 text-xs dark:border-slate-700 sm:grid-cols-3">
              <div><dt className="font-semibold text-red-700 dark:text-red-300">Verified in your text</dt><dd>Highlighted quotes; each one is checked to appear word-for-word.</dd></div>
              <div><dt className="font-semibold text-violet-700 dark:text-violet-300">Model judgement</dt><dd>Verdict, stage, risk and explanation: an estimate, not proof.</dd></div>
              <div><dt className="font-semibold text-slate-700 dark:text-slate-300">Not verified</dt><dd>Company names, emails and domains are not checked against registries. Verify them yourself.</dd></div>
            </dl>
            <p className="rounded bg-emerald-50 p-3 text-sm dark:bg-emerald-950/40"><strong>Safe next step:</strong> {result.next_safe_action}</p>
            {result.rule_floor?.applied && <p className="text-xs text-amber-700">Safety rule raised this to “Suspicious”: {result.rule_floor.rules.map((r) => r.name).join(", ")}.</p>}
          </Card>
          <Card>
            <h3 className="mb-2 font-semibold">Compared with the original ScamShield</h3>
            {baseline ? (
              <div className="space-y-1 text-sm">
                <p>Keyword rules + TF-IDF model: <strong>{baseline.risk_level}</strong> ({baseline.risk_score}/100)</p>
                <p className="text-xs text-slate-500">Rules fired: {baseline.detected_indicators.map((i) => i.rule_id).join(", ") || "none"}</p>
              </div>
            ) : <p className="text-sm text-slate-500">Baseline not available.</p>}
            <p className="mt-4 text-xs text-slate-500">Estimates, not proof. Always verify the employer independently. Report fraud at cybercrime.gov.in or call 1930.</p>
          </Card>
        </div>
      )}
      <ResultsPanel />
      {result?.status === "model_output_invalid" && <Card><p className="text-sm">The model could not produce a valid analysis for this text. Try the original Job Analyzer.</p></Card>}
    </div>
  );
}

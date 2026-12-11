import { useEffect, useMemo, useState } from "react";
import { ImageUp, PencilLine, PlayCircle, Radar, ScanSearch } from "lucide-react";
import { api } from "../services/api";
import { Spinner } from "../components/ui";
import { ChatView, RiskMeter, StageTrail, TACTIC_LABEL, VerdictBadge, parseChat } from "../components/trail";

// Demo inputs written for the UI (NOT taken from any evaluation set).
const EXAMPLES = [
  { name: "Hinglish WhatsApp chat", type: "chat", text:
    "[Recruiter]: Hello, aapka CV Naukri pe dekha, back office ke liye select ho gaye ho.\n[Candidate]: Interview kab hai?\n[Recruiter]: Interview ki zarurat nahi, HR ne approve kar diya. Ab WhatsApp pe baat karte hain.\n[Recruiter]: Offer letter ke liye verification charge 1800 lagega, aaj shaam tak bhej do." },
  { name: "Internship posting", type: "job_post", text:
    "Remote Data Science Internship (1 month). Certificate + LOR guaranteed for every participant. Learn at your own pace with recorded videos. Program fee Rs 1,999. Seats closing tonight!" },
  { name: "Genuine startup offer", type: "chat", text:
    "[Recruiter]: Hi Meghna, thanks for the two technical rounds. We'd like to offer you the backend intern role, 20k/month, onsite in Pune.\n[Candidate]: Is there any fee or deposit?\n[Recruiter]: None at all. The offer letter will come from our company email and you can verify the role on our careers page." },
  { name: "Too little to judge", type: "sms", text: "Hi, we saw your resume. Are you interested in a part time job? Reply YES." },
];
const TYPES = [["job_post", "Job / internship post"], ["chat", "Recruiter chat"], ["offer_letter", "Offer letter"], ["email", "Email"], ["sms", "SMS"]];

const SYS_LABEL = { A: "Original keyword + ML", B: "Qwen3.5-4B (untrained)", C: "+ Adaption LoRA", D: "ScamTrail (deployed hybrid)" };
const ROWS = [
  ["Real postings (EMSCAD) F1", (r) => r.T1_llm?.f1], ["Real postings recall", (r) => r.T1_llm?.recall],
  ["Real postings false-positive rate", (r) => r.T1_llm?.fpr], ["Hinglish + Hindi F1", (r) => r.T3?.f1],
  ["Unseen scam type (task scams) F1", (r) => r.T4?.f1], ["Warned before money request", (r) => r.early_warning?.rate],
];

function ResultsPanel() {
  const [res, setRes] = useState(null);
  useEffect(() => { api.scamtrailResults().then(setRes).catch(() => setRes(null)); }, []);
  if (!res) return null;
  const systems = ["A", "B", "C", "D"].filter((s) => res[s]);
  const fmt = (v) => (v == null ? "–" : `${Math.round(v * 100)}%`);
  return (
    <section className="glass p-5">
      <p className="eyebrow">Measured results · frozen test sets</p>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full min-w-[520px] text-sm">
          <thead><tr className="border-b border-ink/20 text-left dark:border-white/15"><th className="py-1.5 font-medium">Metric</th>{systems.map((s) => <th key={s} className="px-2 text-right font-medium">{SYS_LABEL[s]}</th>)}</tr></thead>
          <tbody>{ROWS.map(([label, get]) => (
            <tr key={label} className="border-b border-paper-line dark:border-navy-700"><td className="py-1.5">{label}</td>
              {systems.map((s) => <td key={s} className="px-2 text-right font-mono tabular-nums">{fmt(get(res[s]))}</td>)}</tr>
          ))}</tbody>
        </table>
      </div>
      {res.dataset && (
        <p className="muted mt-3 text-xs">
          Training data: {res.dataset.unique_rows} rows ({res.dataset.by_source._emscad_partial + (res.dataset.by_source.emscad_v2_adapted || 0)} real EMSCAD postings via Adaption Adaptive Data, the rest via Invent-a-Dataset) ·
          {" "}{Object.entries(res.dataset.languages).map(([k, v]) => `${k} ${v}`).join(", ")} · {res.dataset.adaption_credits_used} Adaption credits · trained with AutoScientist.
          EMSCAD rows are real; chat and Hinglish test sets are synthetic.
        </p>
      )}
    </section>
  );
}

export default function ScamTrail() {
  const [type, setType] = useState("chat");
  const [text, setText] = useState(EXAMPLES[0].text);
  const [status, setStatus] = useState(null);
  const [result, setResult] = useState(null);
  const [baseline, setBaseline] = useState(null);
  const [flags, setFlags] = useState({});
  const [progress, setProgress] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [ocr, setOcr] = useState("");
  const [editing, setEditing] = useState(true);
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (!busy) { setElapsed(0); return undefined; }
    const t0 = Date.now();
    const id = setInterval(() => setElapsed(Math.round((Date.now() - t0) / 1000)), 500);
    return () => clearInterval(id);
  }, [busy]);
  const lines = useMemo(() => parseChat(text), [text]);
  const moneyLine = useMemo(() => lines.findIndex((l) => /(fee|charge|deposit|pay|bhej|UPI|Aadhaar|PAN|OTP|₹|Rs\.?\s?\d|rupe|शुल्क|रुपये)/i.test(l.body)) + 1, [lines]);

  useEffect(() => {
    let alive = true, timer;
    const poll = () => api.scamtrailStatus().then((st) => { if (alive) { setStatus(st); if (!st.available) timer = setTimeout(poll, 15000); } })
      .catch(() => { if (alive) { setStatus({ available: false }); timer = setTimeout(poll, 15000); } });
    poll();
    return () => { alive = false; clearTimeout(timer); };
  }, []);
  const expected = status?.expected_seconds || 12;

  function reset(nextText, nextType) {
    if (nextText != null) setText(nextText);
    if (nextType) setType(nextType);
    setResult(null); setBaseline(null); setFlags({}); setError(""); setEditing(true);
  }

  async function runBaseline() {
    try { setBaseline(await api.analyze({ scan_type: "quick", job_text: text, save: false })); } catch { setBaseline(null); }
  }

  const offlineMsg = "The ScamTrail model is starting or offline. On the free cloud host a cold start takes a few minutes; this page re-checks automatically. The classic analyzer works meanwhile.";
  const explain = (e, fallback) => (e.status === 503 ? offlineMsg : e.status === 429 ? e.message : e.message || fallback);

  async function analyse() {
    setBusy(true); setError(""); setFlags({}); setResult(null); setProgress("Reading the whole text…");
    try {
      const [r] = await Promise.all([api.scamtrail({ artifact_type: type, text }), runBaseline()]);
      setResult(r); setEditing(false);
    } catch (e) { setError(explain(e, "Analysis failed")); }
    setBusy(false); setProgress("");
  }

  async function replay() {
    setBusy(true); setError(""); setResult(null); setFlags({}); setEditing(false);
    runBaseline();
    try {
      for (let k = 1; k <= lines.length; k++) {
        setProgress(`Reading message ${k} of ${lines.length}, without seeing later ones…`);
        const r = await api.scamtrail({ artifact_type: "chat", text, upto_turn: k });
        setFlags((f) => ({ ...f, [k]: r.verdict }));
        setResult(r);
      }
    } catch (e) { setError(explain(e, "Replay failed")); setEditing(true); }
    setBusy(false); setProgress("");
  }

  async function onImage(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (!file.type.startsWith("image/") || file.size > 8 * 1024 * 1024) { setError("Please choose an image under 8 MB."); return; }
    setError(""); setOcr("Reading text from the screenshot (English + Hindi)…");
    try {
      const { createWorker } = await import("tesseract.js"); // loaded only when used
      const worker = await createWorker(["eng", "hin"]);
      const { data } = await worker.recognize(file);
      await worker.terminate();
      const t = (data.text || "").replace(/\n{3,}/g, "\n\n").trim();
      if (!t) { setOcr(""); setError("No readable text found in the image."); return; }
      reset(t, "chat");
      setOcr("Text extracted. Check it (add [Recruiter]: / [Candidate]: labels if helpful), then analyse.");
    } catch { setOcr(""); setError("Could not read the image. Paste the text instead."); }
  }

  const firstWarn = Object.entries(flags).map(([k, v]) => [Number(k), v]).sort((a, b) => a[0] - b[0])
    .find(([, v]) => v === "suspicious" || v === "likely_scam");

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">Early-warning analysis</p>
          <h1 className="mt-1 text-3xl font-bold">Check a job post or recruiter chat</h1>
          <p className="muted mt-1 max-w-2xl text-sm">Our own model, trained with Adaption, reads English, Hinglish and Hindi, quotes the exact lines that give a scam away, and shows how far the conversation has gone.</p>
        </div>
        <span className={`inline-flex items-center gap-1.5 rounded-sm px-2 py-1 font-mono text-[11px] ${status?.available ? "bg-safe/10 text-safe" : "bg-trail/15 text-trail-deep"}`}>
          <Radar className="h-3.5 w-3.5" /> {status == null ? "checking model…" : status.available ? status.label : "model starting or offline · retrying"}
        </span>
      </header>

      <div className="grid gap-6 xl:grid-cols-[1.15fr_1fr]">
        <section className="glass flex flex-col" aria-label="Text to check">
          <div className="flex flex-wrap items-center gap-2 border-b border-paper-line px-4 py-3 dark:border-navy-700">
            <span className="eyebrow mr-1">Try</span>
            {EXAMPLES.map((ex) => (
              <button key={ex.name} className="rounded-sm border border-ink/15 px-2 py-1 text-xs hover:border-ink/40 dark:border-white/15" onClick={() => reset(ex.text, ex.type)} disabled={busy}>{ex.name}</button>
            ))}
          </div>
          <div className="flex-1 p-4">
            {editing ? (
              <>
                <div className="mb-3 flex flex-wrap items-center gap-2">
                  <label htmlFor="st-type" className="sr-only">What are you checking?</label>
                  <select id="st-type" className="input !w-auto" value={type} onChange={(e) => setType(e.target.value)}>
                    {TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                  </select>
                  <label className="btn-ghost cursor-pointer">
                    <ImageUp className="h-4 w-4" /> Screenshot
                    <input type="file" accept="image/*" className="sr-only" onChange={onImage} aria-label="Upload a screenshot to extract text" />
                  </label>
                </div>
                <label htmlFor="st-text" className="sr-only">Paste the text</label>
                <textarea id="st-text" className="input min-h-[260px] font-mono text-[13px] leading-6" value={text}
                  onChange={(e) => reset(e.target.value)}
                  placeholder={"Paste a job post, or a chat with one message per line:\n[Recruiter]: ...\n[Candidate]: ..."} />
              </>
            ) : (
              <div>
                <div className="mb-3 flex items-center justify-between">
                  <span className="eyebrow">{type === "chat" ? "Conversation" : "Text"} · underlined = quoted evidence</span>
                  <button className="btn-ghost !px-2.5 !py-1.5 text-xs" onClick={() => setEditing(true)} disabled={busy}><PencilLine className="h-3.5 w-3.5" /> Edit</button>
                </div>
                <ChatView text={text} tactics={result?.tactics || []} flags={flags} />
              </div>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2 border-t border-paper-line px-4 py-3 dark:border-navy-700">
            <button className="btn-primary" disabled={busy || text.trim().length < 10} onClick={analyse}>{busy && !Object.keys(flags).length ? <Spinner /> : <ScanSearch className="h-4 w-4" />} Analyse</button>
            {lines.length > 1 && lines.some((l) => l.who) && (
              <button className="btn-ghost" disabled={busy} onClick={replay}><PlayCircle className="h-4 w-4" /> Replay message by message</button>
            )}
            {lines.length > 1 && expected > 30 && !busy && <span className="text-xs text-ink/75 dark:text-white/70">Replay runs one analysis per message (about {Math.round((lines.length * expected) / 60)} min here).</span>}
            {progress && <span className="font-mono text-xs text-ink/75 dark:text-white/60" aria-live="polite">{progress} <span className="tabular-nums">{elapsed}s</span> · usually about {expected} s per message{status?.host_note ? ` · ${status.host_note}` : ""}{status?.queue_waiting ? ` · ${status.queue_waiting} waiting` : ""}</span>}
          </div>
          {(ocr || error) && (
            <div className="px-4 pb-3">
              {ocr && <p className="text-sm text-ink/70 dark:text-white/70" aria-live="polite">{ocr}</p>}
              {error && <p role="alert" className="text-sm text-alarm">{error}</p>}
            </div>
          )}
        </section>

        <section className="glass self-start xl:sticky xl:top-20" aria-label="Assessment" aria-live="polite">
          {!result && !busy && (
            <div className="p-6">
              <p className="eyebrow">Assessment</p>
              <p className="mt-3 text-sm text-ink/70 dark:text-white/65">Paste something and press <strong>Analyse</strong>. For chats, <strong>Replay</strong> shows the verdict after each message, so you can see whether the warning comes before the money request.</p>
              <div className="mt-5"><StageTrail stage={null} /></div>
            </div>
          )}
          {busy && !result && (
            <div className="space-y-4 p-6" aria-busy="true">
              <div className="skeleton h-7 w-40" /><div className="skeleton h-3 w-full" /><div className="skeleton h-16 w-full" /><div className="skeleton h-24 w-full" />
            </div>
          )}
          {result?.status === "model_output_invalid" && <p className="p-6 text-sm">The model could not produce a valid analysis for this text. Try the classic analyzer.</p>}
          {result?.status === "ok" && (
            <div className="divide-y divide-paper-line dark:divide-navy-700">
              <div className="space-y-4 p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <VerdictBadge verdict={result.verdict} size="lg" />
                  <span className="font-mono text-[11px] text-ink/75 dark:text-white/70">{result.language} · {result.latency_s}s</span>
                </div>
                <RiskMeter score={result.risk_score} />
                <StageTrail stage={result.stage} />
                {firstWarn && (
                  <p className="rounded-sm border-l-4 border-trail bg-trail/10 px-3 py-2 text-sm">
                    First warning after message <strong>{firstWarn[0]}</strong>
                    {moneyLine > 0 && firstWarn[0] < moneyLine ? <>, <strong>before</strong> the money/ID request in message {moneyLine}.</> : "."}
                  </p>
                )}
              </div>
              {result.tactics.length > 0 && (
                <div className="p-5">
                  <p className="eyebrow">Red flags · quoted from your text</p>
                  <ul className="mt-2 space-y-2">
                    {result.tactics.map((t, i) => (
                      <li key={i} className="text-sm"><span className="font-semibold">{TACTIC_LABEL[t.tactic] || t.tactic}</span>
                        <span className="mt-0.5 block font-mono text-[12.5px] text-alarm">&ldquo;{t.evidence}&rdquo;</span></li>
                    ))}
                  </ul>
                  {result.evidence_dropped_ungrounded > 0 && <p className="muted mt-2 text-xs">{result.evidence_dropped_ungrounded} model claim(s) hidden: the quote was not found in your text.</p>}
                </div>
              )}
              <div className="space-y-3 p-5 text-sm">
                <p>{result.explanation}</p>
                {result.next_step_warning && <p className="text-ink/75 dark:text-white/70"><span className="font-semibold">What usually comes next: </span>{result.next_step_warning}</p>}
                <p className="rounded-sm border-l-4 border-safe bg-safe/[0.08] px-3 py-2"><span className="font-semibold">Safe next step: </span>{result.next_safe_action}</p>
                {result.rule_floor?.rules?.length > 0 && result.model_verdict !== result.verdict && <p className="text-xs text-trail-deep">A safety rule raised this to at least &ldquo;Suspicious&rdquo;: {result.rule_floor.rules.map((r) => r.name).join(", ")}.</p>}
                {result.classic_model?.raised_verdict && <p className="text-xs text-trail-deep">The classic posting classifier (trained on real postings) gives {Math.round(result.classic_model.probability * 100)}% fraud probability, so this is shown as at least &ldquo;Suspicious&rdquo; (hybrid chosen on development data).</p>}
              </div>
              <dl className="grid gap-3 p-5 text-xs sm:grid-cols-3">
                <div><dt className="font-semibold text-alarm">Verified in your text</dt><dd className="muted mt-0.5">Quotes are checked to appear word for word.</dd></div>
                <div><dt className="font-semibold">Model judgement</dt><dd className="muted mt-0.5">Verdict, stage and risk are estimates, not proof.</dd></div>
                <div><dt className="font-semibold text-ink/75 dark:text-white/60">Not verified</dt><dd className="muted mt-0.5">Company names and domains aren't checked against registries.</dd></div>
              </dl>
              <div className="p-5 text-sm">
                <p className="eyebrow">Original ScamShield on the same text</p>
                {baseline ? <p className="mt-1">Keyword rules + TF-IDF: <strong>{baseline.risk_level}</strong> ({baseline.risk_score}/100) · rules fired: {baseline.detected_indicators.map((i) => i.rule_id).join(", ") || "none"}</p>
                  : <p className="muted mt-1">Not available.</p>}
              </div>
            </div>
          )}
        </section>
      </div>

      <ResultsPanel />
      <p className="muted text-xs">Runs on our own model on this server; text is not sent to third-party AI services. In the public demo nothing you paste is stored. If you already paid, call 1930 or report at cybercrime.gov.in.</p>
    </div>
  );
}

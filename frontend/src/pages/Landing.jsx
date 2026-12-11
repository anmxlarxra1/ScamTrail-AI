import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Languages, Pause, Play, Quote, RotateCcw, ScanSearch, Route as RouteIcon, ShieldCheck } from "lucide-react";
import { api } from "../services/api";
import { ChatView, RiskMeter, StageTrail, TACTIC_LABEL, VerdictBadge } from "../components/trail";

/* ILLUSTRATIVE, scripted walkthrough (not a model output). Each step = what ScamTrail is designed to flag. */
const DEMO_CHAT = [
  "[Recruiter]: Hi Priya, aapka CV Internshala pe dekha. Data analyst internship ke liye shortlist ho gaye ho!",
  "[Candidate]: Thank you! Interview kab hoga?",
  "[Recruiter]: Interview ki zarurat nahi, aapka profile direct approve ho gaya. Stipend 35,000/month, work from home.",
  "[Recruiter]: Baaki baat WhatsApp pe karte hain, is number pe message karo: 98XXXXXX12",
  "[Recruiter]: Offer letter ke liye refundable verification fee Rs 1,499 aaj shaam tak bhejni hogi.",
].join("\n");
const T_SEL = { tactic: "no_real_selection", evidence: "Interview ki zarurat nahi" };
const T_PAY = { tactic: "unrealistic_pay", evidence: "Stipend 35,000/month, work from home" };
const T_CH = { tactic: "channel_shift", evidence: "Baaki baat WhatsApp pe karte hain" };
const DEMO_STEPS = [
  { stage: "first_contact", verdict: "insufficient_info", risk: 25, tactics: [], note: "A friendly first message. Not enough to judge yet. Ask for the company's official email and the role details." },
  { stage: "first_contact", verdict: "insufficient_info", risk: 25, tactics: [], note: "The candidate asks about the interview: exactly the right question." },
  { stage: "screening", verdict: "suspicious", risk: 58, tactics: [T_SEL, T_PAY], note: "Selection without any interview plus unusually high pay. This is the first warning, before any money is mentioned." },
  { stage: "offer", verdict: "likely_scam", risk: 78, tactics: [T_SEL, T_PAY, T_CH], note: "Moving to a private WhatsApp number is the classic next step. A fee or document request usually follows." },
  { stage: "payment_or_data_request", verdict: "likely_scam", risk: 95, tactics: [T_SEL, T_PAY, T_CH,
      { tactic: "fee_or_deposit", evidence: "refundable verification fee Rs 1,499" }, { tactic: "urgency", evidence: "aaj shaam tak" }],
    note: "The money request. ScamTrail had already warned two messages earlier. Do not pay; report at cybercrime.gov.in or call 1930." },
];

function JourneyDemo() {
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const timer = useRef(null);
  const reduce = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const last = DEMO_STEPS.length - 1;
  useEffect(() => {
    if (!playing) return undefined;
    timer.current = setTimeout(() => (step < last ? setStep((s) => s + 1) : setPlaying(false)), reduce ? 700 : 2300);
    return () => clearTimeout(timer.current);
  }, [playing, step, reduce, last]);
  const s = DEMO_STEPS[step];
  const flags = Object.fromEntries(DEMO_STEPS.slice(0, step + 1).map((d, i) => [i + 1, d.verdict]));
  return (
    <div className="ink-panel overflow-hidden rounded-md ring-1 ring-white/10">
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-2.5">
        <span className="eyebrow !text-white/60">Scam journey walkthrough</span>
        <span className="rounded-sm bg-white/10 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-white/70">Illustrative · scripted example</span>
      </div>
      <div className="px-4 pt-4"><StageTrail stage={s.stage} dark /></div>
      <div className="grid gap-4 p-4 md:grid-cols-[1.25fr_1fr]">
        <div className="min-h-[280px]" aria-live="polite"><ChatView text={DEMO_CHAT} tactics={s.tactics} visible={step + 1} flags={flags} dark /></div>
        <div className="space-y-3 self-start rounded-md bg-white/[0.04] p-3">
          <div className="flex items-center justify-between gap-2"><VerdictBadge verdict={s.verdict} /><span className="font-mono text-[11px] text-white/50">after message {step + 1}/{DEMO_STEPS.length}</span></div>
          <RiskMeter score={s.risk} />
          <p className="text-sm leading-6 text-white/85">{s.note}</p>
          {s.tactics.length > 0 && (
            <ul className="flex flex-wrap gap-1.5">{s.tactics.map((t) => (
              <li key={t.tactic} className="rounded-sm bg-alarm/25 px-1.5 py-0.5 font-mono text-[10.5px] text-[#ffc2bb]">{TACTIC_LABEL[t.tactic]}</li>))}</ul>
          )}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2 border-t border-white/10 px-4 py-3">
        <button className="btn bg-trail text-ink hover:bg-trail-deep" onClick={() => { if (step === last) setStep(0); setPlaying((p) => !p); }}>
          {playing ? <><Pause className="h-4 w-4" /> Pause</> : <><Play className="h-4 w-4" /> {step === 0 ? "Play the conversation" : step === last ? "Replay" : "Continue"}</>}
        </button>
        <button className="btn text-white/80 hover:bg-white/10" disabled={step === 0} onClick={() => { setPlaying(false); setStep((x) => x - 1); }}>Back</button>
        <button className="btn text-white/80 hover:bg-white/10" disabled={step === last} onClick={() => { setPlaying(false); setStep((x) => x + 1); }}>Next message</button>
        <button className="btn ml-auto text-white/60 hover:bg-white/10" onClick={() => { setPlaying(false); setStep(0); }} aria-label="Restart walkthrough"><RotateCcw className="h-4 w-4" /></button>
      </div>
    </div>
  );
}

function Measured() {
  const [r, setR] = useState(null);
  useEffect(() => { api.scamtrailResults().then(setR).catch(() => setR(null)); }, []);
  if (!r?.A || !r?.B) return null;
  const pct = (v) => `${Math.round(v * 100)}%`;
  const rows = [
    ["Scam chats flagged before the money request", r.A.early_warning?.rate, r.B.early_warning?.rate, (r.D || r.C)?.early_warning?.rate],
    ["Hinglish + Hindi scams caught (recall)", r.A.T3?.recall, r.B.T3?.recall, (r.D || r.C)?.T3?.recall],
    ["Real fraudulent postings caught (EMSCAD recall)", r.A.T1_llm?.recall, r.B.T1_llm?.recall, (r.D || r.C)?.T1_llm?.recall],
    ["Genuine postings wrongly flagged (EMSCAD false-positive rate)", r.A.T1_llm?.fpr, r.B.T1_llm?.fpr, (r.D || r.C)?.T1_llm?.fpr],
    ["Real postings F1", r.A.T1_llm?.f1, r.B.T1_llm?.f1, (r.D || r.C)?.T1_llm?.f1],
  ];
  return (
    <section className="rule mx-auto max-w-6xl px-5 py-16">
      <p className="eyebrow">Measured, not claimed</p>
      <h2 className="mt-2 max-w-2xl text-3xl font-bold">Where today's checks fail, and what training has to fix</h2>
      <p className="muted mt-2 max-w-2xl text-sm">Frozen test sets, built before any training data. EMSCAD rows are real postings; the chat and Hinglish sets are synthetic test conversations. <Link to="/model" className="underline">Full results and method</Link>. On real postings most of the deployed system's accuracy comes from the classic ML component (0.81 F1 alone); the Adaption-trained model adds multilingual and chat understanding, fewer false alarms and quoted evidence.</p>
      <div className="mt-6 overflow-x-auto">
        <table className="w-full min-w-[600px] text-sm">
          <thead><tr className="border-b border-ink/25 text-left dark:border-white/15">
            <th className="py-2 font-medium">Test</th><th className="py-2 text-right font-medium">Keyword + ML (original)</th>
            <th className="py-2 text-right font-medium">Qwen3.5-4B (untrained)</th><th className="py-2 text-right font-medium">ScamTrail deployed (trained LLM + classic ML)</th></tr></thead>
          <tbody>{rows.map(([label, a, b, c]) => (
            <tr key={label} className="border-b border-paper-line dark:border-navy-700">
              <td className="py-2.5 pr-4">{label}</td>
              <td className="py-2.5 text-right font-mono tabular-nums">{a == null ? "–" : pct(a)}</td>
              <td className="py-2.5 text-right font-mono tabular-nums">{b == null ? "–" : pct(b)}</td>
              <td className="py-2.5 text-right font-mono tabular-nums">{c == null ? <span className="text-ink/75 dark:text-white/70">evaluation pending</span> : pct(c)}</td>
            </tr>))}</tbody>
        </table>
      </div>
    </section>
  );
}

const LOOKS_FOR = [
  ["Selection without a real interview", "“Interview ki zarurat nahi”"],
  ["Fees, deposits, kit or verification charges", "“refundable registration fee Rs 999”"],
  ["Payment to a personal UPI or wallet", "“meri personal UPI pe bhej do”"],
  ["Aadhaar, PAN, bank or OTP requests", "“OTP aaya hoga wo bata do”"],
  ["Unrealistic pay for the role", "“ghar baithe roz 3000 kamao”"],
  ["Moving you to private WhatsApp or Telegram", "“Telegram pe aa jao”"],
  ["Recruiters with free-mail or look-alike domains", "“hr.company.careers@gmail.com”"],
  ["Paying for an internship certificate", "“certificate + LOR for Rs 799”"],
];

export default function Landing() {
  return (
    <div>
      <header className="ink-panel">
        <nav className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4" aria-label="Main">
          <Link to="/" className="flex items-center gap-2.5">
            <img src="/scamtrail.svg" alt="" className="h-8 w-8" />
            <span className="font-display text-lg font-bold tracking-tight text-white">ScamTrail</span>
          </Link>
          <div className="flex items-center gap-1 text-sm sm:gap-3">
            <Link to="/model" className="hidden px-2 text-white/70 hover:text-white sm:inline">Model &amp; evidence</Link>
            <Link to="/analyze" className="hidden px-2 text-white/70 hover:text-white sm:inline">Classic analyzer</Link>
            <Link to="/scamtrail" className="btn bg-trail text-ink hover:bg-trail-deep">Check a message</Link>
          </div>
        </nav>
        <div className="mx-auto grid max-w-6xl items-start gap-10 px-5 pb-16 pt-8 lg:grid-cols-[1fr_1.15fr] lg:pt-14">
          <div>
            <p className="eyebrow !text-trail">Recruitment fraud · early warning</p>
            <h1 className="mt-4 text-[2.6rem] font-bold leading-[1.05] text-white sm:text-6xl">
              Catch the job scam <span className="text-trail">before</span> the fee request.
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-8 text-white/75">
              Paste a job post, a recruiter's WhatsApp chat or a screenshot, in English, Hinglish or Hindi. ScamTrail shows how far the
              conversation has gone, quotes the exact lines that give it away, and tells you the safe next step.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/scamtrail" className="btn bg-trail px-5 py-3 text-base text-ink hover:bg-trail-deep">
                <ScanSearch className="h-5 w-5" /> Check a post or chat <ArrowRight className="h-4 w-4" />
              </Link>
              <a href="#journey" className="btn px-5 py-3 text-base text-white ring-1 ring-white/25 hover:bg-white/10">See how it reads a chat</a>
            </div>
            <dl className="mt-10 grid max-w-xl grid-cols-3 gap-4 border-t border-white/10 pt-5 text-sm">
              {[[RouteIcon, "Stage-aware", "Where the scam is in its journey"], [Quote, "Evidence-first", "Exact quotes, checked against your text"], [Languages, "Multilingual", "English · Hinglish · हिंदी"]].map(([I, t, d]) => (
                <div key={t}><dt className="flex items-center gap-1.5 font-semibold text-white"><I className="h-4 w-4 text-trail" />{t}</dt><dd className="mt-1 text-white/60">{d}</dd></div>
              ))}
            </dl>
          </div>
          <div id="journey" className="scroll-mt-6"><JourneyDemo /></div>
        </div>
      </header>

      <main className="bg-paper text-ink dark:bg-navy-950 dark:text-[#e8e4da]">
        <section className="mx-auto max-w-6xl px-5 py-16">
          <p className="eyebrow">Why posting checkers miss it</p>
          <div className="mt-3 grid gap-10 lg:grid-cols-[1fr_1.2fr]">
            <h2 className="text-3xl font-bold leading-tight">Most of the money is lost in the chat that follows the post.</h2>
            <div className="space-y-4 text-[15px] leading-7 text-ink/80 dark:text-white/75">
              <p>Fake internships and jobs usually look harmless at first: a shortlist, a friendly recruiter, a move to WhatsApp. The &ldquo;registration fee&rdquo;, &ldquo;kit charge&rdquo; or Aadhaar request comes later, often in Hinglish.</p>
              <p>ScamTrail follows the conversation <em>stage by stage</em> and raises a warning on the early signals: selection without an interview, unrealistic pay, a private number. That gives you time to verify before anything is paid.</p>
            </div>
          </div>
        </section>

        <section className="rule mx-auto max-w-6xl px-5 py-16">
          <p className="eyebrow">What it looks for</p>
          <h2 className="mt-2 text-3xl font-bold">Red flags, quoted word for word</h2>
          <dl className="mt-8 grid gap-x-10 sm:grid-cols-2">
            {LOOKS_FOR.map(([t, ex]) => (
              <div key={t} className="flex flex-col gap-1 border-b border-paper-line py-3 sm:flex-row sm:items-baseline sm:justify-between sm:gap-4 dark:border-navy-700">
                <dt className="font-medium">{t}</dt><dd className="font-mono text-[12px] text-ink/75 dark:text-white/70">{ex}</dd>
              </div>
            ))}
          </dl>
          <p className="muted mt-3 text-xs">Example phrases are illustrative.</p>
        </section>

        <Measured />

        <section className="rule mx-auto max-w-6xl px-5 py-16">
          <p className="eyebrow">How the model was built</p>
          <h2 className="mt-2 text-3xl font-bold">Our own model, trained with Adaption</h2>
          <ol className="mt-8 grid gap-8 md:grid-cols-3">
            {[["01", "Adaptive Data", "Real fraudulent and genuine job postings (EMSCAD) turned into training examples, with a share localised to India and Hindi."],
              ["02", "Invent-a-Dataset", "Targeted examples that don't exist publicly: Hinglish chats that stop before the fee, subtle scams, legitimate offers that look risky."],
              ["03", "AutoScientist", "Fine-tuned Qwen3.5-4B (LoRA). Selected on a development set, then tested once on frozen test sets."]].map(([n, t, d]) => (
              <li key={n}><span className="font-mono text-sm text-trail-deep dark:text-trail">{n}</span><h3 className="mt-1 text-xl font-bold">{t}</h3><p className="mt-2 text-[15px] leading-7 text-ink/75 dark:text-white/70">{d}</p></li>
            ))}
          </ol>
        </section>

        <section className="ink-panel">
          <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-6 px-5 py-12 md:flex-row md:items-center">
            <div>
              <h2 className="text-2xl font-bold text-white">Got a message that feels off?</h2>
              <p className="mt-1 text-white/65">Check it before you pay or share documents. If you already paid, call <strong className="text-white">1930</strong> or report at cybercrime.gov.in.</p>
            </div>
            <Link to="/scamtrail" className="btn bg-trail px-5 py-3 text-ink hover:bg-trail-deep"><ShieldCheck className="h-5 w-5" /> Check it now</Link>
          </div>
        </section>
        <footer className="mx-auto max-w-6xl px-5 py-8 text-xs text-ink/75 dark:text-white/70">
          ScamTrail gives estimates, not proof. It does not verify company registrations. Built on the ScamShield app for AI BuildFest 2026 · Track 01 · PS 01.
        </footer>
      </main>
    </div>
  );
}

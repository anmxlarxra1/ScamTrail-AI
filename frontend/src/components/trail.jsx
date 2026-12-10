// Shared ScamTrail visuals: stage trail, chat with highlighted evidence, risk meter, verdict badge.
import { AlertTriangle, CheckCircle2, HelpCircle, ShieldAlert } from "lucide-react";

export const STAGES = [
  ["advert", "Advert"], ["first_contact", "First contact"], ["screening", "Screening"],
  ["offer", "Offer"], ["payment_or_data_request", "Money / ID ask"], ["post_payment", "After payment"],
];

export const VERDICT = {
  likely_scam: { label: "Likely scam", tone: "bg-alarm text-white", ink: "text-alarm", icon: ShieldAlert },
  suspicious: { label: "Suspicious", tone: "bg-trail text-ink", ink: "text-trail-deep", icon: AlertTriangle },
  likely_legit: { label: "Looks legitimate", tone: "bg-safe text-white", ink: "text-safe", icon: CheckCircle2 },
  insufficient_info: { label: "Not enough information", tone: "bg-ink/70 text-paper", ink: "text-ink/70", icon: HelpCircle },
};

export const TACTIC_LABEL = {
  fee_or_deposit: "Fee or deposit", personal_payment_channel: "Pay to a personal account",
  identity_data_request: "ID / bank / OTP request", unrealistic_pay: "Unrealistic pay",
  no_real_selection: "No real selection", urgency: "Pressure / urgency", channel_shift: "Moves to private chat",
  unverifiable_identity: "Unverifiable recruiter", task_topup: "Pay-to-earn tasks",
  certificate_for_money: "Certificate for money", vague_role: "Vague role",
};

export function VerdictBadge({ verdict, size = "md" }) {
  const v = VERDICT[verdict];
  if (!v) return null;
  const Icon = v.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-sm font-semibold ${v.tone} ${size === "lg" ? "px-3 py-1.5 text-base" : "px-2 py-0.5 text-xs"}`}>
      <Icon className={size === "lg" ? "h-5 w-5" : "h-3.5 w-3.5"} aria-hidden /> {v.label}
    </span>
  );
}

export function StageTrail({ stage, dark = false }) {
  const idx = STAGES.findIndex(([k]) => k === stage);
  const danger = idx >= 4;
  return (
    <ol className="relative grid grid-cols-6 gap-1" aria-label={`Scam journey stage: ${idx >= 0 ? STAGES[idx][1] : "unknown"}`}>
      <span aria-hidden className={`absolute left-[8%] right-[8%] top-[9px] h-px ${dark ? "bg-white/20" : "bg-ink/15"}`} />
      <span aria-hidden className={`absolute left-[8%] top-[9px] h-px transition-all duration-500 ${danger ? "bg-alarm" : "bg-trail"}`}
        style={{ width: idx > 0 ? `${(idx / 5) * 84}%` : "0%" }} />
      {STAGES.map(([k, label], i) => {
        const reached = i <= idx;
        const current = i === idx;
        return (
          <li key={k} aria-current={current ? "step" : undefined} className="relative flex flex-col items-center text-center">
            <span className={`z-10 h-[18px] w-[18px] rounded-full border-2 transition-colors duration-300
              ${current ? `${danger ? "border-alarm bg-alarm" : "border-trail bg-trail"} animate-ring`
                : reached ? (danger ? "border-alarm bg-alarm/80" : "border-trail bg-trail/80")
                : dark ? "border-white/25 bg-navy-900" : "border-ink/20 bg-paper"}`} />
            <span className={`mt-1.5 font-mono text-[10px] uppercase leading-tight tracking-wider sm:text-[11px]
              ${current ? (dark ? "text-white" : "text-ink") : dark ? "text-white/45" : "text-ink/45"}`}>{label}</span>
          </li>
        );
      })}
    </ol>
  );
}

function highlightLine(line, quotes) {
  const lower = line.toLowerCase();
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
    out.push(line.slice(pos, s));
    out.push(<mark key={k} className="rounded-sm bg-alarm/15 px-0.5 text-inherit underline decoration-alarm decoration-2 underline-offset-2">{line.slice(s, e)}</mark>);
    pos = e;
  });
  out.push(line.slice(pos));
  return out;
}

export function parseChat(text) {
  return text.split("\n").filter((l) => l.trim()).map((l) => {
    const m = l.match(/^\s*\[(Recruiter|Candidate|HR|Employer|Me|You)\]\s*:\s*(.*)$/i);
    if (!m) return { who: null, body: l.trim() };
    const who = /candidate|me|you/i.test(m[1]) ? "candidate" : "recruiter";
    return { who, body: m[2] };
  });
}

/** Chat bubbles (or plain document lines) with evidence highlighted. `flags[i]` optionally shows a per-message status. */
export function ChatView({ text, tactics = [], visible, flags = {}, dark = false }) {
  const quotes = tactics.map((t) => t.evidence).filter(Boolean);
  const lines = parseChat(text);
  const isChat = lines.some((l) => l.who);
  const shown = visible == null ? lines : lines.slice(0, visible);
  if (!isChat) {
    return <p className={`whitespace-pre-wrap font-mono text-[13px] leading-6 ${dark ? "text-white/85" : "text-ink/85"}`}>{highlightLine(text, quotes)}</p>;
  }
  return (
    <ol className="space-y-2.5" aria-label="Conversation">
      {shown.map((l, i) => {
        const mine = l.who === "candidate";
        const f = flags[i + 1];
        return (
          <li key={i} className={`flex animate-pop-in flex-col ${mine ? "items-end" : "items-start"}`}>
            <span className={`mb-0.5 font-mono text-[10px] uppercase tracking-wider ${dark ? "text-white/40" : "text-ink/45"}`}>
              {l.who || "message"} · {i + 1}
            </span>
            <span className={`max-w-[88%] rounded-md px-3 py-2 text-[14px] leading-6
              ${mine ? (dark ? "bg-trail/20 text-white" : "bg-trail-soft text-ink") : dark ? "bg-white/[0.07] text-white/90" : "bg-white text-ink ring-1 ring-paper-line"}`}>
              {highlightLine(l.body, quotes)}
            </span>
            {f && <span className="mt-1"><VerdictBadge verdict={f} /></span>}
          </li>
        );
      })}
    </ol>
  );
}

export function RiskMeter({ score }) {
  if (score == null) return null;
  const tone = score >= 60 ? "bg-alarm" : score >= 30 ? "bg-trail" : "bg-safe";
  return (
    <div aria-label={`Risk ${score} out of 100`}>
      <div className="flex items-baseline justify-between">
        <span className="eyebrow">Risk</span>
        <span className="font-display text-2xl font-bold tabular-nums">{score}<span className="text-sm font-normal opacity-50">/100</span></span>
      </div>
      <div className="mt-1 grid h-2 grid-cols-10 gap-0.5">
        {Array.from({ length: 10 }, (_, i) => (
          <span key={i} className={`rounded-[1px] transition-colors duration-500 ${i < Math.round(score / 10) ? tone : "bg-ink/10 dark:bg-white/10"}`} />
        ))}
      </div>
    </div>
  );
}

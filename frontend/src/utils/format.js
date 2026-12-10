// Risk classification boundaries - must match backend scoring_config.json
export const RISK_BOUNDS = { lowMax: 29, mediumMax: 59 };

export function levelForScore(score) {
  const s = Math.round(Number(score));
  if (Number.isNaN(s)) return null;
  if (s <= RISK_BOUNDS.lowMax) return "LOW";
  if (s <= RISK_BOUNDS.mediumMax) return "MEDIUM";
  return "HIGH";
}

export const LEVEL_STYLES = {
  LOW: {
    color: "#10b981",
    chip: "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 ring-1 ring-emerald-500/20",
    label: "Low risk",
  },
  MEDIUM: {
    color: "#f59e0b",
    chip: "bg-amber-500/10 text-amber-600 dark:text-amber-400 ring-1 ring-amber-500/20",
    label: "Medium risk",
  },
  HIGH: {
    color: "#ef4444",
    chip: "bg-rose-500/10 text-rose-600 dark:text-rose-400 ring-1 ring-rose-500/20",
    label: "High risk",
  },
};

export const SEVERITY_STYLES = {
  CRITICAL: "bg-rose-500/15 text-rose-600 dark:text-rose-400",
  HIGH: "bg-orange-500/15 text-orange-600 dark:text-orange-400",
  MEDIUM: "bg-amber-500/15 text-amber-600 dark:text-amber-400",
  LOW: "bg-sky-500/15 text-sky-600 dark:text-sky-400",
};

// Backend timestamps are naive UTC ISO strings
export function parseUtc(value) {
  if (!value) return null;
  const s = /[zZ]|[+-]\d\d:?\d\d$/.test(value) ? value : `${value}Z`;
  const d = new Date(s);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function formatDate(value, withTime = true) {
  const d = parseUtc(value);
  if (!d) return "-";
  return d.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    ...(withTime ? { hour: "2-digit", minute: "2-digit" } : {}),
  });
}

export function shortDate(iso) {
  const d = new Date(`${iso}T00:00:00`);
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short" });
}

export function pct(value, digits = 0) {
  if (value === null || value === undefined) return "-";
  return `${(Number(value) * 100).toFixed(digits)}%`;
}

export function categoryLabel(cat) {
  const map = {
    payment: "Payment demands",
    identity: "Identity / credentials",
    salary: "Salary claims",
    selection: "Selection process",
    pressure: "Pressure tactics",
    recruiter_contact: "Recruiter contact",
    company: "Company credibility",
    url: "Application links",
    work_from_home: "WFH / task scams",
    certificate: "Certificates",
  };
  return map[cat] || cat;
}

export function resultToText(r) {
  const lines = [
    `ScamShield AI report${r.id ? ` #${r.id}` : ""}`,
    `Job: ${r.job_title || "-"}${r.company_name ? ` at ${r.company_name}` : ""}`,
    `Risk score: ${r.risk_score}/100 (${r.risk_level})`,
    `Model fraud probability: ${r.ml_probability == null ? "n/a" : pct(r.ml_probability, 1)} (${r.prediction})`,
    "",
    "Warning signs:",
    ...(r.detected_indicators?.length
      ? r.detected_indicators.map((i) => `- [${i.severity}] ${i.rule_name}: "${i.matched_text}"`)
      : ["- none detected"]),
    "",
    "Recommendations:",
    ...(r.recommendations || []).map((x) => `- ${x}`),
    "",
    r.disclaimer || "",
  ];
  return lines.join("\n");
}

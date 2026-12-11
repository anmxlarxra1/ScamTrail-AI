import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../services/api";
import { Skeleton } from "../components/ui";

// Every number on this page is read from intel/results (evaluation + Adaption run records). Nothing is typed in by hand.
const SYS = { A: "Original ScamShield (rules + ML)", M: "Classic ML component alone (post-hoc)", B: "Qwen3.5-4B, untrained", C: "Qwen3.5-4B + Adaption LoRA", D: "ScamTrail deployed (C OR classic ML)" };
const SETS = [
  ["T1_llm", "EMSCAD real job postings", "real"], ["T2", "English recruitment messages", "synthetic"],
  ["T3", "Hinglish + Hindi messages", "synthetic"], ["T5", "Indian job postings", "synthetic"],
  ["T4", "Unseen scam type: task scams", "synthetic"], ["T6_external", "Third-party code-mixed set", "external"],
];
const pct = (v) => (v == null ? "–" : `${Math.round(v * 100)}%`);

function Bar({ value, tone }) {
  return (
    <div className="h-1.5 w-full rounded-sm bg-ink/10 dark:bg-white/10">
      <div className={`h-1.5 rounded-sm transition-all duration-700 ${tone}`} style={{ width: `${Math.round((value || 0) * 100)}%` }} />
    </div>
  );
}

export default function Model() {
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.scamtrailResults().then(setR).catch((e) => setErr(e.message)); }, []);
  if (err) return <p className="text-sm text-alarm" role="alert">Results unavailable: {err}</p>;
  if (!r) return <div className="space-y-4"><Skeleton className="h-10 w-72" /><Skeleton className="h-40 w-full" /><Skeleton className="h-64 w-full" /></div>;
  const systems = ["A", "M", "B", "C", "D"].filter((s) => r[s]);
  const ds = r.dataset;
  const real = ds ? (ds.by_source._emscad_partial || 0) + (ds.by_source.emscad_v2_adapted || 0) : 0;
  const runs = Object.entries(r.training_runs || {});

  return (
    <div className="space-y-10">
      <header>
        <p className="eyebrow">Model &amp; evidence</p>
        <h1 className="mt-1 text-3xl font-bold">How ScamTrail was trained, and how well it works</h1>
        <p className="muted mt-2 max-w-3xl text-sm">All figures come from the evaluation files in <code className="font-mono">intel/results</code>. Test sets were frozen and hashed before any training data existed and were never sent to Adaption. The final model is chosen on a separate development set.</p>
      </header>

      <section>
        <p className="eyebrow">01 · Data with Adaption</p>
        <div className="mt-3 grid gap-6 md:grid-cols-3">
          <div className="glass p-5">
            <h2 className="text-lg font-bold">Adaptive Data</h2>
            <p className="mt-1 font-display text-3xl font-bold tabular-nums">{real}</p>
            <p className="muted text-sm">real EMSCAD job postings turned into training examples, guided by human fraud labels; part localised to India/Hindi.</p>
          </div>
          <div className="glass p-5">
            <h2 className="text-lg font-bold">Invent-a-Dataset</h2>
            <p className="mt-1 font-display text-3xl font-bold tabular-nums">{ds ? ds.unique_rows - real : "–"}</p>
            <p className="muted text-sm">targeted examples that don't exist publicly: early-stage chats, subtle scams, hard legitimate cases, Hinglish.</p>
          </div>
          <div className="glass p-5">
            <h2 className="text-lg font-bold">Adaption credits for data</h2>
            <p className="mt-1 font-display text-3xl font-bold tabular-nums">{ds?.adaption_credits_used ?? "–"}<span className="text-base font-normal opacity-60"> credits</span></p>
            <p className="muted text-sm">Training itself was free (event voucher). Before training, local quality gates checked every row: quotes verbatim, labels consistent, PII repaired, near-duplicates of test items removed.</p>
          </div>
        </div>
        {ds && (
          <p className="muted mt-3 text-xs">Training set: {ds.unique_rows} unique rows · {ds.class_balance.scam_or_suspicious} scam/suspicious vs {ds.class_balance.legit_or_insufficient} legitimate/insufficient · languages {Object.entries(ds.languages).map(([k, v]) => `${k} ${v}`).join(", ")}</p>
        )}
      </section>

      <section>
        <p className="eyebrow">02 · Training with AutoScientist</p>
        {runs.length === 0 ? <p className="muted mt-2 text-sm">No run records yet.</p> : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[640px] text-sm">
              <thead><tr className="border-b border-ink/25 text-left dark:border-white/15"><th className="py-2 font-medium">Run</th><th className="font-medium">Base model</th><th className="font-medium">Status</th><th className="text-right font-medium">Iterations</th><th className="text-right font-medium">Win rate vs base (platform)</th><th className="text-right font-medium">Chosen LoRA</th></tr></thead>
              <tbody>{runs.map(([k, run]) => (
                <tr key={k} className="border-b border-paper-line dark:border-navy-700">
                  <td className="py-2 font-mono text-xs">{k} · {run.id?.slice(0, 8)}</td><td>{run.model}</td><td>{run.status}</td>
                  <td className="text-right tabular-nums">{run.iterations_completed ?? "–"}/{run.max_iterations ?? "–"}</td>
                  <td className="text-right font-mono tabular-nums">{run.best_win_rate == null ? "–" : run.best_win_rate.toFixed(2)}</td>
                  <td className="text-right font-mono text-xs">{run.best_hyperparams ? `r${run.best_hyperparams.lora_r} · ${run.best_hyperparams.n_epochs} ep · lr ${run.best_hyperparams.learning_rate}` : "–"}</td>
                </tr>))}</tbody>
            </table>
            <p className="muted mt-2 text-xs">The platform win rate compares the trained model with the untrained base on Adaption's own judge. Our evaluation below measures fraud detection directly.{r.selection ? ` Selected on the development set: ${r.selection}.` : " Model selection on the development set is in progress."}</p>
          </div>
        )}
      </section>

      <section>
        <p className="eyebrow">03 · Measured results (frozen test sets)</p>
        <div className="mt-3 grid gap-4 lg:grid-cols-2">
          {SETS.filter(([k]) => systems.some((s) => r[s]?.[k])).map(([k, name, kind]) => (
            <div key={k} className="glass p-5">
              <div className="flex items-baseline justify-between gap-2">
                <h3 className="font-bold">{name}</h3>
                <span className={`rounded-sm px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider ${kind === "real" ? "bg-safe/15 text-safe" : "bg-ink/10 text-ink/75 dark:bg-white/10 dark:text-white/60"}`}>{kind}</span>
              </div>
              <p className="muted text-xs">n = {r[systems[0]][k]?.n} · positives {r[systems[0]][k]?.pos}</p>
              <div className="mt-3 space-y-2.5">
                {systems.map((s) => {
                  const m = r[s][k];
                  if (!m) return null;
                  return (
                    <div key={s}>
                      <div className="flex justify-between text-xs"><span>{SYS[s]}</span>
                        <span className="font-mono tabular-nums">F1 {pct(m.f1)} · recall {pct(m.recall)} · FPR {pct(m.fpr)}</span></div>
                      <Bar value={m.f1} tone={s === "D" ? "bg-trail" : s === "C" ? "bg-trail/60" : s === "B" ? "bg-ink/60 dark:bg-white/60" : "bg-ink/30 dark:bg-white/30"} />
                    </div>
                  );
                })}
              </div>
              {m95(r, systems, k)}
            </div>
          ))}
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <div className="glass p-5">
          <p className="eyebrow">Early warning · scam chats</p>
          <h3 className="mt-1 font-bold">Flagged on the messages before the money/ID request</h3>
          <div className="mt-3 space-y-2.5">{systems.map((s) => r[s].early_warning?.n ? (
            <div key={s}><div className="flex justify-between text-xs"><span>{SYS[s]}</span><span className="font-mono tabular-nums">{pct(r[s].early_warning.rate)} · lead {r[s].early_warning.mean_lead_messages} msgs · legit-prefix FPR {pct(r[s].prefix_fpr_legit?.rate)}</span></div>
              <Bar value={r[s].early_warning.rate} tone={s === "C" ? "bg-trail" : "bg-ink/50 dark:bg-white/50"} /></div>) : null)}</div>
          <p className="muted mt-2 text-xs">Each prefix is analysed without seeing later messages. {r[systems[0]].early_warning?.n} synthetic scam chats.</p>
        </div>
        <div className="glass p-5">
          <p className="eyebrow">Reliability (language models)</p>
          <h3 className="mt-1 font-bold">Valid JSON and verbatim evidence</h3>
          <div className="mt-3 space-y-2 text-xs">{systems.filter((s) => r[s].T2?.json_valid != null).map((s) => (
            <div key={s} className="flex justify-between"><span>{SYS[s]}</span><span className="font-mono tabular-nums">JSON {pct(r[s].T1_llm?.json_valid)} · grounded {pct(r[s].T1_llm?.grounding_rate)} · stage acc {pct(r[s].T2?.stage_acc)}</span></div>))}</div>
          <p className="muted mt-2 text-xs">Quotes that are not found word for word in the input are removed before anything is shown to the user.</p>
        </div>
      </section>

      <section className="rule pt-6 text-sm">
        <p className="eyebrow">Limits</p>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-ink/75 dark:text-white/70">
          <li>Only EMSCAD postings are real-world data; chat, Hinglish and Indian-posting test sets are synthetic (team-written) or third-party authored. No public corpus of real recruitment chats exists.</li>
          <li>Synthetic sets are small: see 95% confidence intervals in <code className="font-mono">intel/results/RESULTS.md</code>.</li>
          <li>ScamTrail does not verify company registrations or domains.</li>
        </ul>
        <Link to="/scamtrail" className="btn-primary mt-5">Try it on a message</Link>
      </section>
    </div>
  );
}

function m95(r, systems, k) {
  const ci = systems.map((s) => r[s][k]?.f1_ci95 && `${s}: ${r[s][k].f1_ci95.map((x) => Math.round(x * 100)).join("–")}%`).filter(Boolean);
  return ci.length ? <p className="muted mt-3 font-mono text-[10.5px]">F1 95% CI · {ci.join(" · ")}</p> : null;
}

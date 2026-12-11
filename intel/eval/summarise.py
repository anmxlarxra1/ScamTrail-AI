"""Build results/RESULTS.md + results/summary.json from <S>_predictions.jsonl (S in A, B, C).
Real (EMSCAD) and synthetic sets are reported in separate tables. Usage: python eval/summarise.py
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

INTEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INTEL))
from eval.metrics import binary, bootstrap_ci, early_warning, prefix_fpr  # noqa: E402

SETS = {"T1_llm": "EMSCAD real postings (grouped split, 66 fraud groups / 225 genuine)",
        "T1_llm_clean": "EMSCAD real postings minus 6 with a near-duplicate in training (sensitivity check)",
        "T2": "Authored EN artifacts", "T3": "Authored Hinglish + Hindi", "T4": "Unseen family: task scams",
        "T5": "Authored India postings", "T6_external": "Third-party code-mixed (MIT)"}
REAL = {"T1_llm", "T1_llm_clean"}


def load(s: str) -> list[dict]:
    p = INTEL / f"results/{s}_predictions.jsonl"
    return [json.loads(l) for l in open(p, encoding="utf-8")] if p.exists() else []


def llm_extras(rows: list[dict]) -> dict:
    """Only for B/C: JSON validity, schema, grounding, stage accuracy, tactic P/R, latency."""
    preds = [r["pred"] for r in rows if isinstance(r.get("pred"), dict) and "json_valid" in r["pred"]]
    if not preds:
        return {}
    g = sum(p["grounded"] for p in preds); u = sum(p["ungrounded"] for p in preds)
    stage_items = [r for r in rows if r["gold"].get("stage") and r["pred"].get("json")]
    stage_acc = (sum(r["pred"]["json"].get("stage") == r["gold"]["stage"] for r in stage_items) / len(stage_items)) if stage_items else None
    tp = fp = fn = 0
    for r in rows:
        if "tactics" not in r["gold"] or not r["pred"].get("json"):
            continue
        gold = set(r["gold"]["tactics"])
        pred = {t.get("tactic") for t in (r["pred"]["json"].get("tactics") or []) if isinstance(t, dict)}
        tp += len(gold & pred); fp += len(pred - gold); fn += len(gold - pred)
    lat = [p["latency_s"] for p in preds]
    return {"json_valid": round(sum(p["json_valid"] for p in preds) / len(preds), 4),
            "schema_ok": round(sum(p["schema_ok"] for p in preds) / len(preds), 4),
            "grounding_rate": round(g / (g + u), 4) if g + u else None,
            "stage_acc": round(stage_acc, 4) if stage_acc is not None else None,
            "tactic_precision": round(tp / (tp + fp), 4) if tp + fp else None,
            "tactic_recall": round(tp / (tp + fn), 4) if tp + fn else None,
            "latency_p50_s": round(statistics.median(lat), 2)}


def main() -> None:
    out, md = {}, ["# ScamTrail evaluation results", "",
                   "A = existing ScamShield (TF-IDF+LR retrained on grouped split + rules). B = Qwen3.5-4B, no training. "
                   "C = Qwen3.5-4B + Adaption AutoScientist LoRA (Run 2). D = hybrid fixed on dev: C OR classic ML p>=0.5. Same inputs; B/C share prompt, greedy decoding and parser.",
                   "Positive = likely_scam or suspicious. 95% CIs: 1,000x bootstrap. Synthetic sets are small: read CIs.", "",
                   "**Method notes.** Test sets were frozen and hashed before any training data existed and never sent to Adaption. "
                   "Selection used dev data only: Run 1 and Run 2 tied on the pre-set rules; a lower-FPR tie-break (added after the tie, "
                   "decided by one posting) chose Run 2. Dev EMSCAD recall (0.62) was inflated by one 20-posting template group; counted "
                   "one posting per group it was 0.35 (C) vs 0.13 (B). Because C alone trailed the classic model on real postings in dev, "
                   "hybrid D (C OR classic ML p>=0.5) was fixed on dev (commit 0e083c7) before the final C test numbers, then applied once. "
                   "Leakage audit: 0 exact copies of test items in training; 6 real test postings have a training neighbour with Jaccard "
                   ">= 0.5, so a sensitivity row excludes them.", ""]
    for s in ("A", "B", "C", "D"):  # dataset key added after the loop
        rows = load(s)
        if not rows:
            continue
        res = {}
        for key in SETS:
            sub = [r for r in rows if r["set"] == key]
            if sub:
                yt = [r["gold"]["is_scam"] for r in sub]; yp = [r["positive"] for r in sub]
                res[key] = {**binary(yt, yp), "f1_ci95": bootstrap_ci(yt, yp), **llm_extras(sub)}
        leak = INTEL / "results/leakage_near_dup_test_ids.json"
        if leak.exists():  # sensitivity check: drop real test postings with a near-duplicate (J>=0.5) in training
            bad = {k.split(":", 1)[1] for k in json.loads(leak.read_text()) if k.startswith("T1_llm:")}
            sub = [r for r in rows if r["set"] == "T1_llm" and r["id"] not in bad]
            if sub:
                yt = [r["gold"]["is_scam"] for r in sub]; yp = [r["positive"] for r in sub]
                res["T1_llm_clean"] = {**binary(yt, yp), "f1_ci95": bootstrap_ci(yt, yp), "excluded": len(bad)}
        chats = [r for r in rows if "prefix_flags" in r]
        fl = lambda r: {int(k): v for k, v in r["prefix_flags"].items()}  # noqa: E731
        res["early_warning"] = early_warning([{"payment_turn": r["gold"].get("payment_turn"), "prefix_flags": fl(r)} for r in chats if r["gold"]["is_scam"]])
        res["prefix_fpr_legit"] = prefix_fpr([{"prefix_flags": fl(r)} for r in chats if not r["gold"]["is_scam"]])
        auth = [r for r in rows if r["set"] in ("T2", "T3", "T5")]
        res["by_language"] = {lang: binary([r["gold"]["is_scam"] for r in auth if r["language"] == lang],
                                           [r["positive"] for r in auth if r["language"] == lang])
                              for lang in ("en", "hinglish", "hi") if any(r["language"] == lang for r in auth)}
        out[s] = res
    # M = classic ML component alone (p>=0.5), on the same real postings, from D's stored components (post-hoc, reporting only)
    dpath = INTEL / "results/D_predictions.jsonl"
    if dpath.exists():
        drows = [json.loads(l) for l in open(dpath, encoding="utf-8") if '"T1_llm"' in l]
        yt = [r["gold"]["is_scam"] for r in drows]; yp = [r["pred"]["classic_ml_positive"] for r in drows]
        out["M"] = {"T1_llm": {**binary(yt, yp), "f1_ci95": bootstrap_ci(yt, yp)},
                    "note": "classic TF-IDF+LR component alone (p>=0.5); post-hoc comparison on the same 291 real postings"}
        out["D_vs_M"] = {"fraud_caught_only_by_C": sum(1 for r in drows if r["gold"]["is_scam"] and r["pred"]["c_positive"] and not r["pred"]["classic_ml_positive"]),
                         "false_alarms_added_by_C": sum(1 for r in drows if not r["gold"]["is_scam"] and r["pred"]["c_positive"] and not r["pred"]["classic_ml_positive"])}
    rep = INTEL / "results/train_v2_report.json"
    if rep.exists():
        r = json.loads(rep.read_text())
        import csv
        credits = sum(float(x["estimated_credits"] or 0) for x in csv.DictReader(open(INTEL / "results/credit_ledger.csv"))
                      if "RUN" in x["operation"])
        out["dataset"] = {"unique_rows": r["unique_rows"], "class_balance": r["class_balance_unique"],
                          "languages": r["languages_unique"], "by_source": r["by_source"], "adaption_credits_used": credits}
    (INTEL / "results/summary.json").write_text(json.dumps(out, indent=1))

    def table(keys, title):
        md.extend([f"## {title}", "", "| Set | Sys | n | P | R | F1 [95% CI] | FPR | JSON ok | Grounded | Stage acc |",
                   "|---|---|---|---|---|---|---|---|---|---|"])
        for k in keys:
            for s, res in ((k, v) for k, v in out.items() if k in ("A", "B", "C", "D")):
                m = res.get(k)
                if m:
                    md.append(f"| {SETS[k]} | {s} | {m['n']} | {m['precision']:.2f} | {m['recall']:.2f} | {m['f1']:.2f} {m['f1_ci95']} | "
                              f"{m['fpr']:.2f} | {m.get('json_valid', '-')} | {m.get('grounding_rate', '-')} | {m.get('stage_acc', '-')} |")
        md.append("")
    table([k for k in SETS if k in REAL], "Real-world data")
    if "M" in out:
        m = out["M"]["T1_llm"]; dv = out["D_vs_M"]
        md.extend([f"**Fair component comparison (post-hoc, same 291 real postings):** classic ML alone F1 {m['f1']:.2f} {m['f1_ci95']} "
                   f"(recall {m['recall']:.2f}, FPR {m['fpr']:.2f}). The hybrid D adds {dv['fraud_caught_only_by_C']} frauds caught only by the "
                   f"trained LLM and {dv['false_alarms_added_by_C']} extra false alarm(s): on real postings the hybrid's gain over its classic "
                   "component is small and within the confidence intervals. The trained LLM's measured value is on multilingual messages, "
                   "chats, false-alarm reduction, evidence and stage.", ""])
    table([k for k in SETS if k not in REAL], "Synthetic / external test sets (not real-world evidence)")
    md.extend(["## Early warning (scam chats: flagged on the messages BEFORE the money/ID request)", "",
               "| Sys | chats | warned before payment | rate | mean lead (messages) | legit-prefix FPR |", "|---|---|---|---|---|---|"])
    for s, res in ((k, v) for k, v in out.items() if k in ("A", "B", "C", "D")):
        e, f = res["early_warning"], res["prefix_fpr_legit"]
        if e.get("n"):
            md.append(f"| {s} | {e['n']} | {e['warned_before_payment']} | {e['rate']:.2f} | {e['mean_lead_messages']} | {f.get('rate')} |")
    md.extend(["", "## By language (authored sets T2+T3+T5)", "", "| Sys | lang | n | R | F1 | FPR |", "|---|---|---|---|---|---|"])
    for s, res in ((k, v) for k, v in out.items() if k in ("A", "B", "C", "D")):
        for lang, m in res["by_language"].items():
            md.append(f"| {s} | {lang} | {m['n']} | {m['recall']:.2f} | {m['f1']:.2f} | {m['fpr']:.2f} |")
    (INTEL / "results/RESULTS.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()

"""System A: the existing ScamShield pipeline (TF-IDF+LR + rule engine + hybrid score), retrained
IN MEMORY on the leakage-safe EMSCAD train split. The shipped pickle is never loaded.

Run with the backend venv (sklearn pinned there):
  backend/.venv/bin/python intel/eval/baseline_a.py
Writes intel/results/A_predictions.jsonl and intel/results/A_metrics.json
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

INTEL = Path(__file__).resolve().parents[1]
REPO = INTEL.parent
sys.path[:0] = [str(REPO / "backend"), str(INTEL)]

from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import GridSearchCV, StratifiedKFold  # noqa: E402

from app.ml import predict as predict_mod  # noqa: E402
from app.ml.preprocessing import normalize_text  # noqa: E402
from app.ml.train import build_pipeline  # noqa: E402
from app.schemas.analysis import AnalyzeRequest  # noqa: E402
from app.services.analyzer import run_analysis  # noqa: E402
from emscad_text import posting_text  # noqa: E402
from eval.metrics import binary, bootstrap_ci, early_warning, prefix_fpr  # noqa: E402

csv.field_size_limit(sys.maxsize)
LEVEL_TO_VERDICT = {"HIGH": "likely_scam", "MEDIUM": "suspicious", "LOW": "likely_legit"}


def train_model():
    split = {r["job_id"]: r["split"] for r in csv.DictReader(open(INTEL / "data/emscad_split.csv"))}
    rows = list(csv.DictReader(open(INTEL / "data/raw/emscad/fake_job_postings.csv", encoding="utf-8")))
    tr = [r for r in rows if split[r["job_id"]] == "train"]
    X = [normalize_text(posting_text(r)) for r in tr]
    y = [int(r["fraudulent"]) for r in tr]
    grid = GridSearchCV(build_pipeline(), {"clf__C": [1.0, 4.0, 10.0]}, scoring="f1",
                        cv=StratifiedKFold(5, shuffle=True, random_state=42), n_jobs=-1)
    grid.fit(X, y)
    fm = predict_mod.FraudModel.__new__(predict_mod.FraudModel)  # bypass __init__ (which loads the pickle)
    fm.pipeline = grid.best_estimator_
    fm.metadata = {"model_version": "A-tfidf-lr-grouped-split", "decision_threshold": 0.5}
    fm.load_error = fm.version_warning = None
    fm.metrics_path = None
    predict_mod.set_model(fm)
    return fm, {"train_rows": len(tr), "train_fraud": sum(y), "best_C": grid.best_params_["clf__C"],
                "cv_f1": round(grid.best_score_, 4)}


def analyse(text: str) -> dict:
    if len(text.strip()) < 30:  # API minimum; A cannot analyse -> treated as not flagged
        return {"verdict": "likely_legit", "risk_score": None, "p_ml": None, "too_short": True}
    res = run_analysis(AnalyzeRequest(job_text=text, scan_type="quick", save=False))
    return {"verdict": LEVEL_TO_VERDICT[res.risk_level], "risk_score": res.risk_score, "p_ml": res.ml_probability,
            "rules": [i.rule_id for i in res.detected_indicators]}


def load(name: str) -> list[dict]:
    return [json.loads(l) for l in open(INTEL / "data/test" / name, encoding="utf-8")]


def main() -> None:
    t0 = time.time()
    fm, train_info = train_model()
    out, metrics = [], {"system": "A", "train": train_info}

    # T1 full: ML-only ranking metrics + hybrid verdict
    t1 = load("T1_emscad_full.jsonl")
    probs = [float(fm.pipeline.predict_proba([normalize_text(r["text"])])[0, 1]) for r in t1]
    yt = [r["gold"]["is_scam"] for r in t1]
    metrics["T1_full_ml_only"] = {**binary(yt, [p >= 0.5 for p in probs]),
                                  "roc_auc": round(roc_auc_score(yt, probs), 4), "pr_auc": round(average_precision_score(yt, probs), 4)}

    for name in ["T1_emscad_llm.jsonl", "T2.jsonl", "T3.jsonl", "T4.jsonl", "T5.jsonl", "T6_external.jsonl"]:
        items = load(name)
        preds = []
        for r in items:
            a = analyse(r["text"])
            pos = a["verdict"] in ("likely_scam", "suspicious")
            rec = {"id": r["id"], "set": r["set"], "language": r["language"], "gold": r["gold"], "pred": a, "positive": pos}
            if r.get("turns") and (r["gold"].get("payment_turn") is not None or not r["gold"]["is_scam"]):
                rec["prefix_flags"] = {k: analyse("\n".join(r["turns"][:k]))["verdict"] in ("likely_scam", "suspicious")
                                       for k in range(1, len(r["turns"]) + 1)}
            preds.append(rec)
            out.append(rec)
        yt = [p["gold"]["is_scam"] for p in preds]
        yp = [p["positive"] for p in preds]
        m = {**binary(yt, yp), "f1_ci95": bootstrap_ci(yt, yp)}
        if any(p["gold"].get("verdict") for p in preds):
            m["verdict_acc"] = round(sum(p["pred"]["verdict"] == p["gold"].get("verdict") for p in preds) / len(preds), 4)
        metrics[name.replace(".jsonl", "")] = m

    chats = [p for p in out if "prefix_flags" in p]
    metrics["early_warning"] = early_warning([{"payment_turn": p["gold"].get("payment_turn"), "prefix_flags": p["prefix_flags"]}
                                              for p in chats if p["gold"]["is_scam"]])
    metrics["prefix_fpr_legit_chats"] = prefix_fpr([p for p in chats if not p["gold"]["is_scam"]])
    langs = {}
    for lang in ("en", "hinglish", "hi"):
        sub = [p for p in out if p["set"] in ("T2", "T3", "T5") and p["language"] == lang]
        if sub:
            langs[lang] = binary([p["gold"]["is_scam"] for p in sub], [p["positive"] for p in sub])
    metrics["by_language_authored"] = langs
    metrics["seconds"] = round(time.time() - t0, 1)

    (INTEL / "results").mkdir(exist_ok=True)
    with open(INTEL / "results/A_predictions.jsonl", "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    (INTEL / "results/A_metrics.json").write_text(json.dumps(metrics, indent=1))
    print(json.dumps(metrics, indent=1))


if __name__ == "__main__":
    main()

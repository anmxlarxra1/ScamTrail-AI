"""Hybrid check on DEV data only (decided before C's frozen-test numbers are final).
A = original ScamShield retrained on the grouped train split (in memory, no pickle).
Hybrids declared up front:
  D1: positive if C positive OR A's ML probability >= 0.5
  D2: positive if C positive OR A's risk level == HIGH
Metric: EMSCAD-dev recall counted ONE posting per near-duplicate group (as in the test subset), FPR on genuine dev
postings, plus authored-DEV F1. Choose the hybrid only if per-group recall improves and FPR <= 10%.
Writes results/hybrid_dev.json and results/A_dev_predictions.jsonl. Run with the backend venv:
  backend/.venv/bin/python intel/eval/hybrid_dev.py
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

INTEL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(INTEL / "eval"), str(INTEL)]
import baseline_a as A  # noqa: E402
from metrics import binary  # noqa: E402

fm, _ = A.train_model()
dev = [json.loads(l) for f in ("emscad_dev_v2.jsonl", "DEV.jsonl") for l in open(INTEL / "data/dev" / f, encoding="utf-8")]
C = {json.loads(l)["id"]: json.loads(l) for l in open(INTEL / "results/C_run2_dev_predictions.jsonl", encoding="utf-8")}
rows = []
for r in dev:
    a = A.analyse(r["text"])
    p_ml = float(fm.pipeline.predict_proba([A.normalize_text(r["text"])])[0, 1])
    c = C[r["id"]]["positive"]
    rows.append({"id": r["id"], "group": r.get("group_id"), "gold": r["gold"]["is_scam"], "emscad": r["id"].startswith("emscad"),
                 "A": a["verdict"] in ("likely_scam", "suspicious"), "A_high": a["verdict"] == "likely_scam", "A_ml": p_ml >= 0.5,
                 "C": c, "D1": c or p_ml >= 0.5, "D2": c or a["verdict"] == "likely_scam"})
with open(INTEL / "results/A_dev_predictions.jsonl", "w") as f:
    for x in rows:
        f.write(json.dumps(x) + "\n")


def per_group_recall(sys_key):
    first = {}
    for x in rows:
        if x["emscad"] and x["gold"] and x["group"] not in first:
            first[x["group"]] = x[sys_key]
    return round(sum(first.values()) / len(first), 4), len(first)


out = {}
for k in ("A", "A_ml", "C", "D1", "D2"):
    em = [x for x in rows if x["emscad"]]; au = [x for x in rows if not x["emscad"]]
    rec, ng = per_group_recall(k)
    out[k] = {"emscad_per_group_recall": rec, "groups": ng,
              "emscad_fpr": binary([x["gold"] for x in em], [x[k] for x in em])["fpr"],
              "authored_f1": binary([x["gold"] for x in au], [x[k] for x in au])["f1"]}
    print(k, out[k])
best = max(("D1", "D2"), key=lambda k: (out[k]["emscad_fpr"] <= 0.10, out[k]["emscad_per_group_recall"], -out[k]["emscad_fpr"]))
ok = out[best]["emscad_fpr"] <= 0.10 and out[best]["emscad_per_group_recall"] > out["C"]["emscad_per_group_recall"]
out["decision"] = best if ok else "C"
(INTEL / "results/hybrid_dev.json").write_text(json.dumps(out, indent=1))
print("DECISION (dev only):", out["decision"])

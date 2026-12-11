"""Apply the hybrid fixed on DEV (results/hybrid_dev.json, D1 = C OR classic-ML p>=0.5) to the frozen tests, once.
Writes results/D_predictions.jsonl (same format as A/B/C) so eval/summarise.py reports it as system D.
Run with the backend venv: backend/.venv/bin/python intel/eval/hybrid_test.py"""
from __future__ import annotations

import json
import sys
from pathlib import Path

INTEL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(INTEL / "eval"), str(INTEL)]
import baseline_a as A  # noqa: E402

decision = json.loads((INTEL / "results/hybrid_dev.json").read_text())["decision"]
assert decision == "D1", f"dev decision was {decision}; nothing to apply"
fm, _ = A.train_model()
ml = lambda t: float(fm.pipeline.predict_proba([A.normalize_text(t)])[0, 1]) >= 0.5  # noqa: E731
C = [json.loads(l) for l in open(INTEL / "results/C_predictions.jsonl", encoding="utf-8")]
tests = {json.loads(l)["id"]: json.loads(l) for f in (INTEL / "data/test").glob("*.jsonl") for l in open(f, encoding="utf-8")}
with open(INTEL / "results/D_predictions.jsonl", "w", encoding="utf-8") as f:
    for c in C:
        t = tests[c["id"]]
        a_pos = ml(t["text"])
        rec = {"id": c["id"], "set": c["set"], "language": c["language"], "gold": c["gold"], "system": "D",
               "pred": {"verdict": c["pred"]["verdict"], "c_positive": c["positive"], "classic_ml_positive": a_pos},
               "positive": c["positive"] or a_pos}
        if "prefix_flags" in c:
            rec["prefix_flags"] = {k: (v or ml("\n".join(t["turns"][: int(k)]))) for k, v in c["prefix_flags"].items()}
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
print("D_predictions written:", len(C))

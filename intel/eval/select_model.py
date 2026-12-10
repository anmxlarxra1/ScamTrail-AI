"""Choose the model for the final (frozen-test) evaluation using DEV data only.
Rules (fixed before any C result was seen):
  1. eligible if: JSON valid >= 95%, grounding >= 95%, EMSCAD-dev FPR <= 10%, authored-DEV F1 >= B's - 0.05
  2. among eligible, highest EMSCAD-dev recall (tie -> higher authored-DEV F1)
  3. (added after a tie was observed between run1 and run2 on rules 1-2) remaining tie -> lower EMSCAD-dev FPR
Usage: python eval/select_model.py   -> results/selection.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

INTEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INTEL))
from eval.metrics import binary  # noqa: E402

EMS = {json.loads(l)["id"] for l in open(INTEL / "data/dev/emscad_dev_v2.jsonl", encoding="utf-8")}
AUTH = {json.loads(l)["id"] for l in open(INTEL / "data/dev/DEV.jsonl", encoding="utf-8")}


def stats(path: Path) -> dict | None:
    if not path.exists():
        return None
    rows = {}
    for l in open(path, encoding="utf-8"):
        r = json.loads(l)
        rows[r["id"]] = r
    e = [r for i, r in rows.items() if i in EMS]
    a = [r for i, r in rows.items() if i in AUTH]
    if len(e) < len(EMS) or len(a) < len(AUTH):
        return {"incomplete": True, "emscad_done": len(e), "authored_done": len(a)}
    allr = e + a
    g = sum(r["pred"]["grounded"] for r in allr); u = sum(r["pred"]["ungrounded"] for r in allr)
    return {"emscad": binary([r["gold"]["is_scam"] for r in e], [r["positive"] for r in e]),
            "authored": binary([r["gold"]["is_scam"] for r in a], [r["positive"] for r in a]),
            "json_valid": round(sum(r["pred"]["json_valid"] for r in allr) / len(allr), 4),
            "grounding": round(g / (g + u), 4) if g + u else 1.0}


def main() -> None:
    cands = {"B": stats(INTEL / "results/B_dev_predictions.jsonl")}
    for p in sorted((INTEL / "results").glob("C_*_dev_predictions.jsonl")):
        cands[p.name[2:].replace("_dev_predictions.jsonl", "")] = stats(p)
    b_f1 = cands["B"]["authored"]["f1"]
    ranked = []
    for k, s in cands.items():
        if not s or s.get("incomplete") or k == "B":
            continue
        ok = s["json_valid"] >= 0.95 and s["grounding"] >= 0.95 and s["emscad"]["fpr"] <= 0.10 and s["authored"]["f1"] >= b_f1 - 0.05
        s["eligible"] = ok
        if ok:
            ranked.append((s["emscad"]["recall"], s["authored"]["f1"], -s["emscad"]["fpr"], k))
    ranked.sort(reverse=True)
    if len(ranked) > 1 and ranked[0][:3] == ranked[1][:3]:
        choice = None  # exact tie on every rule: do not pick by name
    else:
        choice = ranked[0][3] if ranked else None
    out = {"rules": __doc__.split("Usage")[0].strip(), "candidates": cands, "selected": choice}
    (INTEL / "results/selection.json").write_text(json.dumps(out, indent=1))
    for k, s in cands.items():
        if s and not s.get("incomplete"):
            print(k, "emscad R/FPR", s["emscad"]["recall"], s["emscad"]["fpr"], "| authored F1", s["authored"]["f1"],
                  "| json", s["json_valid"], "| grounded", s["grounding"], "| eligible", s.get("eligible", "-"))
        else:
            print(k, s)
    print("SELECTED:", choice)


if __name__ == "__main__":
    main()

"""Weakness analysis of a system on the DEV sets only (never on test). Usage: python eval/dev_analysis.py B"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

INTEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INTEL))
from eval.metrics import binary  # noqa: E402

s = sys.argv[1] if len(sys.argv) > 1 else "B"
rows = [json.loads(l) for l in open(INTEL / f"results/{s}_dev_predictions.jsonl", encoding="utf-8")]
yt = [r["gold"]["is_scam"] for r in rows]; yp = [r["positive"] for r in rows]
print("overall", binary(yt, yp))
for src in ("emscad", "authored"):
    sub = [r for r in rows if r["id"].startswith("emscad") == (src == "emscad")]
    print(src, binary([r["gold"]["is_scam"] for r in sub], [r["positive"] for r in sub]))
p = [r["pred"] for r in rows]
print("json_valid", sum(x["json_valid"] for x in p), "/", len(p), "| schema_ok", sum(x["schema_ok"] for x in p),
      "| grounded", sum(x["grounded"] for x in p), "ungrounded", sum(x["ungrounded"] for x in p),
      "| latency median", sorted(x["latency_s"] for x in p)[len(p) // 2])
print("schema errors", Counter(e for x in p for e in x["errors"]).most_common(8))
print("verdict confusion (gold->pred)", Counter((r["gold"].get("verdict", "scam" if r["gold"]["is_scam"] else "legit"), r["pred"]["verdict"]) for r in rows).most_common(12))
st = [(r["gold"]["stage"], (r["pred"]["json"] or {}).get("stage")) for r in rows if r["gold"].get("stage")]
print("stage acc", round(sum(a == b for a, b in st) / len(st), 3) if st else None, "errors", Counter((a, b) for a, b in st if a != b).most_common(6))
miss = Counter(); extra = Counter()
for r in rows:
    if "tactics" in r["gold"] and r["pred"]["json"]:
        g = set(r["gold"]["tactics"]); q = {t.get("tactic") for t in r["pred"]["json"].get("tactics") or [] if isinstance(t, dict)}
        miss.update(g - q); extra.update(q - g)
print("tactics missed", miss.most_common(6), "| tactics over-predicted", extra.most_common(6))
pf = [r for r in rows if "prefix_flags" in r and r["gold"]["is_scam"]]
print("early warning (dev chats)", [(r["id"], r["gold"].get("payment_turn"), r["prefix_flags"]) for r in pf])
print("errors:")
for r in rows:
    if r["positive"] != r["gold"]["is_scam"]:
        print(" ", r["id"], r["language"], "gold", r["gold"].get("verdict", r["gold"]["is_scam"]), "pred", r["pred"]["verdict"],
              "| expl:", ((r["pred"]["json"] or {}).get("explanation") or "")[:140].replace("\n", " "))

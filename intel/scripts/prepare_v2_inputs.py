"""v2 inputs (no Adaption calls here):
1. data/train/emscad_adapt_input_v2.csv: ~300 more REAL train-split fraud postings (unused, <=2 per group)
   + 300 genuine (100 hard negatives), excluding every posting already used in v1.
2. data/dev/emscad_dev_v2.jsonl: model-selection dev set from the EMSCAD DEV split (all usable fraud + 110 genuine).
Frozen test files are not touched.
"""
from __future__ import annotations

import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from emscad_text import posting_text  # noqa: E402
from schema import user_message  # noqa: E402
from scripts.prepare_emscad_adapt import CONTEXT, HARD_RE, MAX_CHARS  # noqa: E402

csv.field_size_limit(sys.maxsize)
SEED = 20261212


def main() -> None:
    sp = {r["job_id"]: (r["split"], r["group_id"]) for r in csv.DictReader(open(ROOT / "data/emscad_split.csv"))}
    used = {r["id"].split("-", 1)[1] for r in csv.DictReader(open(ROOT / "data/train/emscad_adapt_input.csv"))}
    rows = list(csv.DictReader(open(ROOT / "data/raw/emscad/fake_job_postings.csv", encoding="utf-8")))
    rng = random.Random(SEED)
    rng.shuffle(rows)
    per_group, fraud, hard, gen = Counter(), [], [], []
    for r in rows:
        s, g = sp[r["job_id"]]
        t = posting_text(r)
        if s != "train" or r["job_id"] in used or not (200 <= len(t) <= MAX_CHARS) or per_group[g] >= 2:
            continue
        if r["fraudulent"] == "1" and len(fraud) < 300:
            fraud.append(r); per_group[g] += 1
        elif r["fraudulent"] == "0" and per_group[g] < 1:
            if HARD_RE.search(t) and len(hard) < 100:
                hard.append(r); per_group[g] += 1
            elif len(gen) < 200:
                gen.append(r); per_group[g] += 1
    with open(ROOT / "data/train/emscad_adapt_input_v2.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "prompt", "context", "gold_is_scam", "is_hard_negative"])
        for r, sc, hd in [(r, True, False) for r in fraud] + [(r, False, True) for r in hard] + [(r, False, False) for r in gen]:
            w.writerow([f"emscad-{r['job_id']}", user_message("job_post", posting_text(r)), CONTEXT[sc], int(sc), int(hd)])
    # model-selection dev set (EMSCAD dev split only)
    dev_f = [r for r in rows if sp[r["job_id"]][0] == "dev" and r["fraudulent"] == "1" and len(posting_text(r)) >= 200]
    dev_g = [r for r in rows if sp[r["job_id"]][0] == "dev" and r["fraudulent"] == "0" and len(posting_text(r)) >= 200][:110]
    with open(ROOT / "data/dev/emscad_dev_v2.jsonl", "w", encoding="utf-8") as f:
        for r in dev_f + dev_g:
            f.write(json.dumps({"id": f"emscad-{r['job_id']}", "set": "DEV_emscad", "origin": "real", "source": "emscad",
                                "artifact_type": "job_post", "language": "en", "text": posting_text(r),
                                "gold": {"is_scam": r["fraudulent"] == "1"}, "group_id": sp[r["job_id"]][1]}, ensure_ascii=False) + "\n")
    print({"v2_fraud": len(fraud), "v2_hard_neg": len(hard), "v2_genuine": len(gen), "dev_fraud": len(dev_f), "dev_genuine": len(dev_g)})


if __name__ == "__main__":
    main()

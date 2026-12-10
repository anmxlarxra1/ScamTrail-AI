"""Final training set: merged QC over all Adaption outputs + Hinglish/Hindi oversampling (x2), written as
data/train/train_v1.jsonl (with metadata) and data/train/scamtrail-train-v1.csv (prompt, completion only, for upload).
Usage: python scripts/build_train.py"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/adaption"
INPUTS = ["_emscad_partial.jsonl", "invent_s1_india_posts.jsonl", "invent_s2_chats_by_stage.jsonl",
          "invent_s3_hard_negatives.jsonl", "invent_s4_ambiguous_short.jsonl"]
OVERSAMPLE = {"hinglish": 2, "hi": 2}  # total copies per row (no new information; weighting only)


def main() -> None:
    files = [str(RAW / f) for f in INPUTS if (RAW / f).exists()]
    missing = [f for f in INPUTS if not (RAW / f).exists()]
    qc = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/qc_train.py"), "train_v1_qc", *files],
                        capture_output=True, text=True, check=True)
    rows = [json.loads(l) for l in open(ROOT / "data/train/train_v1_qc.jsonl", encoding="utf-8")]
    out = []
    for r in rows:
        for k in range(OVERSAMPLE.get(r["language"], 1)):
            out.append({**r, "copy": k})
    with open(ROOT / "data/train/train_v1.jsonl", "w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(ROOT / "data/train/scamtrail-train-v1.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["prompt", "completion"])
        for r in out:
            w.writerow([r["prompt"], r["completion"]])
    is_scam = lambda r: r["verdict"] in ("likely_scam", "suspicious")  # noqa: E731
    report = {"missing_inputs": missing, "qc": json.loads(qc.stdout), "unique_rows": len(rows), "rows_with_oversampling": len(out),
              "class_balance_unique": {"scam_or_suspicious": sum(map(is_scam, rows)), "legit_or_insufficient": len(rows) - sum(map(is_scam, rows))},
              "languages_unique": Counter(r["language"] for r in rows), "languages_weighted": Counter(r["language"] for r in out),
              "by_source": Counter(r["source"] for r in rows), "artifacts": Counter(r["artifact_type"] for r in rows)}
    (ROOT / "results/train_v1_report.json").write_text(json.dumps(report, indent=1, default=dict))
    print(json.dumps(report, indent=1, default=dict))


if __name__ == "__main__":
    main()

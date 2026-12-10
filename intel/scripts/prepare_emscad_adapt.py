"""Select 450 REAL EMSCAD *train-split* postings as raw input for Adaption Adaptive Data.

- one posting per near-duplicate group (diversity), train split only (test/dev groups excluded by construction)
- 150 fraudulent + 300 genuine; 100 of the genuine are 'hard negatives' (remote / entry-level / data entry /
  high pay / no-experience wording) so the model learns that scam-looking keywords are not proof
- postings capped at 3,500 characters (cost + context), same text format as the test sets
Columns: id, prompt (= schema.user_message), context (ground-truth label hint for Adaptive Data), gold_is_scam
"""
from __future__ import annotations

import csv
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from emscad_text import posting_text  # noqa: E402
from schema import user_message  # noqa: E402

csv.field_size_limit(sys.maxsize)
SEED, N_FRAUD, N_GENUINE, N_HARD = 20261211, 150, 300, 100
MAX_CHARS = 3500
HARD_RE = re.compile(r"\b(work from home|remote|data entry|no experience|entry level|part[- ]time|immediate start|high pay|earn)\b", re.I)
CONTEXT = {
    True: ("GROUND TRUTH (EMSCAD human label): this posting is FRAUDULENT. Output verdict likely_scam or suspicious. "
           "Quote only exact substrings of the posting as evidence; if no clear red flag is quotable, give fewer tactics, never invented ones."),
    False: ("GROUND TRUTH (EMSCAD human label): this posting is GENUINE. Output verdict likely_legit, scam_family none and no tactics, "
            "unless an exact quote shows a genuinely ambiguous signal (then suspicious). Cite nothing that is not in the posting."),
}


def main() -> None:
    split = {r["job_id"]: (r["split"], r["group_id"]) for r in csv.DictReader(open(ROOT / "data/emscad_split.csv"))}
    rows = [r for r in csv.DictReader(open(ROOT / "data/raw/emscad/fake_job_postings.csv", encoding="utf-8"))
            if split[r["job_id"]][0] == "train"]
    rng = random.Random(SEED)
    rng.shuffle(rows)
    seen, fraud, hard, genuine = set(), [], [], []
    for r in rows:
        g = split[r["job_id"]][1]
        text = posting_text(r)
        if g in seen or len(text) < 200 or len(text) > MAX_CHARS:
            continue
        seen.add(g)
        if r["fraudulent"] == "1":
            if len(fraud) < N_FRAUD:
                fraud.append(r)
        elif HARD_RE.search(text) and len(hard) < N_HARD:
            hard.append(r)
        elif len(genuine) < N_GENUINE - N_HARD:
            genuine.append(r)
    picked = [(r, True, False) for r in fraud] + [(r, False, True) for r in hard] + [(r, False, False) for r in genuine]
    out = ROOT / "data/train/emscad_adapt_input.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "prompt", "context", "gold_is_scam", "is_hard_negative"])
        for r, is_scam, is_hard in picked:
            w.writerow([f"emscad-{r['job_id']}", user_message("job_post", posting_text(r)), CONTEXT[is_scam], int(is_scam), int(is_hard)])
    print({"fraud": len(fraud), "hard_negative": len(hard), "genuine": len(genuine), "file": str(out.relative_to(ROOT)),
           "chars_total": sum(len(posting_text(r)) for r, _, _ in picked)})


if __name__ == "__main__":
    main()

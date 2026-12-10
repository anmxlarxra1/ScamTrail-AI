"""Leakage-safe grouped split of EMSCAD (real postings) -> frozen T1 test + dev + train pool.

Groups = connected components of
  (a) near-duplicate postings (MinHash LSH, Jaccard >= 0.7 on word 5-gram shingles), and
  (b) identical non-empty company_profile (same employer/template).
Whole groups go to one split, so templates never span train and test.

Outputs (intel/data/):
  emscad_split.csv        job_id, group_id, split(train|dev|test), fraudulent
  test/T1_emscad_full.jsonl   all test postings (baseline A, natural ~5% prevalence)
  test/T1_emscad_llm.jsonl    stratified subsample for LLM systems (B/C): 75 fraud + 225 genuine
  dev/emscad_dev.jsonl        60 postings for prompt/threshold tuning only
Usage: python scripts/split_emscad.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

from datasketch import MinHash, MinHashLSH

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/emscad/fake_job_postings.csv"
SEED = 20261210
TEST_FRAC, DEV_FRAC = 0.15, 0.05
LLM_FRAUD, LLM_GENUINE = 75, 225
FIELDS = ["title", "location", "department", "salary_range", "company_profile", "description",
          "requirements", "benefits", "employment_type", "required_experience", "required_education",
          "industry", "function"]
csv.field_size_limit(sys.maxsize)


def posting_text(r: dict) -> str:
    """Human-readable posting as the user would paste it (same text for A, B and C)."""
    parts = []
    for f in FIELDS:
        v = (r.get(f) or "").strip()
        if v:
            parts.append(f"{f.replace('_', ' ').title()}: {v}")
    return "\n".join(parts)


def shingles(text: str, n: int = 5) -> set[str]:
    w = re.sub(r"[^a-z0-9 ]", " ", text.lower()).split()
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))}


class DSU:
    def __init__(self, n): self.p = list(range(n))
    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x
    def union(self, a, b): self.p[self.find(a)] = self.find(b)


def main() -> None:
    rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
    texts = [posting_text(r) for r in rows]
    n = len(rows)
    dsu = DSU(n)

    lsh = MinHashLSH(threshold=0.7, num_perm=64)
    for i, t in enumerate(texts):
        m = MinHash(num_perm=64, seed=1)
        for s in shingles(t):
            m.update(s.encode())
        for j in lsh.query(m):
            dsu.union(i, int(j))
        lsh.insert(str(i), m)

    by_company = defaultdict(list)
    for i, r in enumerate(rows):
        cp = (r.get("company_profile") or "").strip()
        if len(cp) > 30:
            by_company[hashlib.sha1(cp.encode()).hexdigest()].append(i)
    for members in by_company.values():
        for k in members[1:]:
            dsu.union(members[0], k)

    groups = defaultdict(list)
    for i in range(n):
        groups[dsu.find(i)].append(i)
    # stratify groups by whether they contain fraud, then shuffle and fill test/dev by row budget
    rng = random.Random(SEED)
    split = {}
    for has_fraud in (True, False):
        gs = [g for g in groups.values() if any(rows[i]["fraudulent"] == "1" for i in g) == has_fraud]
        rng.shuffle(gs)
        total = sum(len(g) for g in gs)
        filled = {"test": 0, "dev": 0}
        for g in gs:
            if filled["test"] < TEST_FRAC * total and len(g) < 0.05 * total:
                s = "test"
            elif filled["dev"] < DEV_FRAC * total and len(g) < 0.05 * total:
                s = "dev"
            else:
                s = "train"
            if s != "train":
                filled[s] += len(g)
            for i in g:
                split[i] = s

    out = ROOT / "data"
    (out / "test").mkdir(parents=True, exist_ok=True)
    (out / "dev").mkdir(parents=True, exist_ok=True)
    with open(out / "emscad_split.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["job_id", "group_id", "split", "fraudulent"])
        for i, r in enumerate(rows):
            w.writerow([r["job_id"], dsu.find(i), split[i], r["fraudulent"]])

    def rec(i: int, sid: str) -> dict:
        lab = int(rows[i]["fraudulent"])
        return {"id": f"emscad-{rows[i]['job_id']}", "set": sid, "origin": "real", "source": "emscad",
                "artifact_type": "job_post", "language": "en", "text": texts[i],
                "gold": {"is_scam": bool(lab)}, "group_id": dsu.find(i)}

    test_idx = [i for i in range(n) if split[i] == "test"]
    dev_idx = [i for i in range(n) if split[i] == "dev"]
    with open(out / "test/T1_emscad_full.jsonl", "w", encoding="utf-8") as f:
        for i in test_idx:
            f.write(json.dumps(rec(i, "T1_full"), ensure_ascii=False) + "\n")
    # LLM subsample: at most one posting per group, so near-duplicates are not double-counted
    rng2 = random.Random(SEED + 1)
    seen, fr, ge = set(), [], []
    for i in rng2.sample(test_idx, len(test_idx)):
        g = dsu.find(i)
        if g in seen:
            continue
        seen.add(g)
        (fr if rows[i]["fraudulent"] == "1" else ge).append(i)
    llm = fr[:LLM_FRAUD] + ge[:LLM_GENUINE]
    with open(out / "test/T1_emscad_llm.jsonl", "w", encoding="utf-8") as f:
        for i in sorted(llm):
            f.write(json.dumps(rec(i, "T1_llm"), ensure_ascii=False) + "\n")
    dev_pick = rng2.sample(dev_idx, min(60, len(dev_idx)))
    with open(out / "dev/emscad_dev.jsonl", "w", encoding="utf-8") as f:
        for i in dev_pick:
            f.write(json.dumps(rec(i, "dev"), ensure_ascii=False) + "\n")

    def stats(idx):
        return {"rows": len(idx), "fraud": sum(rows[i]["fraudulent"] == "1" for i in idx)}
    tr = [i for i in range(n) if split[i] == "train"]
    gid = lambda idx: {dsu.find(i) for i in idx}  # noqa: E731
    assert not (gid(tr) & gid(test_idx)) and not (gid(dev_idx) & gid(test_idx)), "group leakage"
    print(json.dumps({"groups": len(groups), "largest_group": max(len(g) for g in groups.values()),
                      "train": stats(tr), "dev": stats(dev_idx), "test": stats(test_idx),
                      "test_llm": {"fraud": len(fr[:LLM_FRAUD]), "genuine": len(ge[:LLM_GENUINE])}}, indent=1))


if __name__ == "__main__":
    main()

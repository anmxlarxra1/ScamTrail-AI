"""QC for training rows produced by Adaption (Adaptive Data / Invent) -> data/train/train.jsonl

Input: one or more CSV/JSONL files with prompt + completion columns (auto-detects
prompt|enhanced_prompt and completion|enhanced_completion). Optional per-row gold (gold_is_scam).
Checks, in order (each drop is counted by reason):
 1. prompt contains our ARTIFACT block; completion parses as JSON
 2. schema valid (schema.validate); ungrounded tactics are REMOVED (never trained on)
 3. EMSCAD rows: verdict must agree with the human label
 4. consistency: scam verdict needs >=1 grounded tactic; legit needs none
 5. held-out family: no task_scam label or task/top-up wording (keeps T4 unseen)
 6. PII: real-looking phone/email/Aadhaar/PAN/card -> drop
 7. near-duplicates (MinHash 5-gram, Jaccard>=0.6) within train and vs ALL test+dev texts -> drop
Usage: python scripts/qc_train.py out_name in1 [in2 ...]
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

from datasketch import MinHash, MinHashLSH

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from schema import HELD_OUT_FAMILIES, extract_json, user_message, validate  # noqa: E402

csv.field_size_limit(sys.maxsize)
ART_RE = re.compile(r"ARTIFACT_TYPE: (\w+)\nARTIFACT:\n(.*)", re.S)
TASK_RE = re.compile(r"\b(top[- ]?up|recharge task|unlock (?:tasks?|withdrawal)|prepaid task|combo (?:task|order)|like (?:youtube )?videos|rate (?:hotels|products)|5 star rating)\b", re.I)
PII_RE = re.compile(r"(\b[6-9]\d{9}\b|\b\d{4}[ -]\d{4}[ -]\d{4}\b|\b[A-Z]{5}\d{4}[A-Z]\b|\b(?:\d[ -]?){15,18}\d\b|[\w.+-]+@(?!example\.)[\w-]+\.(?:com|in|net|org)\b)")
ALLOWED_EMAIL_HINT = re.compile(r"@((gmail|yahoo|outlook|hotmail|rediffmail)\.com\b|[\w.-]*example[\w.-]*)", re.I)  # free-mail is a signal; local part is fictional


def shingles(t: str, n: int = 5) -> set[str]:
    w = re.sub(r"[^\w ]", " ", t.lower()).split()
    return {" ".join(w[i:i + n]) for i in range(max(1, len(w) - n + 1))}


def mh(t: str) -> MinHash:
    m = MinHash(num_perm=64, seed=1)
    for s in shingles(t):
        m.update(s.encode())
    return m


def read_rows(path: Path) -> list[dict]:
    if path.suffix == ".jsonl":
        return [json.loads(l) for l in open(path, encoding="utf-8")]
    return list(csv.DictReader(open(path, encoding="utf-8")))


def pick(r: dict, *keys: str) -> str:
    for k in keys:
        if r.get(k):
            return r[k]
    return ""


def main() -> None:
    out_name, inputs = sys.argv[1], [Path(p) for p in sys.argv[2:]]
    lsh = MinHashLSH(threshold=0.6, num_perm=64)
    for p in list((ROOT / "data/test").glob("*.jsonl")) + list((ROOT / "data/dev").glob("*.jsonl")):
        for r in map(json.loads, open(p, encoding="utf-8")):
            lsh.insert(f"EVAL::{p.stem}::{r['id']}", mh(r["text"]))
    reasons, kept, stats = Counter(), [], Counter()
    for path in inputs:
        for i, r in enumerate(read_rows(path)):
            prompt = pick(r, "enhanced_prompt", "prompt")
            comp = pick(r, "enhanced_completion", "completion")
            m = ART_RE.search(prompt)
            if not m:
                reasons["no_artifact_block"] += 1; continue
            atype, artifact = m.group(1), m.group(2).strip()
            # input-level filters first (attribution of drops is then unambiguous)
            if TASK_RE.search(artifact):
                reasons["held_out_family"] += 1; continue
            hits_pii = [x for x in PII_RE.findall(artifact) if not ALLOWED_EMAIL_HINT.search(x)]
            if hits_pii:
                # Repair instead of drop: replace each real-looking value with a fictional one, identically in the
                # artifact AND the completion (so evidence stays verbatim). Aadhaar/PAN/card-like values -> drop.
                fixed = True
                for x in set(hits_pii):
                    if re.fullmatch(r"[6-9]\d{9}", x):
                        rep = x[:2] + "XXXXXX" + x[-2:]
                    elif "@" in x:
                        local, dom = x.split("@", 1)
                        rep = f"{local}@{dom.split('.')[0].lower()}-example.in"
                    else:
                        fixed = False
                        break
                    artifact, comp = artifact.replace(x, rep), comp.replace(x, rep)
                if not fixed or [x for x in PII_RE.findall(artifact) if not ALLOWED_EMAIL_HINT.search(x)]:
                    reasons["pii"] += 1; continue
                stats["pii_repaired_rows"] += 1
            m_ = mh(artifact)
            hits = lsh.query(m_)
            if any(h.startswith("EVAL::") for h in hits):
                reasons["near_dup_of_eval"] += 1; continue
            if hits:
                reasons["near_dup_in_train"] += 1; continue
            obj = extract_json(comp)
            if obj is None:
                reasons["invalid_json"] += 1; continue
            tactics = obj.get("tactics") if isinstance(obj.get("tactics"), list) else []
            v0 = validate(obj, artifact)
            obj["tactics"] = [t for t in tactics if isinstance(t, dict) and validate({**obj, "tactics": [t]}, artifact).grounded == 1]
            stats["tactics_removed_ungrounded"] += v0.ungrounded
            v = validate(obj, artifact)
            if not v.ok:
                reasons["schema:" + ",".join(sorted(set(e.split(":")[0] + ":" + e.split(":")[1] for e in v.errors)))[:60]] += 1; continue
            gold = r.get("gold_is_scam")
            if gold not in (None, ""):
                if bool(int(gold)) != (obj["verdict"] in ("likely_scam", "suspicious")):
                    reasons["disagrees_with_human_label"] += 1; continue
            if obj["verdict"] == "likely_scam" and not obj["tactics"]:
                reasons["scam_without_grounded_tactic"] += 1; continue
            if obj["verdict"] == "likely_legit" and obj["tactics"]:
                obj["tactics"] = []  # legit rows carry no red flags
            if obj["scam_family"] in HELD_OUT_FAMILIES:
                reasons["held_out_family"] += 1; continue
            rid = f"{r.get('id') or path.stem}-{i}"
            lsh.insert(f"TRAIN::{rid}", m_)
            kept.append({"id": rid, "source": path.stem, "prompt": user_message(atype, artifact),
                         "completion": json.dumps(obj, ensure_ascii=False), "verdict": obj["verdict"],
                         "language": obj["language"], "artifact_type": atype, "scam_family": obj["scam_family"]})
    out = ROOT / "data/train" / f"{out_name}.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for k in kept:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")
    print(json.dumps({"kept": len(kept), "dropped": dict(reasons), **stats,
                      "verdicts": Counter(k["verdict"] for k in kept), "languages": Counter(k["language"] for k in kept),
                      "artifact_types": Counter(k["artifact_type"] for k in kept), "families": Counter(k["scam_family"] for k in kept)},
                     indent=1, default=dict))


if __name__ == "__main__":
    main()

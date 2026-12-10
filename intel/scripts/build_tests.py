"""Compile authored test blocks (data/test/authored/*.txt) + external slices into frozen JSONL.

Validates: unique ids, enum values, every gold evidence quote grounded in the text,
payment_turn within the artifact, held-out family only in T4, consistency of verdict vs family.
Writes data/test/<SET>.jsonl and refreshes data/test/SHA256SUMS. Fails loudly on any error.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from schema import ARTIFACT_TYPES, LANGUAGES, SCAM_FAMILIES, STAGES, TACTICS, VERDICTS, is_grounded, is_positive  # noqa: E402

TEST = ROOT / "data/test"


def parse_blocks(path: Path) -> list[dict]:
    items, cur = [], None
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.startswith("#") and cur is None:
            continue
        if raw.startswith("=== "):
            if cur:
                items.append(cur)
            f = [x.strip() for x in raw[4:].split("|")]
            cur = {"id": f[0], "artifact_type": f[1], "language": f[2], "verdict": f[3], "stage": f[4],
                   "scam_family": f[5], "payment_turn": None if f[6] == "-" else int(f[6]), "lines": []}
        elif raw.startswith("tactics:"):
            cur["tactics"] = [t.strip() for t in raw[8:].split(",") if t.strip()]
        elif raw.startswith("evidence:"):
            cur["evidence"] = [e.strip() for e in raw[9:].split("||") if e.strip()]
        elif raw.strip():
            cur["lines"].append(raw.rstrip())
    if cur:
        items.append(cur)
    return items


def to_record(b: dict, set_name: str) -> dict:
    text = "\n".join(b["lines"])
    errs = []
    if b["artifact_type"] not in ARTIFACT_TYPES: errs.append("artifact_type")
    if b["language"] not in LANGUAGES: errs.append("language")
    if b["verdict"] not in VERDICTS: errs.append("verdict")
    if b["stage"] not in STAGES: errs.append("stage")
    if b["scam_family"] not in SCAM_FAMILIES: errs.append("family")
    for t in b.get("tactics", []):
        if t not in TACTICS: errs.append(f"tactic:{t}")
    for e in b.get("evidence", []):
        if not is_grounded(e, text): errs.append(f"ungrounded:{e!r}")
    if b["payment_turn"] is not None and not (1 <= b["payment_turn"] <= len(b["lines"])): errs.append("payment_turn")
    if b["scam_family"] == "task_scam" and set_name != "T4": errs.append("held-out family outside T4")
    if b["verdict"] == "likely_scam" and b["scam_family"] == "none": errs.append("scam without family")
    if b["verdict"] == "likely_legit" and (b.get("tactics") or b["scam_family"] != "none"): errs.append("legit with tactics/family")
    if errs:
        raise ValueError(f"{b['id']}: {errs}")
    return {"id": b["id"], "set": set_name, "origin": "synthetic_authored", "source": "scamtrail_authored",
            "artifact_type": b["artifact_type"], "language": b["language"], "text": text,
            "turns": b["lines"] if b["artifact_type"] == "chat" else None,
            "gold": {"is_scam": is_positive(b["verdict"]), "verdict": b["verdict"], "stage": b["stage"],
                     "scam_family": b["scam_family"], "tactics": b.get("tactics", []), "evidence": b.get("evidence", []),
                     "payment_turn": b["payment_turn"]}}


def trilingual() -> list[dict]:
    p = ROOT / "data/raw/trilingual_fraud_consumer_protection_v2/trilingual_fraud_consumer_protection_v2.csv"
    out = []
    for i, r in enumerate(csv.DictReader(open(p, encoding="utf-8-sig"))):
        lang = "en" if r["language"].strip().lower() == "english" and r["code_mixed"].strip().lower() == "no" else "hinglish"
        out.append({"id": f"tri-{i:03d}", "set": "T6_external", "origin": "synthetic_third_party",
                    "source": "karanverma19/trilingual_fraud_consumer_protection_v2 (MIT)", "artifact_type": "sms",
                    "language": lang, "language_raw": r["language"], "text": r["text"].strip(), "turns": None,
                    "gold": {"is_scam": r["label"].strip().lower() == "scam", "sub_type": r["sub_type"]}})
    return out


def main() -> None:
    sets = {"T2": "T2_en.txt", "T3": "T3_hinglish.txt", "T4": "T4_task_scam_unseen.txt", "T5": "T5_india_posts.txt"}
    seen, summary = set(), {}
    for s, fn in sets.items():
        recs = [to_record(b, s) for b in parse_blocks(TEST / "authored" / fn)]
        for r in recs:
            assert r["id"] not in seen, f"duplicate id {r['id']}"
            seen.add(r["id"])
        with open(TEST / f"{s}.jsonl", "w", encoding="utf-8") as f:
            for r in recs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        summary[s] = {"n": len(recs), "scam": sum(r["gold"]["is_scam"] for r in recs),
                      "chats_with_payment_turn>1": sum(1 for r in recs if (r["gold"]["payment_turn"] or 0) > 1)}
    dev = [to_record(b, "DEV") for b in parse_blocks(ROOT / "data/dev/authored/DEV.txt")]
    for r in dev:
        assert r["id"] not in seen, f"duplicate id {r['id']}"
    with open(ROOT / "data/dev/DEV.jsonl", "w", encoding="utf-8") as f:
        for r in dev:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary["DEV"] = {"n": len(dev), "scam": sum(r["gold"]["is_scam"] for r in dev)}
    ext = trilingual()
    with open(TEST / "T6_external.jsonl", "w", encoding="utf-8") as f:
        for r in ext:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary["T6_external"] = {"n": len(ext), "scam": sum(r["gold"]["is_scam"] for r in ext)}

    lines = []
    for p in sorted(TEST.glob("*.jsonl")) + sorted((ROOT / "data/dev").glob("*.jsonl")) + [ROOT / "data/emscad_split.csv"]:
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT / 'data')}")
    (TEST / "SHA256SUMS").write_text("\n".join(lines) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()

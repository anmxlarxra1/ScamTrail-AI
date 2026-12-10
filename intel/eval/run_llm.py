"""Systems B (base) and C (base + Adaption LoRA): identical prompt, greedy decoding, same parser.

Usage:
  python eval/run_llm.py --system B --model models/gemma-3-text-4b-it-4bit
  python eval/run_llm.py --system C --model models/gemma-3-text-4b-it-4bit --adapter models/scamtrail-mlx-adapter
Resumable: predictions are appended to results/<S>_predictions.jsonl and skipped on restart.
Then: python eval/summarise.py
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

INTEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(INTEL))

from mlx_lm import generate, load  # noqa: E402
from mlx_lm.sample_utils import make_sampler  # noqa: E402

from schema import SCHEMA_VERSION, extract_json, user_message, validate  # noqa: E402

SETS = ["T2.jsonl", "T3.jsonl", "T4.jsonl", "T5.jsonl", "T6_external.jsonl", "T1_emscad_llm.jsonl"]
MAX_TOKENS = 450
MAX_CHARS = 6000  # long EMSCAD postings: same cap for B and C (A sees full text; noted in results)


class Runner:
    def __init__(self, model_path: str, adapter: str | None):
        self.model, self.tok = load(model_path, adapter_path=adapter)
        self.sampler = make_sampler(temp=0.0)

    def __call__(self, artifact_type: str, text: str) -> dict:
        msgs = [{"role": "user", "content": user_message(artifact_type, text[:MAX_CHARS])}]
        try:  # Qwen3.x: disable 'thinking' so B and C both emit JSON directly
            prompt = self.tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
        except TypeError:
            prompt = self.tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        t0 = time.time()
        raw = generate(self.model, self.tok, prompt=prompt, max_tokens=MAX_TOKENS, sampler=self.sampler, verbose=False)
        dt = time.time() - t0
        obj = extract_json(raw)
        v = validate(obj, text)
        verdict = (obj or {}).get("verdict")
        return {"raw": raw, "json": obj, "json_valid": obj is not None, "schema_ok": v.ok, "errors": v.errors,
                "grounded": v.grounded, "ungrounded": v.ungrounded, "verdict": verdict,
                "positive": verdict in ("likely_scam", "suspicious"), "latency_s": round(dt, 2)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", required=True, choices=["B", "C"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter")
    ap.add_argument("--sets", nargs="*", default=SETS)
    ap.add_argument("--data-dir", default="data/test", help="data/dev for weakness analysis")
    ap.add_argument("--tag", default="", help="suffix for output file, e.g. _dev")
    ap.add_argument("--cooldown", type=float, default=0.0, help="seconds to pause between items (thermal relief on fanless Macs)")
    a = ap.parse_args()
    out_path = INTEL / f"results/{a.system}{a.tag}_predictions.jsonl"
    done = set()
    if out_path.exists():
        done = {json.loads(l)["id"] for l in open(out_path, encoding="utf-8")}
    run = Runner(str(INTEL / a.model) if not Path(a.model).is_absolute() else a.model,
                 str(INTEL / a.adapter) if a.adapter and not Path(a.adapter).is_absolute() else a.adapter)
    with open(out_path, "a", encoding="utf-8") as f:
        for name in a.sets:
            for line in open(INTEL / a.data_dir / name, encoding="utf-8"):
                r = json.loads(line)
                if r["id"] in done:
                    continue
                pred = run(r["artifact_type"], r["text"])
                rec = {"id": r["id"], "set": r["set"], "language": r["language"], "gold": r["gold"],
                       "system": a.system, "schema_version": SCHEMA_VERSION, "pred": pred, "positive": pred["positive"]}
                gold = r["gold"]
                if r.get("turns") and (gold.get("payment_turn") or not gold["is_scam"]):
                    upto = len(r["turns"]) - 1 if gold["is_scam"] else len(r["turns"])
                    rec["prefix_flags"] = {}
                    for k in range(1, upto + 1):
                        if k == len(r["turns"]):
                            rec["prefix_flags"][k] = pred["positive"]
                            continue
                        rec["prefix_flags"][k] = run("chat", "\n".join(r["turns"][:k]))["positive"]
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                print(r["id"], pred["verdict"], pred["latency_s"], flush=True)
                if a.cooldown:
                    time.sleep(a.cooldown)


if __name__ == "__main__":
    main()

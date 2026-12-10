"""After an approved AutoScientist run succeeds: download best checkpoint, convert, evaluate C, summarise.
Usage: python scripts/after_training.py <run_id> <label>   (dev-set evaluation only; frozen tests run separately for the selected model)
- downloads the .tgz (free), extracts ONLY adapter_config.json + *.safetensors (no pickles, no code)
- converts PEFT -> MLX adapter (models/scamtrail-mlx-adapter)
- runs system C on the SAME frozen test sets as A and B, then eval/summarise.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
os.environ["ADAPTION_API_KEY"] = dotenv_values(ROOT / ".env")["ADAPTION_API_KEY"]
from adaption import Adaption  # noqa: E402

run_id, label = sys.argv[1], sys.argv[2]  # e.g. <run_id> run1
c = Adaption()
info = c.autoscientist.get(run_id).to_dict()
print(json.dumps({k: v for k, v in info.items() if k in ("status", "model", "best_win_rate", "iterations", "best_iteration")}, default=str))
(ROOT / f"results/autoscientist_{label}.json").write_text(json.dumps(info, indent=1, default=str))

tgz = ROOT / f"models/autoscientist-{run_id}.tgz"
if not tgz.exists():
    with c.autoscientist.with_streaming_response.download(run_id) as r:
        r.stream_to_file(tgz)
peft = ROOT / f"models/peft-{label}"
peft.mkdir(parents=True, exist_ok=True)
# Archive is a Zstandard tar (.tar.zst): extract ONLY the adapter files with bsdtar (no paths, no other members).
for member in ("./adapter_config.json", "./adapter_model.safetensors", "./chat_template.jinja"):
    subprocess.run(["tar", "-xf", str(tgz), "-C", str(peft), "-s", ",^.*/,,", member], check=True)
print("extracted:", sorted(p.name for p in peft.iterdir()))

py = str(ROOT / ".venv/bin/python")
import fcntl  # one local GPU job at a time (C1/C2 evaluations never overlap)
_lock = open(ROOT / "results/.gpu.lock", "w")
fcntl.flock(_lock, fcntl.LOCK_EX)
subprocess.run([py, "scripts/peft_to_mlx.py", str(peft), "models/qwen3.5-4b-4bit", f"models/adapter-{label}"], cwd=ROOT, check=True)
subprocess.run([py, "-W", "ignore", "eval/run_llm.py", "--system", "C", "--model", "models/qwen3.5-4b-4bit",
                "--adapter", f"models/adapter-{label}", "--data-dir", "data/dev", "--sets", "DEV.jsonl", "emscad_dev_v2.jsonl",
                "--tag", f"_{label}_dev", "--cooldown", "4"], cwd=ROOT, check=True)
print("DEV-EVAL-DONE", label)

"""AutoScientist launch for ScamTrail run 1. Prints the exact payload; launches ONLY with --confirm.
Usage: python scripts/launch_training.py <dataset_id> [--confirm]"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
os.environ["ADAPTION_API_KEY"] = dotenv_values(ROOT / ".env")["ADAPTION_API_KEY"]
from adaption import Adaption  # noqa: E402

ds = sys.argv[1]
PAYLOAD = dict(
    dataset_id=ds,
    model="Qwen/Qwen3.5-4B",
    training_method="instruction",          # SFT
    data_format="instruction",              # prompt/completion columns
    column_mapping={"prompt": "prompt", "completion": "completion"},
    max_iterations=1,                       # single iteration: bounded cost
    augmentation_domain_rows=0,             # no paid synthetic top-up
    augmentation_general_rows=0,
    hyperparams=None,                       # filled below with the platform recommendation for THIS dataset, verbatim
    idempotency_key=f"scamtrail-run1-{ds}",
)
c = Adaption()
rec = c.autoscientist.recommend_hyperparams(dataset_id=ds, model=PAYLOAD["model"], augmentation_domain_rows=0, augmentation_general_rows=0).to_dict()
PAYLOAD["hyperparams"] = {**rec["hyperparams"], "training_type": "lora", "train_on_inputs": False}
st = c.datasets.get_status(ds).to_dict()
print("dataset:", json.dumps({k: st.get(k) for k in ("status", "row_count")}))
print("payload:", json.dumps({k: v for k, v in PAYLOAD.items() if k != "dataset_id"}, indent=1))
if (st.get("row_count") or 0) < 1000:
    sys.exit("refusing: dataset has fewer than 1,000 rows")
if "--confirm" not in sys.argv:
    sys.exit("dry run only (pass --confirm after explicit approval)")
r = c.autoscientist.create(**PAYLOAD).to_dict()
(ROOT / "results/autoscientist_launch.json").write_text(json.dumps(r, indent=1, default=str))
print(json.dumps(r, default=str)[:1200])

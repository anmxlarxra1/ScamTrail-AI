"""Poll Adaption jobs (free) until all finish, then download outputs as JSONL to data/raw/adaption/<label>.jsonl.
Prints one line per status change. Usage: python scripts/fetch_datasets.py"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
os.environ["ADAPTION_API_KEY"] = dotenv_values(ROOT / ".env")["ADAPTION_API_KEY"]
from adaption import Adaption  # noqa: E402

c = Adaption()
JOBS = {"emscad_adapted": "d32c0548-696f-4a76-83f7-842fe5335741",
        **{f"invent_{k}": v for k, v in json.load(open(ROOT / "data/train/invent_ids.json")).items()}}
OUT = ROOT / "data/raw/adaption"
OUT.mkdir(parents=True, exist_ok=True)
DONE = {"ready", "succeeded", "failed", "awaiting_input"}

last, pending = {}, dict(JOBS)
while pending:
    for label, ds in list(pending.items()):
        try:
            st = c.datasets.get_status(ds).to_dict()
        except Exception as e:  # noqa: BLE001
            st = {"status": f"error:{type(e).__name__}"}
        s = st.get("status")
        if last.get(label) != s:
            print(label, s, json.dumps({k: v for k, v in st.items() if k in ("row_count", "progress", "error_data")}, default=str), flush=True)
            last[label] = s
        if s in DONE:
            if s in ("ready", "succeeded", "failed"):
                c.datasets.download(ds, file_format="jsonl").write_to_file(OUT / f"{label}.jsonl")
                n = sum(1 for _ in open(OUT / f"{label}.jsonl", encoding="utf-8"))
                print(label, "downloaded", n, "rows", flush=True)
            pending.pop(label)
    if pending:
        time.sleep(30)
print("ALL-DONE", flush=True)

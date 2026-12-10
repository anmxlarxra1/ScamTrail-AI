"""Adaption operations with a credit ledger. Every paid call requires --confirm; default is estimate only.

  python scripts/adaption_ops.py upload <csv> --name NAME            # free: ends in awaiting_input
  python scripts/adaption_ops.py adapt-estimates <dataset_id>         # free quotes for several variants
  python scripts/adaption_ops.py invent-estimate <prompt_file> <rows> # free quote
  python scripts/adaption_ops.py status <dataset_id>
The API key is read from intel/.env and never printed.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["ADAPTION_API_KEY"] = dotenv_values(ROOT / ".env")["ADAPTION_API_KEY"]
from adaption import Adaption  # noqa: E402

from schema import SYSTEM_PROMPT  # noqa: E402

LEDGER = ROOT / "results/credit_ledger.csv"
c = Adaption()

ADAPT_BASE = dict(
    column_mapping={"prompt": "prompt", "context": ["context"]},
    recipe_specification={"recipes": {"deduplication": True, "prompt_rephrase": False, "reasoning_traces": False}},
    brand_controls={"blueprint": SYSTEM_PROMPT + " Output the JSON object only.", "length": "concise",
                    "hallucination_mitigation": False},
    training_type="instruction_dataset",
)
VARIANTS = {
    "adapt_only": {},
    "adapt+localize_IN_hi-Latn_0.3": {"localize": {"pairs": [{"country": "IN", "language": "hi-Latn"}], "sample_rate": 0.3}},
    "adapt+localize_IN_en_0.3": {"localize": {"pairs": [{"country": "IN", "language": "en"}], "sample_rate": 0.3}},
    "adapt+localize_IN_hi-Latn+en_0.3": {"localize": {"pairs": [{"country": "IN", "language": "hi-Latn"},
                                                               {"country": "IN", "language": "en"}], "sample_rate": 0.3}},
}


def ledger(op: str, params: str, est, actual, balance, purpose: str) -> None:
    with open(LEDGER, "a", newline="") as f:
        csv.writer(f).writerow([dt.datetime.now().strftime("%Y-%m-%d %H:%M"), op, params, est, actual, balance, purpose, ""])


def d(r) -> dict:
    return r.to_dict() if hasattr(r, "to_dict") else dict(r)


def main() -> None:
    cmd = sys.argv[1]
    if cmd == "upload":
        path, name = sys.argv[2], sys.argv[sys.argv.index("--name") + 1]
        r = d(c.datasets.upload_file(path, name=name))
        print(json.dumps({k: v for k, v in r.items() if k in ("dataset_id", "id", "status", "name", "row_count")}, default=str))
        ledger("upload", f"{Path(path).name} as {name}", 0, 0, "", "dataset for free adapt estimate")
    elif cmd == "upload-raw":  # free: materialises prompt/completion straight to a trainable dataset (no adaptation)
        path, name = sys.argv[2], sys.argv[sys.argv.index("--name") + 1]
        if any(x.get("name") == name for x in d(c.datasets.list()).get("datasets", [])):
            sys.exit(f"refusing: a dataset named {name} already exists")
        r = d(c.datasets.upload_file(path, name=name, processing_mode="raw",
                                     column_mapping={"prompt": "prompt", "completion": "completion"}))
        print(json.dumps({k: v for k, v in r.items() if k in ("dataset_id", "id", "status", "name")}, default=str))
        ledger("upload raw", f"{Path(path).name} as {name}", 0, 0, "", "final training set for AutoScientist")
    elif cmd == "status":
        print(json.dumps(d(c.datasets.get_status(sys.argv[2])), default=str)[:800])
    elif cmd == "adapt-estimates":
        ds = sys.argv[2]
        for label, extra in VARIANTS.items():
            try:
                r = d(c.datasets.adapt(ds, estimate=True, **ADAPT_BASE, **extra))
                keep = {k: v for k, v in r.items() if "credit" in k.lower() or k in ("estimate", "rows", "row_count", "output_rows")}
                print(label, json.dumps(keep, default=str))
                ledger("adapt estimate", label, keep.get("estimated_credits", keep), 0, keep.get("available_credits", ""), "price discovery")
            except Exception as e:  # noqa: BLE001
                print(label, "ERR", type(e).__name__, str(e)[:400])
    elif cmd == "invent-estimate":
        prompt, rows = Path(sys.argv[2]).read_text(), int(sys.argv[3])
        r = d(c.datasets.invent(dataset_prompt=prompt, rows=rows, training_type="instruction_dataset",
                                domains=["hr"], subdomains=["hr.talent_acquisition"], estimate=True))
        print(json.dumps({k: v for k, v in r.items() if "credit" in k.lower()}, default=str))
    elif cmd == "balance":
        print(balance())
    elif cmd == "adapt-run":  # adapt-run <dataset_id> <variant> --confirm
        ds, label = sys.argv[2], sys.argv[3]
        assert "--confirm" in sys.argv, "paid operation: pass --confirm"
        st = d(c.datasets.get_status(ds))
        if st.get("status") != "awaiting_input":
            sys.exit(f"refusing: dataset status is {st.get('status')} (already adapted or running)")
        guard_budget(5 + 1)
        before = balance(ds)
        r = d(c.datasets.adapt(ds, **ADAPT_BASE, **VARIANTS_RUN[label],
                               job_specification={"idempotency_key": f"scamtrail-adapt-{ds}-{label}"}))
        print(json.dumps({k: v for k, v in r.items() if k in ("dataset_id", "status", "estimatedCreditsConsumed", "creditsReserved")}, default=str))
        ledger("adapt RUN", f"{ds} {label}", r.get("estimatedCreditsConsumed", ""), "", before, "real EMSCAD postings -> SFT rows")
    elif cmd == "invent-run":  # invent-run <slice> <rows> --confirm
        name, rows = sys.argv[2], int(sys.argv[3])
        assert "--confirm" in sys.argv, "paid operation: pass --confirm"
        ds_name = f"scamtrail-invent-{name}-v1"
        existing = [x for x in d(c.datasets.list()).get("datasets", []) if x.get("name") == ds_name]
        if existing:
            sys.exit(f"refusing: {ds_name} already exists ({existing[0].get('dataset_id') or existing[0].get('id')})")
        guard_budget(rows * 0.1)
        prompt = (ROOT / "data/invent_prompts" / f"{name}.txt").read_text()
        r = d(c.datasets.invent(dataset_prompt=prompt, rows=rows, training_type="instruction_dataset", name=ds_name,
                                domains=["hr"], subdomains=["hr.talent_acquisition"], idempotency_key=f"scamtrail-{ds_name}"))
        print(json.dumps({k: v for k, v in r.items() if k in ("id", "dataset_id", "status", "estimated_credits", "available_credits")}, default=str))
        ledger("invent RUN", f"{ds_name} rows={rows}", r.get("estimated_credits", rows * 0.1), "", r.get("available_credits", ""), f"targeted slice {name}")
    else:
        sys.exit(__doc__)


APPROVED_CAP = 100.0  # credits approved for the whole dataset-preparation phase
START_BALANCE = 1500.0
VARIANTS_RUN = {"adapt+localize_IN_hi_0.2": {"localize": {"pairs": [{"country": "IN", "language": "hi"}], "sample_rate": 0.2}}}


_BAL = {}


def balance(ds: str = "") -> float:
    """Free: a 1-row Invent estimate returns the team balance (cached per process to spare the launch rate limit)."""
    if "v" not in _BAL:
        r = d(c.datasets.invent(dataset_prompt="balance check", rows=1, training_type="instruction_dataset", estimate=True))
        _BAL["v"] = float(r["available_credits"])
    return _BAL["v"]


def guard_budget(next_cost: float) -> None:
    spent = START_BALANCE - balance()
    if spent + next_cost > APPROVED_CAP:
        sys.exit(f"refusing: spent {spent} + next {next_cost} would exceed the approved {APPROVED_CAP} credits")
    print(f"budget ok: spent {spent:.1f}, next ~{next_cost:.1f}, cap {APPROVED_CAP}")


if __name__ == "__main__":
    main()

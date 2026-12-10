"""Monitor AutoScientist runs; when each succeeds, run its dev-only evaluation sequentially (never two GPU jobs at once).
Usage: python scripts/orchestrate_runs.py run1=<id> run2=<id>"""
import json, os, subprocess, sys, time
from pathlib import Path
from dotenv import dotenv_values
ROOT = Path(__file__).resolve().parents[1]
os.environ["ADAPTION_API_KEY"] = dotenv_values(ROOT / ".env")["ADAPTION_API_KEY"]
from adaption import Adaption
c = Adaption()
runs = dict(a.split("=", 1) for a in sys.argv[1:])
done, last = set(), {}
while len(done) < len(runs):
    for label, rid in runs.items():
        if label in done:
            continue
        try:
            r = c.autoscientist.get(rid).to_dict()
        except Exception as e:  # noqa: BLE001
            r = {"status": f"err:{type(e).__name__}"}
        key = (r.get("status"), r.get("iterations_completed"), r.get("best_win_rate"))
        if key != last.get(label):
            print(time.strftime("%H:%M"), label, json.dumps({k: r.get(k) for k in ("status", "iterations_completed", "best_win_rate", "download_available", "error")}), flush=True)
            last[label] = key
            (ROOT / f"results/autoscientist_{label}.json").write_text(json.dumps(r, indent=1, default=str))
        if r.get("status") in ("succeeded", "completed"):
            p = subprocess.run([sys.executable, "scripts/after_training.py", rid, label], cwd=ROOT, capture_output=True, text=True)
            (ROOT / f"results/after_training_{label}.log").write_text(p.stdout[-20000:] + p.stderr[-5000:])
            print(time.strftime("%H:%M"), label, "after_training exit", p.returncode, flush=True)
            done.add(label)
        elif r.get("status") in ("failed", "cancelled"):
            print(label, "TERMINAL", r.get("status"), r.get("error"), flush=True); done.add(label)
    if len(done) < len(runs):
        time.sleep(120)
print("ORCHESTRATION-DONE", flush=True)

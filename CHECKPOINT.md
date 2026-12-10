# ScamTrail checkpoint (resume here)

SELECTED on dev: run2 (tie with run1 on recall 0.62 and authored F1; lower FPR 1.8% vs 2.7%; tie-break added post hoc, disclosed). Demo serves adapter-selected -> adapter-run2. Frozen-test eval of C running: intel/results/C_run.log -> then eval/summarise.py.
Branch `scamtrail` (main = untouched teammate baseline). Deadline: 12 Dec 2026 12:00 IST.
Secrets: `intel/.env` (gitignored; pre-commit hook blocks keys). Credits: 123 used of 1,500 (balance 1,377). Training is free (AdaptYourWorld voucher).

## Cloud jobs
| Job | ID | Status at last check |
|---|---|---|
| Train set v1 (1,325 rows) | dataset b619b152-2488-4487-8d5c-cb840376df64 | uploaded |
| Train set v2 (2,084 rows) | dataset d6aabd3f-03a7-48a0-a824-6407a8ca378a | uploaded |
| Run 1 (v1) | 49ab2b49-df04-43e4-aaeb-7fa0a377361c | SUCCEEDED 19:40, win 0.71, best = LoRA r32/a64; adapter in intel/models/peft-run1 (.tar.zst) |
| Run 2 (v2) | 7d7cdba0-bfe9-495e-b23e-31c7d8e75022 | running, iter 2/3, win 0.66 (20:11) |

## Running locally
App: `PUBLIC=1 ./start_demo.sh` -> open http://localhost:5173 (UI proxies /api to the API port it picked, :8001 here because :8000 belongs to another app; public build lives in frontend/dist-public; restart-safe via .demo-logs/pids). C1 dev eval: `after_training.py <run1> run1` (log results/after_training_run1.log).
`intel/scripts/orchestrate_runs.py` (log: intel/results/orchestrate.log) monitors both runs and, on success,
runs `after_training.py <run_id> <label>` = download -> PEFT->MLX -> dev-only eval (results/C_<label>_dev_predictions.jsonl).

## Resume commands (from repo root)
```
cd intel
.venv/bin/python scripts/orchestrate_runs.py run1=49ab2b49-df04-43e4-aaeb-7fa0a377361c run2=7d7cdba0-bfe9-495e-b23e-31c7d8e75022
.venv/bin/python eval/select_model.py                 # compare B / C1 / C2 on dev -> writes results/selection.json
ln -sfn adapter-<label> models/adapter-selected       # chosen on dev only
.venv/bin/python -W ignore eval/run_llm.py --system C --model models/qwen3.5-4b-4bit --adapter models/adapter-selected --cooldown 2
.venv/bin/python -I eval/summarise.py                 # A/B/C table -> results/RESULTS.md, summary.json (UI reads it)
cd .. && API_PORT=8001 ./start_demo.sh                # UI http://localhost:5173/scamtrail
```

## Done
Baselines A and B on frozen tests (results/RESULTS.md); data v1/v2 QC'd (results/train_v*_report.json);
backend /api/scamtrail/{analyze,status,results}; ScamTrail UI (evidence highlight, replay, results panel); tests pass.

## UI
Pages: / (landing + illustrative walkthrough), /scamtrail (analysis), /model (training + measured results), classic pages kept. Browser check: node <scratch>/pw/verify.js http://localhost:5173 <outdir> (playwright-core + system Chrome).

## Pending
C1/C2 dev eval -> select -> one frozen-test eval of the selected model; README/submission docs; demo video.

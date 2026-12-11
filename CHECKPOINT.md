# ScamTrail recovery checkpoint (10 Dec 2026, ~21:30 IST)

Deadline: **12 Dec 2026, 12:00 IST** (AI BuildFest 2026, Track 01 / PS 01). Branch `scamtrail` = all hackathon work; `main` = untouched teammate baseline (`d58c450`).
Backup: private GitHub repo `anmxlarxra1/scamtrail` (both branches).

## 000. DEPLOYMENT (11 Dec ~12:00 IST)
- HF Docker Space blocked: free cpu-basic needs PRO (402). Package ready in deploy/hf-space (prepare.sh). Not deployed.
- Published model: https://huggingface.co/anmol-arora/ScamTrail-AI-LoRA (adapter sha256 0a55f320... = local).
- Live demo via ngrok: https://boracic-jocelynn-netherward.ngrok-free.dev  -> run `PUBLIC=1 ./start_demo.sh` then `scripts/public_tunnel.sh` (Mac must stay on).
- Backend queue: SCAMTRAIL_MAX_CONCURRENT=1, MAX_QUEUE=4 -> HTTP 429 when full. Verified live.
- Video MP4: docs/demo/scamtrail_demo.mp4.

## 00. FINAL UPGRADE (11 Dec, ~10:25-11:30 IST)
- Backups: branch `backup/stable-2026-12-11` + tag `v1.0-stable` (0e1b7ab). Work on `feature/scamtrail-final-upgrade`, promoted to `scamtrail`, tag `v1.1-final`.
- Fair comparison (post-hoc): classic ML alone F1 0.81 on the same 291 real postings; hybrid 0.83 (+3 frauds by the LLM, +1 false alarm). Claims corrected in README/SUBMISSION/UI.
- No Run 3 (root cause + time); no threshold re-tuning (no independent real fraud holdout left).
- Product: Classic tools nav group, loading timer, next-step warning only for scam verdicts, WCAG AA on ScamTrail pages.
- Demo video docs/demo/scamtrail_demo.webm; submission kit docs/SUBMISSION_KIT.md; HF card drafts docs/huggingface/ (NOT published).
- Checkpoint helper: `scripts/checkpoint.sh "msg"` (or `--loop 900 150`).

## 0a. FINAL STATE (11 Dec)
- Final frozen-test eval DONE (522/522). Deployed system = hybrid D. Real EMSCAD F1: A 0.76, B 0.19, C 0.40, D 0.83 (FPR A 9%, D 2%).
- Audit done in Chrome: 4 live cases (EN scam, Hindi scam, legit offer, ambiguous) correct; OCR works; 10 routes x desktop/mobile clean.
- Fixed today: rule floor ignored candidate's own question; dashboard mobile overflow; demo-data labelling.
- Remaining manual steps: record demo video, decide repo access for judges, optional ngrok link, submit on Unstop.

## 0. Update 11 Dec morning
- Final C test eval resumed (skips finished items). When done: `backend/.venv/bin/python intel/eval/hybrid_test.py` then `intel/.venv/bin/python -I intel/eval/summarise.py`.
- FINDING: dev EMSCAD recall 0.62 was inflated by one 20-posting template group; per-group dev recall C 0.35 vs B 0.13.
- Hybrid D1 = C OR classic ML p>=0.5 chosen on DEV ONLY (commit 0e083c7, before final test numbers): per-group recall 0.74, FPR 1.8%, authored F1 0.94. Product implements it (backend scamtrail.py `_classic_probability`).
- Leakage audit: 0 exact copies; 6 real test postings have J>=0.5 training neighbours -> 'T1_llm_clean' sensitivity row.
- Dashboard/Analytics now state that all 37 stored records are synthetic demo data.

## 1. Status
| Item | State |
|---|---|
| Baselines A (original ScamShield, grouped split) and B (Qwen3.5-4B untrained) | done on all frozen tests: `intel/results/RESULTS.md`, `summary.json` |
| Training data v1 (1,325 rows) and v2 (2,084 rows, 2,000 unique) | built, QC'd, uploaded to Adaption |
| AutoScientist Run 1 / Run 2 | both **succeeded** (free, voucher) |
| Dev selection | **Run 2 selected** (see section 3) |
| Final frozen-test eval of C (Run 2) | **IN PROGRESS** when this was written: `intel/results/C_predictions.jsonl` (resumable; partial copy committed) |
| App (landing, /scamtrail, /model, classic pages) | done, browser-verified; demo serves C2 |
| Submission doc | `SUBMISSION.md` (C test numbers still "pending") |
| Credits | 123 used of 1,500 (balance 1,377). Training cost 0 |

## 2. Adaption IDs (needed to re-download models)
| What | ID |
|---|---|
| Run 1 (v1 data), win 0.71, LoRA r32, 4 ep, lr 2e-4 | `49ab2b49-df04-43e4-aaeb-7fa0a377361c` |
| **Run 2 (v2 data), win 0.66, LoRA r32 — SELECTED** | `7d7cdba0-bfe9-495e-b23e-31c7d8e75022` |
| Dataset scamtrail-train-v1 | `b619b152-2488-4487-8d5c-cb840376df64` |
| Dataset scamtrail-train-v2 | `d6aabd3f-03a7-48a0-a824-6407a8ca378a` |
| Invent / Adaptive Data job IDs | `intel/data/train/invent_ids.json`, `v2_ids.json`, ledger `intel/results/credit_ledger.csv` |

## 3. Model selection (dev data only; rules in `intel/eval/select_model.py`)
| Dev metric | B untrained | C1 run1 | **C2 run2** |
|---|---|---|---|
| EMSCAD-dev recall (45 fraud / 110 genuine, real) | 0.07 | 0.62 | **0.62** |
| EMSCAD-dev FPR | 0.009 | 0.027 | **0.018** |
| Authored-DEV F1 | 0.94 | 0.94 | 0.94 |
| JSON valid / grounded | 1.00 / 0.97 | 1.00 / 0.99 | 1.00 / 0.99 |
C1 and C2 tied on rules 1-2; the tie-break "lower FPR" was added after the tie was seen (disclosed in the script and to be noted in SUBMISSION.md).

## 4. NOT in GitHub (recreate locally)
| Excluded | Why | How to recover |
|---|---|---|
| `intel/.env` (`ADAPTION_API_KEY`), root `.env`, `frontend/.env` | secrets / local config | recreate from the `*.env.example` files; root `.env` also needs `MODEL_PATH`/`METRICS_PATH` pointing to `backend/trained_models/retrained_local/` |
| `intel/models/` (base model 3 GB, adapters ~170 MB each) | size | base: `hf download mlx-community/Qwen3.5-4B-MLX-4bit --local-dir intel/models/qwen3.5-4b-4bit` (sha256 5fb9acd0…); adapters: `python intel/scripts/after_training.py <run_id> <label>` (free download from Adaption, converts to `models/adapter-<label>`), then `ln -sfn adapter-run2 intel/models/adapter-selected` |
| `intel/data/raw/` (EMSCAD CSV, raw Adaption outputs, trilingual CSV) | third-party data | EMSCAD: `hf download --repo-type dataset victor/real-or-fake-fake-jobposting-prediction fake_job_postings.csv --local-dir intel/data/raw/emscad` (sha256 in `intel/data/raw/emscad/SHA256` locally: 59253295…); Adaption outputs: `datasets.download(<id>)` per IDs above |
| `.venv`s, `node_modules`, `dist*`, `.demo-logs/` | generated | `./start.sh` once (backend venv + npm), `cd intel && python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt` |

## 5. Restart (from repo root)
```
PUBLIC=1 ./start_demo.sh            # model server + API + UI; open http://localhost:5173  (Ctrl+C stops all)
# resume the final eval if it was interrupted (skips finished items):
cd intel && .venv/bin/python -W ignore eval/run_llm.py --system C --model models/qwen3.5-4b-4bit --adapter models/adapter-selected --cooldown 2
.venv/bin/python -I eval/summarise.py           # A/B/C tables -> results/RESULTS.md + summary.json (UI reads it)
cd ../backend && .venv/bin/python -m pytest -q  # 53 tests ; frontend: cd frontend && npx vitest run (15)
```
Browser check used playwright-core + system Chrome (script was in a scratch folder; any Playwright check of the 9 routes works).

## 6. Known issues / improvements
- Port 8000 is used by another app on this Mac; the launcher picks the next free port automatically.
- Public sharing requires you to run `ngrok http 5173` (not done). Adaption cannot host custom LoRAs.
- Invent under-delivered Hinglish in mixed slices (fixed with a Hinglish-only slice in v2).
- Conversation/Hinglish test sets are synthetic and small (wide CIs); only EMSCAD is real-world.
- Optional: Run 2 iteration hyperparameters in `intel/results/autoscientist_run2.json`.

## 7. Next steps to submit
1. Let the C frozen-test eval finish (or resume it), run `eval/summarise.py`, commit `intel/results/*`.
2. Fill the C column and selection note in `SUBMISSION.md` from `RESULTS.md` (no hand-typed numbers).
3. Record a 3-minute demo video (script in SUBMISSION.md §10); optional ngrok link during judging.
4. Unstop submission: repo link, video, team details.

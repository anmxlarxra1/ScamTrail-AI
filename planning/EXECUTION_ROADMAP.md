# EXECUTION ROADMAP: same day (target 8–11 h from approval, T0)

The AutoScientist run time is unknown, so batches 3–4 run **while training is in progress**. ⛳ = gate.

| # | Time | Objective → deliverables | Acceptance | Your manual actions |
|---|---|---|---|---|
| **0** | T0 → 0:30 | **Unblock.** Create `intel/` venv, `.env` template, `schema.py`. Run pre-flight `list_models()`, `invent_domains()`, and `estimate=True` for Invent + AutoScientist | Credits estimate known; budget cap agreed | Rules link · API key in `intel/.env` · HF Gemma licence + token · credit balance |
| **1** | 0:30 → 2:00 | **Freeze test sets.** Write T2–T5 (~180 conversations with `payment_turn_index`) and a 40-item dev set. Review `download_dataset.py`, get EMSCAD, build grouped split T1. Record hashes | Test sets frozen + hashed; each test conversation has at least one gold evidence quote and a stage label | Skim 20 test conversations (10 min). Optionally add your real messages |
| **2** | 1:00 → 2:30 (overlaps 1) | **Invent data.** 4 Invent calls → `03_qc.py` → Adaptive Data dedup → upload | ⛳ ≥1,000 rows pass QC, ≥95% grounded, 0 leakage matches, 50-row spot-check OK | Approve the Invent cost (one estimate) |
| **3** | 2:30 → 3:00 | **Launch AutoScientist run 1** (gemma-3-4b-it, LoRA, 1 iteration) | ⛳ Run ID returned by **T+3:00** | Approve the training cost |
| **4** | 3:00 → 5:30 (during training) | **Baselines + harness.** Retrain A with the grouped split; serve the base model with `mlx_lm.server`; `run_eval.py` produces results for A and B incl. prefix eval | RESULTS.md with A and B on T1–T5 | — |
| **5** | 3:30 → 6:00 (during training) | **Integration on base model B.** Conversation route + service + tests; `ConversationReport` UI; fallback path | `pytest` and `vitest` pass; end-to-end demo works with model B | — |
| **6** | when the run finishes (est. 4:00–7:00) | **System C.** Download → PEFT → MLX → evaluate. Switch the backend to C | ⛳ Pilot gate (`EVALUATION_PLAN.md` §4) | Decide whether to scale (if the gate passes and time is left) |
| **7** | +1:30 | **Demo + submission.** README section (before/after, data card, limits, pre-existing vs new), dataset card, 3-min script, recorded backup video | Every number traceable to `results/`; reproducible demo | Record or present; submit |

Optional **run 2** (warm start with ~1k error-targeted rows) only if the gate passes, run 1 took less than 2.5 h, credits remain and more than 3 h are left.

**Cost:** $0 outside Adaption. Adaption: whatever `estimate=True` shows, capped in Batch 0 (credits only; no paid services without your approval).

## Priorities

- **P0:** frozen test sets · Invent training data + QC · 1 AutoScientist run · A/B/C evaluation incl. prefix early detection · conversation route + UI panel · honest README/results · demo script + video
- **P1:** run 2 (warm start) · Devanagari slice · reliability (calibration) plot · PDF report for conversation results
- **P2:** public deployment with auth · OCR of screenshots · WhatsApp `.txt` import
- **DROP:** WHOIS/DNS verifiers, browser extension, bots, Hindi UI toggle, DPO, Dashboard/Analytics work, "99% accuracy" claims

## Fallbacks (all still use Adaption, so none breaks the mandatory requirement)

| Situation | Response |
|---|---|
| Training slow (not done by T+7) | Demo with base model B; dataset + Adaption pipeline + A vs B results submitted; C added later if the deadline allows (Dec 15 if Hackyard) |
| Training fails | Relaunch with `Qwen/Qwen3.5-0.8B`, 1,000 rows |
| Credits too low | Shrink to 1,000 Invent rows; skip the Adaptive Data step only if it is unaffordable |
| LoRA won't run in MLX | transformers + PEFT on MPS (slower), or llama.cpp GGUF adapter |
| C doesn't beat B or A | Report honestly; ship the hybrid (C's evidence + stage, minimum risk set by rules); dataset + evaluation remain the submission |
| No real conversations | Label conversation results "synthetic test set"; real-world numbers come from EMSCAD T1 only |
| Integration runs long | Demo from the eval CLI + a single UI panel; skip the PDF/history work |

## Risks (ranked)

1. **Event and rules not verified.** Blocks a confident scope decision.
2. AutoScientist duration and cost are undocumented.
3. A synthetic test set from a similar generator could flatter C. Mitigations: authored by people/Claude rather than Adaption, MinHash filter, the real EMSCAD set, and the unseen family.
4. Converting the Gemma LoRA for MLX.
5. Hinglish quality of 4B models.

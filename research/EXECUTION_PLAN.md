# EXECUTION PLAN: 48 hours (Dec 10–12, 2026)

H = hours since kickoff. P1–P4 = roles from FINAL_RECOMMENDATION §7. ⛳ = gate: do not continue until it passes.

## Batch 1 — Setup and freeze (H0–H4)
- **All:** agree on the JSON schema, the taxonomy and the held-out family (`task_scam`). Create the repo.
- **P2:** get the API key and run `list_models()` and `invent_domains()`. Get estimates for one Invent call and one AutoScientist run. **Ask the organizers:** credits, plan tier, leaderboard rules.
- **P3:** accept the Gemma/Llama licenses on HF and download the base model. Smoke-test `mlx-lm` on the base model with the system prompt, then time it.
- **P1:** download EMSCAD. Run MinHash dedup and the cluster/company split. **Freeze `test_real_emscad`.**
- **P4:** start curating `test_india_curated` (target 200: ~60% scam, 25% Hinglish, chats and offers included) and wireframe the UI.
- ⛳ **H4:** schema frozen, EMSCAD test set frozen, base model running locally, credit estimate known.

## Batch 2 — Data generation (H4–H10)
- **P2:** send the Invent calls (6 families + hard negatives + insufficient-info). Each call gets an estimate first.
- **P1:** convert EMSCAD train rows to SFT JSON (rules + hand check of 50). Write the QC scripts: schema, grounding, leak check against all tests.
- **P4:** finish the curated India set and the OOD `task_scam` set (≥80). **Freeze both by H10.**
- **P3:** FastAPI skeleton, OCR, the 3 verifiers, TF-IDF+LR fallback trained on EMSCAD train.
- ⛳ **H10:** merged `train.jsonl` passes QC (≥95% grounded), with a 100-row human audit done.

## Batch 3 — First training (H10–H16)
- **P2:** upload, run Adaptive Data (dedup, no rephrase), then launch **AutoScientist run 1** by **H12** (`max_iterations=2`).
- **P1:** eval harness: parse JSON, run metrics on the 3 test sets, run the 3 baselines (rules, TF-IDF, zero-shot base).
- **P3/P4:** connect the UI to the base model, which stands in for the fine-tuned one. Build the verdict card, evidence highlights and stage timeline.
- ⛳ **H16:** baselines measured. The UI works end-to-end on the base model.

## Batch 4 — Integrate the model (H16–H26) *(take sleep shifts here)*
- **P2/P3:** download the checkpoint, then PEFT merge → MLX (or the GGUF fallback). Run local inference and the full evaluation.
- **P1:** error analysis covering false positives on hard negatives, Hinglish misses, OOD misses and grounding failures.
- **P2:** targeted Invent top-up (~800 rows) aimed at those failures, then **AutoScientist run 2** (warm start) by **H26**.
- ⛳ **H24:** the fine-tuned model beats zero-shot base on real tests. Otherwise switch to plan B (see risks): keep run 1 and improve the prompt and rules.

## Batch 5 — Product polish (H26–H38)
- **P3:** constrained JSON decoding, retry logic, the fusion rules, report export, caching, latency tuning.
- **P4:** accessibility pass (contrast, keyboard, ARIA, Hindi UI strings), golden demo examples, slides.
- **P1/P2:** evaluate run 2 and pick the best checkpoint. Produce the results table, the reliability plot and the OOD result.

## Batch 6 — Freeze and pitch (H38–H48)
- **H38:** feature freeze. **H40:** Cloudflare tunnel deployment and the recorded backup video.
- Publish the adapter and synthetic data on HF (license-checked). README with the honest evaluation.
- Rehearse the 3-minute demo ×3, prepare Q&A on leakage, synthetic bias, FPR and privacy.
- **H46:** submit. Keep 2 h buffer.

## Gates and fallback switches
| If at… | Condition | Switch to |
|---|---|---|
| H4 | Credits unknown or very low | Shrink the dataset to 2k rows and plan for a single training run |
| H14 | Run 1 not started or failed | Re-launch with 1,000 rows, `max_iterations=1`, `Qwen3.5-0.8B` |
| H20 | Checkpoint won't run locally | transformers+PEFT on MPS, or Ollama ADAPTER |
| H26 | Run 2 not started | Skip it. Polish and evaluate run 1 |
| H36 | Model below the TF-IDF baseline on real tests | Present the hybrid (model explanations + baseline score) honestly |

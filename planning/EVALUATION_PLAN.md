# EVALUATION PLAN

## 1. Systems compared on identical inputs

| ID | System | Notes |
|---|---|---|
| A | Existing ScamShield (TF-IDF+LR **retrained with a grouped split** + rules + hybrid score) | Verdict = risk level (HIGH→scam, MEDIUM→suspicious, LOW→legit) |
| B | `gemma-3-4b-it` **base**, same system prompt, local, temperature 0 | Zero-shot |
| C | Same base + **Adaption LoRA** | Same prompt and decoding as B |

Shared task (A/B/C): binary **scam vs not-scam**. `likely_scam` and `suspicious` count as positive; `insufficient_info` counts as positive only when reporting the safety-first variant (both variants reported).
Extra capabilities (B vs C only): stage, tactics, evidence grounding, abstention.

## 2. Test sets (frozen before any training data exists)

| Set | Size | Origin | Purpose |
|---|---|---|---|
| T1 EMSCAD grouped test | ~600 (natural ~5% fraud) | **Real** | Real-world posting performance, FPR |
| T2 Conversations, EN | ~70 | Synthetic (authored) | Main task |
| T3 Conversations, Hinglish (+~20 Devanagari) | ~70 | Synthetic (authored) | Multilingual |
| T4 Unseen family: task_scam | ~30 | Synthetic (authored) | Generalisation |
| T5 Hard legit | ~40 inside T2/T3 | Synthetic (authored) | False positives |
| T6 Your real messages (optional) | any | **Real** | Reported separately |

**Real and synthetic results are always shown in separate tables.**

## 3. Metrics

- **Classification:** precision, recall, F1, **FPR**, FNR, with 1,000× bootstrap 95% CIs (test sets are small, so the intervals are wide, and we will say so).
- **Early detection (prefix evaluation):** each scam chat has an annotated `payment_turn_index` k. We run the model on prefixes 1…k−1 only, so it never sees later messages.
  - **Early-warning rate**: % of chats flagged before turn k.
  - **Mean lead**: messages of warning before the payment request.
  - **Prefix FPR**: on legitimate chats.
- **Multilingual:** F1 on EN vs Hinglish, and the size of the gap.
- **Unseen family:** recall on T4.
- **Stage:** accuracy and macro-F1 on the last-turn stage.
- **Evidence:** grounding rate (% of evidence that is an exact substring); **tactic precision/recall** against gold tactics.
- **Uncertainty:** % abstained on insufficient-info items vs on clear items.
- **Operational:** JSON validity %, p50/p95 latency, Adaption credits used.

## 4. Pilot gate (C vs B) and target values

| Metric | Pass the gate if | Why |
|---|---|---|
| Conversation F1 (T2+T3) | C ≥ B + 0.10 **and** CIs do not overlap heavily | A real gain, not noise, at n≈140 |
| Hard-legit FPR (T5) | C ≤ 15% | Flagging every unusual chat would be useless |
| JSON validity | ≥ 98% | Needed for product integration |
| Grounding | ≥ 95% | Supports the "no invented reasons" claim |
| Early-warning rate | C > A and C > B | The headline claim |

**Failure:** C ≤ B on F1, or FPR > 25%. Then we **do not scale**; we analyse errors and present honestly (see the roadmap fallbacks).
Targets are moderate on purpose: with ~140 synthetic test conversations, claiming more than "+10 F1 points" would be over-reaching.

## 5. Fairness and reproducibility rules

- Same inputs, prompt, temperature 0 and parser for B and C. A gets the raw text.
- No test items are tuned against after they are frozen. Prompt and threshold tuning uses a **separate 40-item dev set**.
- One script, `intel/eval/run_eval.py`, writes `results/*.json` plus a markdown table. The demo shows numbers taken from that file.
- Demo examples are drawn from the test set **by a fixed random seed**, and we show one case where we fail.

# ADAPTION FEASIBILITY

Builds on `research/ADAPTION_WORKFLOW.md` (verified 2026-12-10). This file records only the **re-checks and changes**. Source: docs.adaptionlabs.ai, re-read today.

## 1. Facts that drive the plan

| Question | Answer | Status |
|---|---|---|
| Training method | AutoScientist **SFT (`instruction`)** or SFT→DPO. LoRA or full fine-tuning. No classifier heads. | V |
| **Minimum rows (SFT)** | **1,000 effective rows** (base + augmentation). 20,000 is a "recommended quality target", not a hard requirement. DPO needs ≥12k pairs → **out of scope**. | V |
| Models ≤10B | `google/gemma-3-4b-it`, `meta-llama/Llama-3.2-3B-Instruct`, `mistralai/Mistral-7B-Instruct-v0.2`, `Qwen/Qwen3.5-0.8B` (text). Also `gemma-3-4b-it-VLM`, `Qwen/Qwen3.5-4B` / `9B` (multimodal). `list_models()` is the authoritative list. | V |
| Data format | csv/json/jsonl/parquet. `prompt`/`completion`/`context` columns, **or** a `chat` column (OpenAI-style message array; cannot be combined with prompt/completion; chat columns are not rephrased). | V |
| Invent | Text-only synthetic SFT rows from a prompt of up to 10k characters. Up to 5k rows per request on the Free plan. | V |
| Evaluation | `best_win_rate` = adapted model vs base model "on evaluations derived from your dataset". **Judge, split size and custom eval sets: not documented.** → **we run our own evaluation.** | V / not documented |
| Duration | **Not documented.** The SDK's 4 h wait timeout is only a polling default. | Unknown, **main schedule risk** |
| Cost | `estimate=True` returns credits before anything runs. Expand costs 1 credit per 100 rows. **AutoScientist and Invent rates: not published.** | Partial |
| Serving our model | **Download only** (`.tgz` with a PEFT LoRA adapter + tokenizer). No hosted endpoint for fine-tuned models is documented. → **run it locally.** | V |
| Hindi | 242 ISO 639-1 languages, but `hi` is not listed by name. Hinglish has no language code → **we create it through Invent prompts.** | Partial |
| Weight licence / ownership | Not stated in the docs. Base-model licences apply (Gemma terms, Llama licence). | Unknown |

## 2. How Adaption becomes essential (not just a box ticked)

1. **Invent** creates data that does not exist publicly: Hinglish and English recruitment *conversations* with stage, tactic and grounded-evidence labels, plus hard negatives. No usable public dataset of this kind exists (`research/DATASET_STRATEGY.md` §1).
2. **Adaptive Data** deduplicates and checks the quality of the merged training set. Rephrasing stays **off**, because rephrasing would break the verbatim evidence spans.
3. **AutoScientist** fine-tunes a 4B model to produce our structured JSON.
4. **Proof that it matters:** the fine-tuned model is measured against the **same base model without fine-tuning**, on frozen test sets that never touched Adaption.

## 3. Choice of base model (same-day)

**`google/gemma-3-4b-it` with LoRA.** It is multilingual, reliable at JSON, and runs at 4-bit on a laptop through `mlx-lm`. Fallback: **`Qwen/Qwen3.5-0.8B`**, which is ungated and faster, at lower quality.
Gemma's weights are gated on Hugging Face. **You must accept the licence at hf.co/google/gemma-3-4b-it before Batch 1.**

## 4. What we need from you

1. An `ADAPTION_API_KEY`. Put it in `intel/.env` yourself; **do not paste it into chat.**
2. Your credit balance and plan tier (shown in the Adaption app).
3. A Hugging Face account, the accepted Gemma licence, and a read token (also in `intel/.env`).
4. Your machine's RAM. 16 GB or more is fine for 4B at 4-bit.
5. Approval for every `estimate=True` result before the paid call runs. Batch 1 sets a credit budget cap.

# ADAPTION WORKFLOW (Task 5 — highest priority)

All docs were read on 2026-12-10. **V** = verified in official docs. **NF** = not found in the docs. **A** = our assumption or recommendation.

## 1. Verified capabilities

| Area | Fact | Tag |
|---|---|---|
| Products | Two products: **Adaptive Data** and **AutoScientist**, both usable through the API and the app [S1] | V |
| SDK | `pip install "adaption>=0.7.0"`, `from adaption import Adaption`. The key is read from `ADAPTION_API_KEY` [S55] | V |
| Adaptive Data input | `.csv .json .jsonl .parquet`, upload or HF/Kaggle import. Column roles: `prompt` (required), `completion`, `context`, `chat` [S2][S54] | V |
| Adaptive Data recipes | `deduplication`, `prompt_rephrase`, `reasoning_traces`. Brand controls include `length`, `safety_categories`, `hallucination_mitigation` (web-grounded, text only) and `blueprint` (system prompt). Also `translate`, `localize`, `expand`, and `job_specification.max_rows` [S3] | V |
| Translate | "Up to 242 languages", ISO 639-1 codes. Localize uses country+language pairs. **Hindi code and Hinglish: NF** [S53] | V / NF |
| Cost estimate | `estimate=True` returns estimated credits without running. Expand costs 1 credit per 100 rows [S3] | V |
| Invent a Dataset | `client.datasets.invent(dataset_prompt≤10,000 chars, domains, subdomains, rows, training_type=instruction_dataset\|preference_pairs, translate, localize, estimate, idempotency_key)`. Domain codes come from `invent_domains()`. Output columns: `enhanced_prompt`, `enhanced_completion` [S4] | V |
| Invent row limits per request | Free 5,000 · Builder 50,000 · Enterprise 500,000. Over the limit returns HTTP 400 `PLAN_UPGRADE_REQUIRED` [S4] | V |
| Invent modality | Text only (technical report) [S46] | V (vendor paper) |
| AutoScientist create | `dataset_id` (required), `model`, `training_method` (`instruction`=SFT, `alignment`=SFT→DPO), `max_iterations` 1–5, `target_win_rate` (0.5,1], `hyperparams`, `augmentation_*_rows`, `column_mapping`, `warm_start` [S6] | V |
| Minimum data | SFT ≥1,000 rows. DPO ≥12,000 pairs [S6] | V |
| Base models | 24 IDs via `list_models()`. Examples: `google/gemma-3-4b-it`, `meta-llama/Llama-3.2-3B-Instruct`, `Qwen/Qwen3.5-0.8B`, `mistralai/Mistral-7B-Instruct-v0.2`, `openai/gpt-oss-20b`, up to 120B models. LoRA rank ≤64, LoRA or full [S7]. A "Tiny AutoScientist" app option limits runs to models under 10B [S6] | V |
| Hyperparams | `learning_rate` [1e-6, 5e-4], `n_epochs` 1–5, `batch_size`="max", LoRA `lora_r` ∈ {1..64, power of 2}, `lora_alpha` 1–2×r, `train_on_inputs`, scheduler options. The docs say "keep the recommended values unchanged" for most runs [S8] | V |
| Evaluation | `best_win_rate` = adapted model vs base model (or vs a warm-start checkpoint) on "evaluations derived from your dataset". **The judge and the held-out split are not specified** [S9] | V / NF |
| Duration | `wait_for_completion` has a default 4 h timeout. **Expected duration: NF** [S6] | V / NF |
| Export | `client.autoscientist.with_streaming_response.download(run_id)` returns a `.tgz` of the **best** iteration: `adapter_config.json`, `adapter_model.safetensors`, tokenizer, trainer state (PEFT-style LoRA). HF publishing is manual [S5] | V |
| Hosted inference of *our* model | **NF.** Inference Stacks lists only hosted catalog models (e.g. `gemma-4-31b-it`, priced in credits per 1M tokens) [S52] | NF |
| Ownership | Marketing copy says "yours to own, serve, and evolve" [S51]. The ToS page had no ownership clauses [S51] | A (not contractual) |
| Classification / uncertainty / structured outputs | No classification task and no confidence outputs documented. Structured output **is learnable** by putting JSON in the completions (A) | NF / A |
| Pricing / free credits | `adaptionlabs.ai/pricing` returned 404. Credit rates NF. Credits roll over and are topped up monthly [S54] | NF |
| Leaderboard | Not in the docs. An Adaption deck says the AutoScientist Leaderboard ranks models by domain across "40+ domains" [S48]. A past challenge required public weights + datasets [S49]. **The hackathon's $200 rule is not documented publicly** | S / NF |

### What this means for us
- The model is **a generative LLM fine-tuned with SFT to emit our JSON**, not a classifier. Its risk score, evidence spans, explanation and abstention all come out of one structured generation. Classification metrics are computed **by us** after parsing the JSON.
- Adaption's win rate measures "better than base", not fraud accuracy. Report it, but our **own evaluation on frozen real test sets** is the main evidence.
- Serving: **download the LoRA and run it locally** (PEFT merge → MLX or llama.cpp on the M4). Pick a base model whose weights we can download (Gemma and Llama are gated on HF; accept the licenses early).

## 2. Recommended workflow

```
[local] freeze test sets ─┐
[local] EMSCAD → SFT rows ─┼─► merge (train.jsonl, ~4.5k rows) ─► upload_file(column_mapping)
[Adaption] Invent ×4 runs ─┘        │
                                    ▼
                [Adaption] Adaptive Data: deduplication ON, prompt_rephrase OFF,
                           reasoning_traces OFF, estimate=True first
                                    ▼
                [Adaption] AutoScientist SFT run 1 (max_iterations=2)
                                    ▼
                download .tgz ─► local eval (parse JSON) ─► error analysis
                                    ▼
                targeted Invent top-up (failure cases) ─► AutoScientist run 2 (warm_start)
```

Why each setting:
- **`prompt_rephrase` OFF:** rephrasing would break the verbatim-evidence grounding.
- **`reasoning_traces` OFF:** it lengthens outputs and slows local inference. Turn it on only if credits allow an A/B test.
- **Run Adaptive Data on the merged train set:** this makes it a meaningful use of Adaption, not just a box ticked.
- **Hinglish:** generate it through Invent prompts, not `translate` (Hinglish has no ISO code).

### Pre-flight calls (free: estimates and listings)
1. `client.autoscientist.list_models()` → confirm a ≤4B text model.
2. `client.datasets.invent_domains()` → choose the closest domain code (A: likely something like a finance, legal or security domain; **check**).
3. Every `invent` / `adapt` call with `estimate=True` first → record credits in a cost log.
4. Ask the organizers: credit amount per team, plan tier (row limits), how hackathon leaderboard eligibility works, and whether publishing weights is required.

## 3. Model choice (A)

| Priority | Model | Why | Risk |
|---|---|---|---|
| 1 | `google/gemma-3-4b-it` | Listed [S7], multilingual, ~3 GB at 4-bit on M4, good at JSON | Gated HF weights. Confirm it is text-only (a `-VLM` variant also exists) |
| 2 | `meta-llama/Llama-3.2-3B-Instruct` | Listed, mature MLX/llama.cpp support | Weaker Hindi. Gated |
| 3 | `Qwen/Qwen3.5-0.8B` | Tiny and fast. Fallback if inference is slow | Lower quality |

Avoid >10B models: they cost more credits and we cannot run them locally on 16 GB.

## 4. Configuration

```python
# Invent (one call per scam family / slice; ~300–500 rows each)
client.datasets.invent(
    dataset_prompt=PROMPT_TEXT,          # below, ≤10,000 chars
    domains=[<code from invent_domains()>],
    rows=500, training_type="instruction_dataset",
    name="ps01-<family>-v1", estimate=True)   # then estimate=False

# Adaptive Data on merged train set
client.datasets.adapt(dataset_id,
    column_mapping={"prompt": "prompt", "completion": "completion"},
    recipe_specification={"recipes": {"deduplication": True,
                                      "prompt_rephrase": False,
                                      "reasoning_traces": False}},
    brand_controls={"blueprint": SYSTEM_PROMPT, "length": "concise"},
    estimate=True)

# AutoScientist
client.autoscientist.create(dataset_id=adapted_id,
    model="google/gemma-3-4b-it", training_method="instruction",
    max_iterations=2, target_win_rate=0.7,
    hyperparams={"training_type": "lora", "train_on_inputs": False})
    # everything else: platform-recommended values [S8]
```
Exact parameter value formats (for example, whether recipes are booleans) should be checked against the API reference at https://docs.adaptionlabs.ai/api/python. That page was not read.

## 5. Prompts

### 5.1 SYSTEM_PROMPT (blueprint, and the instruction header of every training prompt)
```
You are a recruitment-fraud analyst for job seekers in India and worldwide.
Analyse ONLY the artifact given (job post, recruiter chat, offer letter, email or SMS).
Return ONLY valid JSON with keys: verdict, risk_score, scam_types, journey_stage,
red_flags, green_flags, claims_to_verify, likely_next_scammer_move, next_safe_action,
language, explanation.
Rules: every "evidence" value must be copied verbatim from the artifact. Never invent
company facts. If the artifact is too short or ambiguous, use verdict
"insufficient_info" and say exactly what to verify. A fee, deposit, kit cost, crypto or
UPI "top-up" requested by an employer is a critical red flag. Explanations: 2–3 plain
sentences in the artifact's language (English, Hindi or Hinglish).
```

### 5.2 Invent prompt: scam families (repeat per family; swap the `{FAMILY}` block)
```
Generate realistic, diverse training examples for a model that detects recruitment
and internship fraud. Each row has a PROMPT and a COMPLETION.

PROMPT format:
"<SYSTEM_PROMPT text>\nARTIFACT_TYPE: <job_post|chat|offer_letter|email|sms>\nARTIFACT:\n<text>"
Mix: 30% job_post, 35% chat (WhatsApp/Telegram style, 4–14 turns, lines prefixed
[Recruiter]: / [Candidate]:), 20% offer_letter/email, 15% sms.
Setting: India-first (Indian cities, INR, UPI, Naukri/Internshala/LinkedIn references,
college students and freshers), 20% global (USD, US/UK/UAE).
Languages: 75% English, 25% Hinglish (Hindi in Latin script mixed with English, the way
real Indian WhatsApp messages are written). No Devanagari in this batch.

SCAM FAMILY: {FAMILY}
  e.g. advance_fee: "registration", "training", "joining kit", "refundable security
  deposit", "document verification" fees, often framed as deducted from first salary.
Vary journey_stage across advert, first_contact, interview, offer, payment_request,
post_payment. Chats should show realistic escalation: friendly hook -> move to
WhatsApp/Telegram -> fake legitimacy (company name, fake HR title, ID card image
mention) -> urgency -> money or data request.
Vary sophistication: 30% obvious, 40% moderate, 30% subtle (good grammar, real-sounding
company, plausible salary).
Use fictional company names or clearly fake look-alike domains; never use real people's
phone numbers or real email addresses (use 98XXXXXX12 style and example-style domains).

COMPLETION: valid JSON only, schema:
{"verdict","risk_score"(0-100),"scam_types"[...],"journey_stage","red_flags":[{"tactic",
"evidence"(EXACT substring copied from ARTIFACT),"why"}],"green_flags":[...],
"claims_to_verify":[{"type","value"}],"likely_next_scammer_move","next_safe_action",
"language","explanation"}
For this family verdict is "likely_scam" or "suspicious" (subtle cases with weak
evidence) and risk_score 55-98. next_safe_action must be concrete (e.g. verify the
domain on the company's official careers page, never pay, report at cybercrime.gov.in
or call 1930). Explanation in the artifact's language.

Do NOT generate examples of: task-based "like/review/rating" pay-to-earn scams.
```
Families (one Invent call each, ~300 rows): `advance_fee`, `fake_internship_certificate`, `brand_impersonation` (free-mail or look-alike domain, offer without interview), `data_harvesting` (Aadhaar/PAN/bank/OTP), `overseas_visa`, `crypto_investment_bait`. **`task_scam` is held out** for the OOD test.

### 5.3 Invent prompt: hard negatives (~700 rows)
```
Generate LEGITIMATE recruitment artifacts that superficially resemble scams, with the
same PROMPT format and mix as before (India-first, 25% Hinglish). Include: genuine
SMEs/startups that use WhatsApp for HR; unpaid or low-stipend internships with clear
duties and mentors; high-salary but realistic tech roles with interview rounds;
government recruitment notices that mention an application fee paid only on the
official .gov.in / .nic.in portal; staffing agencies that state the client company and
never charge candidates; remote roles with proper contracts; campus placement drives
via the college T&P cell.
COMPLETION JSON: verdict "likely_legit" (risk 3-30) or "suspicious" only if a genuinely
ambiguous signal exists (risk 30-50). red_flags may contain mild items with verbatim
evidence; green_flags must cite verbatim evidence (interview rounds, official domain,
clear role, no payment). next_safe_action: a proportionate verification step.
```

### 5.4 Invent prompt: insufficient-info (~200 rows)
Short (1–3 line) forwards such as "Hi, we saw your resume, are you interested in a part time job?". COMPLETION: `verdict="insufficient_info"`, `risk_score` 35–60, and `claims_to_verify` plus a `next_safe_action` that asks for specific details. Include the likely next scammer move when the pattern fits.

## 6. Leaderboard and prize notes
- The $200 leaderboard prize requires reaching #1 in a **domain**. Domains and the ranking method are not documented publicly [S48]. **Ask the organizers on day 1.** Do not shape the product around the prize.
- The "Best Use of Adaption" prize is best served by visibly using **all three steps** (Invent → Adaptive Data → AutoScientist), plus a warm-start second iteration driven by error analysis.

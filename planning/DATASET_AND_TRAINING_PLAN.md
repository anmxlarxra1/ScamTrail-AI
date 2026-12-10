# DATASET & TRAINING PLAN (same-day pilot)

Extends `research/DATASET_STRATEGY.md`. That file has the source list and licences; this one covers only what changes today.

## 1. Sources

| Source | URL | Licence / permission | Size | Language | Origin | Use |
|---|---|---|---|---|---|---|
| EMSCAD | Kaggle `shivamb/real-or-fake-fake-jobposting-prediction` (HF mirror lists CC0; the original was released for research) | Research use; **check the original terms** | 17,880 posts, 866 fraud | EN | **Real** | Baseline A training + **real posting test set** (grouped split). Not sent to Adaption |
| Adaption Invent | our prompts | Our output (Adaption ToS) | ~1,300 rows | EN + Hinglish | **Synthetic (Adaption)** | **Training only** |
| Conversation test set | written in `intel/data/test/` | Ours | 150–200 conversations | EN, Hinglish, ~20 Devanagari | **Synthetic, written by people and Claude, not by Adaption.** Modelled on public advisories (`research/SOURCES.md` S16–S23) | **Test only. Never uploaded** |
| Real messages you have (optional) | yours | Your consent; redacted | any | any | **Real** | Test only, reported as a separate slice |
| `bolewara/hinglish-scam-text-dataset` and similar | `research/SOURCES.md` S33–S35 | Check the dataset cards | Tiny | — | Synthetic / unknown | Style reference only. **Not used for test** |

**Honest gap:** no authentic public recruitment *conversations* exist. All conversation results will be labelled **"synthetic test set"**. Real-world evidence comes from the EMSCAD posting set and from any real messages you provide.

## 2. Label schema (completion JSON, frozen in Batch 1)

```json
{"verdict": "likely_scam|suspicious|likely_legit|insufficient_info",
 "risk_score": 0-100,
 "stage": "advert|first_contact|screening|offer|payment_or_data_request|post_payment",
 "tactics": [{"tactic": "<enum>", "evidence": "<exact substring of input>"}],
 "scam_family": "advance_fee|fake_internship_certificate|brand_impersonation|data_harvesting|overseas_visa|task_scam|none",
 "language": "en|hinglish|hi",
 "next_safe_action": "<1 sentence>"}
```
Tactic enum (10): `fee_or_deposit`, `personal_payment_channel`, `identity_data_request`, `unrealistic_pay`, `no_real_selection`, `urgency`, `channel_shift`, `unverifiable_identity`, `task_topup`, `certificate_for_money`.

Fields held locally, outside the prompt: `id`, `source`, `origin(real|synthetic_adaption|synthetic_authored)`, `split`, `cluster_id`, `payment_turn_index`, `is_hard_negative`.

Input format: `ARTIFACT_TYPE: chat|post|offer\n[Recruiter]: …\n[Candidate]: …`. Training data uses prompt/completion columns, not the `chat` role column, because the artifact is the data being analysed, not a dialogue with the model.

## 3. Pilot training set (~1,200 rows after QC; AutoScientist minimum is 1,000)

> **Updated after the PS was verified (posting-centric, see `HACKATHON_REQUIREMENTS.md`):** about 45% of rows are postings. That includes ~400 **real EMSCAD training-split postings turned into SFT rows by Adaptive Data** (a real raw file → training data, which is the event's first listed path). Conversations drop to ~35%. The `explanation` field is mandatory. Provenance registry: `intel/data/SOURCES.csv`. The table below shows the original composition; scale it to these proportions.

| Slice | Rows | Notes |
|---|---|---|
| Scam conversations, 5 families (advance_fee, certificate, impersonation, data_harvesting, overseas) | 500 | Every stage is represented. **Conversation prefixes are included** so the model learns to call earlier stages |
| Hard negatives (genuine SMEs on WhatsApp, low-stipend internships, government fee only on official portals, staffing agencies) | 400 | Controls false positives |
| insufficient_info (1–3 line openers) | 150 | Teaches abstention |
| Scam/legit job posts | 150 | Keeps posting ability |
| Hinglish share across all slices | ~35% | Requested in the Invent prompt |

**`task_scam` is held out** from all training data and is used for the unseen-family test.

## 4. Integrity controls

1. **Test sets are written and frozen (sha256 recorded) before any Invent call.**
2. Test data is never sent to Adaption. Invent prompts describe tactics only and never include test text.
3. **Leakage:** MinHash (5-gram shingles, Jaccard ≥ 0.6) between every training row and every test row; matches are dropped. Within the test set, near-duplicates are clustered so each cluster is counted once. EMSCAD is split by company + MinHash cluster.
4. **QC gates on training rows:** JSON parses; enums are valid; **every `evidence` is an exact substring** (rows that fail are dropped); verdict is consistent with family and hard-negative status; manual spot-check of 50 rows. **Gate: ≥95% pass before upload.**
5. **PII:** Invent prompts require fictional names, `98XXXXXX12`-style numbers and example domains. A regex scan (reusing `core/privacy.py` patterns + email/phone) runs on all rows. Your real messages are redacted before they are stored.

## 5. Pilot training configuration

```
Invent: 4 calls (scam / hard-neg / insufficient / posts), estimate=True first
Adaptive Data: deduplication ON, prompt_rephrase OFF, reasoning_traces OFF, estimate first
AutoScientist: model=google/gemma-3-4b-it, training_method=instruction,
               max_iterations=1, hyperparams: lora, train_on_inputs=False, others default
```
**Cost:** unknown until `estimate=True`. Budget cap to set with you in Batch 1, at or below the $500 credit if this is the Hackyard event.
**Duration:** unknown. Plan for 1–4 h, during which we work on evaluation and integration.

**Scale-up condition (run 2, warm start, about 1k extra error-targeted rows):** the pilot passes the gate in `EVALUATION_PLAN.md` §3, **and** run 1 took less than 2.5 h, **and** credits remain.

# DATASET STRATEGY (Task 4)

## 1. Candidate sources

| Source | Size / content | License | Quality notes | Use |
|---|---|---|---|---|
| **EMSCAD** (Univ. of the Aegean) [S30]; Kaggle copy `shivamb/real-or-fake-fake-jobposting-prediction` [S31]; HF mirror `victor/real-or-fake-fake-jobposting-prediction` (listed CC0-1.0) [S36] | 17,880 postings, 866 fraud (**4.8%**), 2012–14, mostly US/UK, English [S60] | Released for research. The HF mirror says CC0, but **check the original terms** | Dated. Posting-only. Strong shortcuts (e.g. industry field, missing company profile) [S60] | Real train + **real test**. Hard negatives |
| `agnialf/Internship-Job-Scam-Dataset` [S32] | Derived from EMSCAD, with fraud indicators | Check the card | **Duplicates EMSCAD**, so it would leak into the test set | Only for indicator ideas. Do not combine as independent data |
| `bolewara/hinglish-scam-text-dataset` [S33] | 35 hand-written Hinglish scam samples + UCI SMS spam | Check the card | Tiny, synthetic, mostly financial scams | Style reference for Hinglish prompts only |
| `Aioshi/smolified-fakejob` [S34] | Short Indian-context fake-job prompts | Check the card | Probably synthetic, unknown provenance | Exploration only. Not for test |
| `ysangam/Indian_Cyber_Scam_PhoneCall_Hinglish_Dataset` [S35] | Hinglish scam call transcripts (police / digital arrest) | Check the card | Not recruitment | Optional out-of-domain negatives: "scam, but not job fraud" |
| **Team-curated Indian set (new)** | 200–300 items. Scams are paraphrased from public police / news / advisories [S16–S19][S21–S23]. Genuine items come from official career pages and campus notices | Our own, with sources noted | High value, high effort | **Real Indian test set (never sent to Adaption)** |
| **Adaption Invent a Dataset** [S4] | Synthetic SFT rows from a ≤10,000-char prompt | Ours (output) | Quality claims come from the vendor [S46] | Training data only |

No public dataset of Hinglish recruitment-scam *conversations* was found. We must create one, which is a differentiator.

## 2. Unified schema

The data is stored as SFT rows: `prompt` → `completion`. Training an LLM on SFT is the only task type the AutoScientist docs confirm; classification heads are not documented [S6].

**prompt** = a fixed instruction header + `ARTIFACT_TYPE: job_post | chat | offer_letter | email | sms` + the artifact text. Chats use the form `[Recruiter]: … / [Candidate]: …`.

**completion** = strict JSON:
```json
{
  "verdict": "likely_legit | suspicious | likely_scam | insufficient_info",
  "risk_score": 0,
  "scam_types": ["advance_fee | task_scam | fake_internship_certificate | brand_impersonation | data_harvesting | overseas_visa | crypto_investment_bait | none"],
  "journey_stage": "advert | first_contact | interview | offer | payment_request | post_payment",
  "red_flags": [{"tactic": "fee_request | channel_shift | urgency | unrealistic_pay | no_interview | free_email_domain | vague_role | personal_data_request | ...", "evidence": "<verbatim quote from input>", "why": "<1 sentence>"}],
  "green_flags": [{"signal": "...", "evidence": "<verbatim quote>"}],
  "claims_to_verify": [{"type": "company | email_domain | url | phone | salary", "value": "..."}],
  "likely_next_scammer_move": "<1 sentence or null>",
  "next_safe_action": "<1–2 sentences>",
  "language": "en | hi | hinglish",
  "explanation": "<2–3 plain sentences, in the user's language>"
}
```

**Metadata columns.** These stay local and are never part of the prompt:
- `source`: emscad / invent / curated
- `scam_family`
- `split`
- `cluster_id`: the MinHash cluster
- `is_hard_negative`

## 3. Size and composition (target ≈ 4,500 training rows)

| Slice | Rows | Notes |
|---|---|---|
| EMSCAD fraud (train portion) | ~650 | Completion built from the label plus rule-extracted evidence quotes, then checked by hand on a sample |
| EMSCAD genuine, stratified, incl. hard negatives | ~1,100 | Remote, entry-level and high-pay genuine roles |
| Invent: scam artifacts, 6 families × posts/chats/offers | ~1,800 | ≥40% chats and offer letters |
| Invent: **hard negatives** | ~700 | Real-looking legitimate cases that resemble scams: WhatsApp contact from genuine SMEs, unpaid or low-stipend internships, government exam application fees on official portals, staffing agencies, high-pay legitimate tech roles |
| Invent: Hinglish / Hindi variants | ~600 (≈15%) | Hinglish is requested **inside the prompt**. The translate API takes ISO 639-1 codes [S53], so Hinglish is not a code; `hi` is unverified |
| Insufficient-info cases | ~200 | Short or ambiguous snippets. Teaches the model to abstain |

AutoScientist needs at least 1,000 rows for SFT. DPO needs ≥12,000 pairs [S6], so **DPO is out of scope**.

## 4. Splits (built so evaluation stays independent)

1. **Freeze all test sets first, before generating anything.**
   - `test_real_emscad`: 600 stratified rows, ~150 fraud
   - `test_india_curated`: 200–300 rows
   - `test_ood_family`: one scam family (recommend **task_scam**) that appears in **no** training data, real or synthetic. Built from curated and public examples, 80–120 rows
2. Deduplicate EMSCAD with MinHash (Jaccard ≥ 0.8) and split **by cluster and by company name**, so near-identical templates never span train and test.
3. **Test data is never uploaded to Adaption** (no Invent seeds, no Adaptive Data runs). This keeps augmentation from paraphrasing test items into the training set.
4. Invent prompts may describe *tactics* but must not paste test examples. Use the OOD family name only in a "do not generate" list.
5. Validation set: 400 rows, mixed synthetic and real, used for prompt and threshold tuning only.
6. Report synthetic-only results **separately** from real-data results. Headline numbers come from real tests only.

## 5. Labeling and quality control (automated, cheap)

- **Schema check:** the JSON parses and the enums are valid.
- **Grounding check:** every `evidence` string must be an exact substring of the prompt artifact. Drop or repair rows that fail.
- **Label consistency:** the `scam_family` requested in Invent must match `scam_types`. Hard negatives must come out as `likely_legit` or `insufficient_info`.
- **Leak check:** MinHash every synthetic row against all test sets and drop matches.
- **Human audit:** 2 people review 100 random rows (κ is optional). Fix the prompt, not individual rows.
- **Privacy:** run Presidio [RESEARCH §5] on curated real items. Replace phones and emails with realistic fakes on the same domain *type* (free-mail vs corporate), so the signal is kept.
- **Imbalance:** train near 45% scam / 55% legit+insufficient. Evaluate on the **natural** imbalance (EMSCAD 4.8%) and report PR-AUC, not accuracy.

## 6. How synthetic data helps without contaminating evaluation

Synthetic data supplies **coverage**: modern families, chats, Hinglish and hard negatives. Real data supplies **ground truth**. Evaluation stays clean because of rules 1–6 above: test sets are frozen first, never sent to Adaption, cluster-split, MinHash-filtered against synthetic data, include a held-out OOD family, and results are reported separately.

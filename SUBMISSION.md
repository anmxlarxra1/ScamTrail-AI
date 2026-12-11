# ScamTrail: early-warning recruitment-fraud analyst (AI BuildFest 2026 · Track 01 · PS 01)

> **"Other tools score a job post. ScamTrail reads the post *or the whole recruiter chat*, quotes the exact lines that give the scam away, and warns you before the fee request, in English, Hinglish or Hindi."**

## 1. Problem
Students and freshers lose money to fake jobs and internships. In India the money is usually lost *after* the posting: on WhatsApp/Telegram chats that move from "you are selected" to a "refundable registration fee", "kit charge" or Aadhaar/OTP request. Existing tools score English postings, give opaque scores, and miss Hinglish. Our audit of the pre-existing system measured this: a Hinglish chat asking for a ₹1,500 joining fee plus an Aadhaar photo scored **18/100 (LOW)**.

## 2. Solution (covers all 5 PS-01 expectations)
| PS 01 expectation | ScamTrail |
|---|---|
| 1. Analyse job/internship descriptions | Posting, chat, offer letter, email, SMS, or a screenshot (in-browser OCR, English + Hindi) |
| 2. Misleading salary, unrealistic offers, fraudulent requirements | Tactic tags: `unrealistic_pay`, `fee_or_deposit`, `no_real_selection`, `identity_data_request`, `unverifiable_identity`… |
| 3. Risk assessment | Verdict (likely scam / suspicious / likely legit / **not enough information**), 0-100 risk, **scam-journey stage** |
| 4. Understandable explanations | Every red flag is an **exact quote** (checked server-side; invented quotes are hidden) plus a plain-language explanation in the user's language |
| 5. Accessible interface | Keyboard and screen-reader labels, high-contrast badges, dark mode, Hindi/Hinglish input, a "what usually comes next" warning and a safe next step (1930 / cybercrime.gov.in) |

**Signature features:** message-by-message **replay** that shows the first warning *before* the money request; a side-by-side view with the original ScamShield result; and a measured A/B/C results panel.

## 3. How Adaption is used (all three products, each doing real work)
| Step | Adaption product | What it did | Credits |
|---|---|---|---|
| Real data → training data | **Adaptive Data** | 971 **real** EMSCAD training-split postings → schema-conformant SFT rows, guided by the human fraud label; dedup on, rephrase off (keeps quotes verbatim); 20% **localised to India/Hindi** | 13 |
| Data that doesn't exist publicly | **Invent-a-Dataset** | 5 targeted slices driven by the untrained model's dev-set weaknesses: India postings with subtle scams, chats ending **before** payment (early warning), hard negatives, ambiguous first messages, **Hinglish-only** | 110 |
| Model | **AutoScientist** | SFT LoRA on **Qwen3.5-4B**: run 1 (v1, 1,325 rows) and run 2 (v2, 2,084 rows), 3 iterations each, AdaptYourWorld voucher | 0 |

Every paid call was preceded by `estimate=True` and logged in `intel/results/credit_ledger.csv`. Total: **123 credits**. Platform data-quality reports: `intel/results/adaption_insights.json`.

## 4. Data and integrity
- **Sources:** `intel/data/SOURCES.csv` (licences, real vs synthetic). Dataset report: `intel/results/DATASET_REPORT.md`, `train_v2_report.json`.
- **v2 training set:** 2,000 unique rows (964 real-derived, 1,036 Invent), 1,013 scam/suspicious vs 987 legit/insufficient; en 1,584 · Hinglish 332 · Hindi 84.
- **Quality checks on every row (`intel/scripts/qc_train.py`):** JSON schema; every evidence quote must be a verbatim substring; EMSCAD rows must match the human label; PII repaired with fictional values; held-out scam family removed; near-duplicates (MinHash) dropped within training **and against every test/dev item**.
- **Frozen tests created and hashed before any training data existed** (`intel/data/test/SHA256SUMS`), never uploaded to Adaption, never used for tuning. Model selection uses dev data only (`intel/eval/select_model.py`, rules fixed in advance).
- **Real vs synthetic results are reported separately.** The real-world headline is EMSCAD postings with a leakage-safe grouped split.

## 5. Results (measured once on frozen tests; full tables: `intel/results/RESULTS.md`)
A = original ScamShield (TF-IDF+LR retrained on a grouped split, plus rules). B = Qwen3.5-4B untrained. C = Qwen3.5-4B + Adaption LoRA (Run 2, selected on dev). **D = deployed ScamTrail = C OR classic model (p≥0.5), fixed on dev before the final C test numbers.**

| Frozen test | A | B | C | **D (deployed)** |
|---|---|---|---|---|
| **Real EMSCAD postings: F1 [95% CI]** | 0.76 [0.68–0.84] | 0.19 [0.07–0.31] | 0.40 [0.25–0.53] | **0.83 [0.75–0.90]** |
| Real postings: recall / FPR | 0.80 / 9% | 0.11 / 0% | 0.26 / 1% | **0.76 / 2%** |
| Real postings minus 6 with near-duplicates in training (sensitivity) | 0.75 | 0.20 | 0.42 | **0.83** |
| *Classic ML component alone, same 291 postings (post-hoc):* F1 **0.81** [0.72–0.88], recall 0.71, FPR 1.3% | | | | |
| English recruitment messages F1 (synthetic, n=26) | 0.84 | 0.93 | 1.00 | 1.00 |
| Hinglish + Hindi F1 / FPR (synthetic, n=24) | 0.25 / 0% | 0.97 / 10% | **1.00 / 0%** | 1.00 / 0% |
| Unseen scam family (task scams) F1 (synthetic, n=8) | 0.67 | 1.00 | 1.00 | 1.00 |
| Third-party code-mixed set F1 / FPR (n=159) | 0.40 / 11% | 0.78 / 32% | 0.75 / **14%** | 0.76 / 17% |
| Warned before the money request (24 scam chats) | 21% | 83% | 83% | 83% |
| False alarms on legitimate chat prefixes | 5% | 9.5% | **4.8%** | 4.8% |
| Valid JSON / grounded evidence (real postings) | – | 99.7% / 96% | 99.7% / **98.5%** | – |

**What Adaption training changed (C vs the same model untrained, B):** real-posting F1 0.19 → 0.40; Hinglish false alarms 10% → 0%; third-party false alarms 32% → 14%; false alarms on legitimate chat prefixes halved; evidence grounding 96% → 98.5%; stage accuracy up on 3 of 4 authored sets. **Honest limit:** C alone still misses most real postings (recall 0.26). The deployed hybrid D reaches 0.83 F1, but its classic ML component alone already scores 0.81 on the same postings: the trained LLM adds only 3 extra frauds (and 1 false alarm) there, a gain within the confidence intervals. Its measured value is elsewhere: Hinglish/Hindi and chat understanding (classic model: Hinglish F1 0.25), early warning before payment (83% vs 21%), fewer false alarms, quoted evidence and stage tracking. Root cause (training/dev data): our output format requires a verbatim red-flag quote, but many real EMSCAD frauds contain no quotable red flag (their signal is statistical style), so the LLM is confidently wrong on them (risk scores cluster at 5-15 or 85-95; no threshold helps).

**Selection and integrity notes.** Run 1 and Run 2 tied on the pre-set dev rules; a lower-FPR tie-break (added after the tie, decided by one posting) chose Run 2. Dev recall (0.62) turned out to be inflated by one 20-posting template group; counted one posting per group it was 0.35 (C) vs 0.13 (B). The hybrid was chosen on dev (commit `0e083c7`) before the final C test numbers existed. No tuning on test data.

## 6. Architecture
```mermaid
flowchart LR
  U[User: post / chat / screenshot] -->|OCR in browser| UI[React UI /scamtrail]
  UI --> API[FastAPI /api/scamtrail/analyze]
  API --> M[Qwen3.5-4B + Adaption LoRA\nmlx_lm.server :8080]
  API --> G[Grounding check:\ndrop quotes not in input]
  API --> R[Rule-engine safety floor\npayment/identity in recruiter lines => at least suspicious]
  API --> K[Classic TF-IDF+LR model\np>=0.5 => at least suspicious (hybrid D)]
  API --> N[Stage -> next-step guidance\ndeterministic table]
  UI --> A0[/api/analyze: original ScamShield\nfor side-by-side/]
  subgraph Adaption
    AD[Adaptive Data: real EMSCAD] --> T[train set]
    IV[Invent: 5 targeted slices] --> T
    T --> AS[AutoScientist SFT LoRA]
  end
  AS -->|download LoRA, PEFT->MLX| M
```

## 7. Run it
```
./start.sh                                      # original ScamShield (unchanged)
cd intel && python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt   # model tooling
./start_demo.sh                                 # model server + backend + UI -> http://localhost:5173 (free ports chosen automatically)
PUBLIC=1 ./start_demo.sh                        # single-origin build for a tunnel (visitor text never stored, deletes disabled); then: ngrok http 5173
```
**Zero-cost hosting, as checked:** Adaption's inference API serves only its own catalogue models (9 hosted models); our fine-tuned LoRA cannot be hosted there. Options: (1) **tunnel from the demo Mac** (`PUBLIC=1 ./start_demo.sh` then `ngrok http 5173`): free, real model, needs the Mac running; (2) Hugging Face Spaces free CPU with a 4-bit GGUF of the merged model: free but about 60-90 s per analysis; (3) recorded video as a fallback. Recommended: (1) during judging plus (3).
Requires Apple Silicon (MLX). The 4-bit model needs about 3.2 GB of memory and runs at about 27 tokens/s on a MacBook Air M4 (measured 7-15 s per analysis in the browser; the shared prompt is already cached, the time is output generation).

## 8. What existed before vs what we built
**Pre-existing (teammate's ScamShield, commit `d58c450`):** React/FastAPI app, TF-IDF+LR model, 20-rule engine, history/PDF/CSV, dashboard.
**Built during the hackathon (branch `scamtrail`):** grouped leakage-safe evaluation, frozen multilingual test sets, Adaption data pipeline and QC, AutoScientist training and model selection, PEFT→MLX conversion, `/api/scamtrail` service with grounding and safety floor, ScamTrail UI (replay, evidence highlighting, OCR, results panel), public-demo hardening.

## 9. Limitations (honest)
- Conversation and Hinglish test sets are **synthetic** (written by the team, or third-party authored); only EMSCAD postings are real-world. No public corpus of real recruitment chats exists.
- Invent under-delivered Hinglish in mixed-language slices; a Hinglish-only slice fixed most of it.
- EMSCAD is US/UK 2012-14 data; Indian real-world postings are covered only by synthetic and localised rows.
- No company-registry or domain verification. Company names and domains are explicitly marked "not verified".
- Local MLX inference: judges need the hosted tunnel or the recorded video.
- The trained model alone (C) has low recall on real postings (0.26); the deployed hybrid relies on the classic classifier for that.
- Test sets for chats/Hinglish are small (n = 8-26): several systems score 1.00 there, so they cannot separate B, C and D.
- Dashboard/History/Analytics show the 37 synthetic Demo-Mode records, labelled as such in the UI.
- Accessibility: ScamTrail pages (landing, analysis, Model & evidence) pass an automated WCAG 2 AA audit (axe-core, 0 violations); the inherited classic pages still have contrast issues (History) and unlabelled chart shapes (Dashboard).
- Run 3 was not attempted: the root cause (verbatim-quote format vs quote-less real frauds) would not be fixed by more of the same data, and it did not fit the time budget with proper validation. No independent real fraud holdout remains for re-tuning the hybrid threshold, so it stays at the pre-declared 0.5.

## 10. Demo script (3 min)
1. **Hook (20 s):** "Most job-scam money is lost in the chat, not the posting." Paste the Hinglish WhatsApp sample into the original analyser: **LOW**.
2. **ScamTrail (60 s):** same chat → **Replay** → the first warning lights up *before* the "verification charge 1800" line; the stage bar shows the step reached; quotes are highlighted; safe next step shown.
3. **Fair check (25 s):** "Genuine startup offer" sample → likely legitimate (no false alarm).
4. **Screenshot (20 s):** upload a WhatsApp screenshot → text extracted → analysed.
5. **Proof (45 s):** Model & evidence page: real postings F1 0.76 (original) → 0.83 (ScamTrail) at 2% false positives; Hinglish 0.25 → 1.00; early warning 21% → 83%; "selected on dev, tested once on frozen sets."
6. **Adaption (10 s):** Adaptive Data on real postings + Invent for missing data + AutoScientist, 123 credits.

## 11. Pitch outline
Problem (₹ lost in chats; 42% of Indian WhatsApp users received fake offers, LocalCircles) → why tools fail (posting-only, English-only, opaque) → ScamTrail demo → measured results → Adaption pipeline → users (students, placement cells, job boards via API) → limits and next steps (real-chat data partnerships with college placement cells, a WhatsApp forward bot).

## 12. Judge Q&A
- **"Isn't this an LLM wrapper?"** No. The model is our own LoRA trained with AutoScientist on data we built. The untrained model (B) is measured separately: real-posting F1 0.19 vs 0.40 after training.
- **"Why a hybrid?"** Measured on dev: the LLM catches chats, Hinglish and early signals; the classic classifier catches real postings. Combined (decided on dev, tested once): F1 0.83 on real postings vs 0.81 for the classic ML component alone (small, within CI) and 0.76 for the original rules+ML app; the hybrid's real value is that one system handles postings, chats and Hinglish with quoted evidence.
- **"Did you tune on the test?"** No. Rules and the hybrid were committed before the final test run (git history shows the times). We also report what went wrong: dev recall was inflated by template duplicates, and the Run 1/Run 2 tie-break was added after the tie.
- **"Synthetic test leakage?"** Tests were frozen and hashed first, never uploaded, MinHash-filtered against all training rows; one scam family (task scams) was entirely held out; real EMSCAD results are reported separately.
- **"False positives?"** FPR is reported on real genuine postings and on hard-negative chats; "not enough information" avoids accusing on thin evidence.
- **"Hallucinated reasons?"** Quotes are checked server-side and dropped if not verbatim; the UI states how many were hidden.
- **"Why not just use the rules?"** Rules miss Hinglish and euphemisms (measured: Hinglish recall 0.14); they remain as a safety floor.
- **"Cost?"** 123 Adaption credits for data; training free with the event voucher; inference runs locally at about 3 GB.

## 13. Submission checklist
- [x] Demo video: `docs/demo/scamtrail_demo.webm` (1:46, live model, captions; voice-over script in `docs/demo/DEMO_SCRIPT.md`)
- [x] Unstop text + 20 judge Q&A: `docs/SUBMISSION_KIT.md`
- [x] C and D evaluated once on frozen tests; section 5 filled from `intel/results/RESULTS.md`
- [ ] Public tunnel URL tested (optional)
- [x] Repo pushed (private `anmxlarxra1/scamtrail`) with this file, README pointer and CHECKPOINT.md
- [ ] Make the repo accessible to judges (share access or make public: your decision)
- [ ] Team details and project title on Unstop
- [ ] Optional: publish the dataset or adapter on Hugging Face (licence check: exclude EMSCAD-derived rows if unclear)

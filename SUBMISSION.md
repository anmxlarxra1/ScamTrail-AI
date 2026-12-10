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

## 5. Results (measured; `intel/results/RESULTS.md`)
A = original ScamShield (TF-IDF+LR retrained on a grouped split, plus rules). B = Qwen3.5-4B untrained. C = Qwen3.5-4B + Adaption LoRA (selected on dev).

| Frozen test | A | B | C |
|---|---|---|---|
| **Real EMSCAD postings: F1 / recall / FPR** | 0.76 / 0.80 / 0.09 | 0.19 / 0.11 / 0.00 | _pending_ |
| Hinglish + Hindi (authored) F1 | 0.25 | 0.97 | _pending_ |
| Unseen scam family (task scams) F1 | 0.67 | 1.00 | _pending_ |
| Warned before the money request (scam chats) | 21% | 83% | _pending_ |
| Valid JSON / grounded evidence | n/a | 99.7% / 96% | _pending_ |

**Finding that motivated training:** the untrained LLM is excellent on chats and Hinglish but misses almost all *real* fraudulent postings (recall 0.11). The classic classifier catches them but fails on Hinglish (recall 0.14). Training targets real-posting fraud while preserving the LLM's multilingual and early-warning strengths.

## 6. Architecture
```mermaid
flowchart LR
  U[User: post / chat / screenshot] -->|OCR in browser| UI[React UI /scamtrail]
  UI --> API[FastAPI /api/scamtrail/analyze]
  API --> M[Qwen3.5-4B + Adaption LoRA\nmlx_lm.server :8080]
  API --> G[Grounding check:\ndrop quotes not in input]
  API --> R[Rule-engine safety floor\npayment/identity => at least suspicious]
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
API_PORT=8001 ./start_demo.sh                   # model server + backend + UI -> http://localhost:5173/scamtrail
PUBLIC=1 API_PORT=8001 ./start_demo.sh          # single-origin build for a tunnel (history/delete disabled); then: ngrok http 5173
```
**Zero-cost hosting, as checked:** Adaption's inference API serves only its own catalogue models (9 hosted models); our fine-tuned LoRA cannot be hosted there. Options: (1) **tunnel from the demo Mac** (`PUBLIC=1 ./start_demo.sh` then `ngrok http 5173`): free, real model, needs the Mac running; (2) Hugging Face Spaces free CPU with a 4-bit GGUF of the merged model: free but about 60-90 s per analysis; (3) recorded video as a fallback. Recommended: (1) during judging plus (3).
Requires Apple Silicon (MLX). The 4-bit model needs about 3.2 GB of memory and runs at about 27 tokens/s on a MacBook Air M4 (8-12 s per analysis).

## 8. What existed before vs what we built
**Pre-existing (teammate's ScamShield, commit `d58c450`):** React/FastAPI app, TF-IDF+LR model, 20-rule engine, history/PDF/CSV, dashboard.
**Built during the hackathon (branch `scamtrail`):** grouped leakage-safe evaluation, frozen multilingual test sets, Adaption data pipeline and QC, AutoScientist training and model selection, PEFT→MLX conversion, `/api/scamtrail` service with grounding and safety floor, ScamTrail UI (replay, evidence highlighting, OCR, results panel), public-demo hardening.

## 9. Limitations (honest)
- Conversation and Hinglish test sets are **synthetic** (written by the team, or third-party authored); only EMSCAD postings are real-world. No public corpus of real recruitment chats exists.
- Invent under-delivered Hinglish in mixed-language slices; a Hinglish-only slice fixed most of it.
- EMSCAD is US/UK 2012-14 data; Indian real-world postings are covered only by synthetic and localised rows.
- No company-registry or domain verification. Company names and domains are explicitly marked "not verified".
- Local MLX inference: judges need the hosted tunnel or the recorded video.

## 10. Demo script (3 min)
1. **Hook (20 s):** "Most job-scam money is lost in the chat, not the posting." Paste the Hinglish WhatsApp sample into the original analyser: **LOW**.
2. **ScamTrail (60 s):** same chat → **Replay** → the first warning lights up *before* the "verification charge 1800" line; the stage bar shows the step reached; quotes are highlighted; safe next step shown.
3. **Fair check (25 s):** "Genuine startup offer" sample → likely legitimate (no false alarm).
4. **Screenshot (20 s):** upload a WhatsApp screenshot → text extracted → analysed.
5. **Proof (45 s):** results panel: A vs B vs C on real postings, Hinglish and early warning; "selected on dev, tested once on frozen sets."
6. **Adaption (10 s):** Adaptive Data on real postings + Invent for missing data + AutoScientist, 123 credits.

## 11. Pitch outline
Problem (₹ lost in chats; 42% of Indian WhatsApp users received fake offers, LocalCircles) → why tools fail (posting-only, English-only, opaque) → ScamTrail demo → measured results → Adaption pipeline → users (students, placement cells, job boards via API) → limits and next steps (real-chat data partnerships with college placement cells, a WhatsApp forward bot).

## 12. Judge Q&A
- **"Isn't this an LLM wrapper?"** No. The model is our own LoRA trained with AutoScientist on data we built. The untrained model (B) is measured separately and fails on real postings.
- **"Synthetic test leakage?"** Tests were frozen and hashed first, never uploaded, MinHash-filtered against all training rows; one scam family (task scams) was entirely held out; real EMSCAD results are reported separately.
- **"False positives?"** FPR is reported on real genuine postings and on hard-negative chats; "not enough information" avoids accusing on thin evidence.
- **"Hallucinated reasons?"** Quotes are checked server-side and dropped if not verbatim; the UI states how many were hidden.
- **"Why not just use the rules?"** Rules miss Hinglish and euphemisms (measured: Hinglish recall 0.14); they remain as a safety floor.
- **"Cost?"** 123 Adaption credits for data; training free with the event voucher; inference runs locally at about 3 GB.

## 13. Submission checklist
- [ ] C evaluated on frozen tests; tables in sections 5 and 12 filled from `intel/results/RESULTS.md`
- [ ] Demo video (backup) recorded
- [ ] Public tunnel URL tested (optional)
- [ ] Repo pushed with this file, README pointer and CHECKPOINT.md
- [ ] Team details and project title on Unstop
- [ ] Optional: publish the dataset or adapter on Hugging Face (licence check: exclude EMSCAD-derived rows if unclear)

# Unstop submission answers (copy-paste)

**1. Team Name**
chitkaraguysss

**2. Project Title**
ScamTrail: Early Warning for Fake Jobs and Internships

**3. Problem Statement / Challenge**
Track 01 – AI for Trust & Security · PS 01: Intelligent Detection of Fraudulent Job & Internship Opportunities

**4. Project Description**
Students and freshers in India lose money to fake jobs mostly after the posting, in WhatsApp/Telegram chats that move from "you're selected" to a "refundable registration fee", often in Hinglish. ScamTrail analyses a job posting, recruiter chat, offer letter, email, SMS or screenshot (in-browser OCR) in English, Hinglish or Hindi. It returns a verdict (likely scam / suspicious / likely legitimate / not enough information), the scam-journey stage, red flags as exact quotes that are verified against the input (unverifiable claims are hidden), a plain-language explanation in the user's language and a safe next step (cybercrime.gov.in / 1930). A message-by-message replay shows the warning appearing before the money request. The engine is our own Qwen3.5-4B LoRA trained with Adaption, combined with a classic TF-IDF classifier for real postings and a rule-based safety floor; public mode stores nothing users paste.

**5. Adaption Platform Workflow**
1) Adaptive Data: 971 real EMSCAD job postings (train split only) turned into schema-conformant training examples guided by the human fraud label (dedup on, rephrase off so quotes stay verbatim, 20% localised to India/Hindi). 2) Invent-a-Dataset: 5 targeted slices driven by the untrained model's development-set weaknesses (Indian postings with subtle scams, chats that stop before the payment, hard legitimate negatives, ambiguous first messages, Hinglish-only). 3) Local quality gates on every row (JSON schema, verbatim-evidence check, label agreement, PII repair, near-duplicate removal against all test items). 4) AutoScientist: SFT LoRA on Qwen3.5-4B, two runs (v1 1,325 rows, v2 2,084 rows), 3 iterations each; Run 2 selected on development data. Credits: 123 for data, training free with the event voucher.

**6. Dataset / Data Source**
Training: 2,000 unique rows = 964 derived from real EMSCAD postings (Employment Scam Aegean Dataset, University of the Aegean; HF mirror CC0) via Adaption Adaptive Data + 1,036 generated with Adaption Invent-a-Dataset; languages en 1,584 / Hinglish 332 / Hindi 84. Evaluation (frozen and hashed before any training data existed, never uploaded to Adaption): 3,041 real EMSCAD postings (grouped by near-duplicate/company to prevent leakage; 291-posting subset for the LLMs), 72 team-written synthetic messages (English, Hinglish, Hindi, an unseen task-scam family, Indian postings) and a third-party code-mixed set (MIT, 159). Details: SUBMISSION.md, intel/data/SOURCES.csv.

**7. Source Code Repository**
https://github.com/anmxlarxra1/ScamTrail-AI

**8. Working Demo**
https://anmxlarxra1--scamtrail-ai-web.us-east.modal.run
(Runs the trained Qwen3.5-4B LoRA on a free Modal cloud CPU, independent of our laptops: the first request after 2 idle minutes wakes it in about 10-15 s; each analysis takes about 25-50 s. Fallback: https://boracic-jocelynn-netherward.ngrok-free.dev, only while our Mac is on.)

**9. Demo Video**
YOUTUBE_URL_PENDING (repo copy: https://github.com/anmxlarxra1/ScamTrail-AI/blob/main/docs/demo/scamtrail_demo_final.mp4)

**10. Model / Training Evidence**
Model: https://huggingface.co/anmol-arora/ScamTrail-AI-LoRA (Run 2 LoRA, AutoScientist run 7d7cdba0). Results (frozen tests, scored once; https://github.com/anmxlarxra1/ScamTrail-AI/blob/main/intel/results/RESULTS.md):
- Trained model alone vs the same model untrained, 291 real postings: F1 0.40 vs 0.19 (recall 0.26 vs 0.11); Hinglish false alarms 10% → 0%; third-party false alarms 32% → 14%; quoted evidence verified 96% → 98.5%.
- Deployed hybrid (trained model OR classic classifier), 291 real postings: F1 0.83 [95% CI 0.75–0.90] at 1.8% false positives; classic classifier alone 0.81; original app 0.76 at 9%.
- Synthetic chats: warning before the money request in 83% (original app 21%). Synthetic sets are small; limitations are documented.

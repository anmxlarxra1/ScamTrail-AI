# Competition presentation guide (≈8–10 minutes)

## 1. Problem statement (1 min)
*Track 01 – AI for Trust & Security, PS 01.* Students and freshers are targeted by fake jobs and internships: registration fees, refundable deposits, paid "training", Telegram task scams, and fake offer letters that harvest Aadhaar, PAN and bank details. Victims lose money and their identity, and most can't tell a scam from a real offer **before** applying.

## 2. Proposed solution (1 min)
**ScamShield AI**: paste a posting (or fill structured fields, or upload a CSV) and get an explainable 0–100 risk score in seconds, with every warning sign quoted from the text and explained in simple English, plus what to do next.

## 3. Architecture (1 min)
React + Tailwind dashboard → FastAPI → Analyzer = **ML model** + **rule engine** + **hybrid scorer** → SQLite. Show the diagram in `docs/ARCHITECTURE.md`. Mention the privacy layer (redaction before storage).

## 4. AI/ML methodology (1.5 min)
* NLP pipeline: cleaning, HTML stripping, token normalisation (URL/email/phone/money), TF-IDF unigrams + bigrams.
* Class-balanced Logistic Regression; C chosen by 5-fold CV **on training data only**; TF-IDF inside a Pipeline (no leakage); duplicates removed before splitting.
* Explainability: per-word contributions for each prediction.
* Why LogReg and not a transformer: fast, CPU-only, fully explainable, strong baseline on this dataset.

## 5. Dataset (0.5 min)
EMSCAD, 17,880 real postings (866 fraudulent). Be upfront: 2012–2014, mostly non-Indian. That's why we added India-specific rules. The 37 demo examples are synthetic and never used for metrics.

## 6. Results (1 min)
Held-out test set (3,492): **F1 0.867, precision 0.921, recall 0.819, ROC-AUC 0.989, PR-AUC 0.928** (TN 3309, FP 12, FN 31, TP 140). Explain why accuracy (98.8%) is misleading with 95% genuine data.

## 7. Risk scoring (1 min)
`score = 100 × [1 − (1 − 0.5·p) × Π(1 − w_c)]`. Noisy-OR, one weight per category so there's no double-counting, and positive signals never lower the score. Model confidence, heuristic risk and verified evidence are reported separately.

## 8. Live demo script (2.5 min)
1. **Dashboard** → *Load demo data* → charts fill from the database.
2. **Analyzer → Quick Scan →** paste:
   > Urgent hiring! Data entry work from home. Earn ₹45,000/month. Pay ₹999 registration fee to secure your internship. Share OTP to verify. WhatsApp only.

   Show the gauge, the indicators with matched text, the score breakdown, and the PDF.
3. **Demo examples → G01** (genuine) → LOW, no indicators, and the "not a guarantee" wording.
4. Point out the honest case: the model alone says *genuine* for a short Indian scam, but the rules catch it, which is why it's hybrid.
5. **History** → search, filter HIGH, export CSV. **Analytics**. **Assistant**: "Should I share my Aadhaar details?" (labelled local mode).
6. **About** → live metrics and confusion matrix.

## 9. Key features (recap slide)
Quick/Detailed/Bulk scans · 20 India-specific rules · real ML model · explainable report · PDF/CSV · history & analytics · safety assistant · privacy redaction · dark/light, mobile.

## 10. Future scope
* Collect and label Indian postings (Internshala/Naukri/Telegram reports, cybercrime data) and retrain; try multilingual transformers (IndicBERT/MuRIL) for Hindi and Hinglish.
* External verification: MCA/GST company lookup, domain-age (WHOIS), UPI-ID and phone reputation, known-scam databases.
* Browser extension and WhatsApp bot to check postings where people see them.
* Use user feedback for active learning; probability calibration; multi-user accounts with auth.
* Screenshot/OCR input for offer letters and images.

## Anticipated judge questions
* *Is the AI real?* Yes. Show `train_model.py`, `metrics.json` and `evaluate_model.py` re-computing the same numbers.
* *Why not just rules?* Rules miss unseen phrasing; the model generalises word patterns. Each covers the other's blind spots.
* *False positives?* Contextual signals (Gmail, WhatsApp) are low weight and can't reach HIGH alone; we show uncertainty and never claim proof.
* *Privacy?* Identity numbers are redacted before storage, recruiter contacts masked, no data leaves the machine unless an LLM key is configured.

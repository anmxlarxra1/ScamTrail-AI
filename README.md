# ScamShield AI – Intelligent Job & Internship Fraud Detection System

## For judges: ScamTrail (AI BuildFest 2026 · Track 01 · PS 01)

Public repository: https://github.com/anmxlarxra1/ScamTrail-AI

### Team & Contributors: chitkaraguysss

| Member | Role | GitHub |
|---|---|---|
| Bhanvi Gandhi | Team Leader | – |
| Anmol Arora | Team Member | [@anmxlarxra1](https://github.com/anmxlarxra1) |
| Jaskirat Singh | Team Member | – |

Individual contribution details will be added by the team. The original **ScamShield AI** application (React/FastAPI app, TF-IDF + Logistic Regression model, 20-rule engine, history/PDF/CSV, dashboard) is preserved in the first commit and acknowledged as the base of this project; ScamTrail (the Adaption-trained model, evaluation, and the early-warning UI) was built on top of it during the hackathon. Commit authorship reflects who committed the code, not the full division of work.


**ScamTrail** catches fake jobs and internships *before the fee request*: paste a posting, a recruiter's WhatsApp chat or a screenshot (English, Hinglish, Hindi) and get a verdict, the scam-journey stage, red flags quoted word for word, and a safe next step. Built on this ScamShield app with our own Qwen3.5-4B LoRA trained with **Adaption** (Adaptive Data + Invent-a-Dataset + AutoScientist).

| Look at | Where |
|---|---|
| **Live demo (cloud, always available)** | https://anmxlarxra1--scamtrail-ai-web.us-east.modal.run (Modal free CPU: wakes in about 10-15 s after idle, then about 25-50 s per analysis) |
| Fallback demo (team's MacBook via ngrok, only while it is on) | https://boracic-jocelynn-netherward.ngrok-free.dev |
| Trained model (Adaption AutoScientist LoRA) | https://huggingface.co/anmol-arora/ScamTrail-AI-LoRA |
| 2:04 narrated demo video (live model, captions, team + links) | [docs/demo/scamtrail_demo_final.mp4](docs/demo/scamtrail_demo_final.mp4) (fallback: [scamtrail_demo.mp4](docs/demo/scamtrail_demo.mp4)) · script [docs/demo/DEMO_SCRIPT.md](docs/demo/DEMO_SCRIPT.md) |
| Submission write-up (problem, Adaption use, results, limits) | [SUBMISSION.md](SUBMISSION.md) · Q&A [docs/SUBMISSION_KIT.md](docs/SUBMISSION_KIT.md) |
| Measured results (frozen tests, generated) | [intel/results/RESULTS.md](intel/results/RESULTS.md) |
| Code: model service / UI / training + eval | `backend/app/services/scamtrail.py` · `frontend/src/pages/ScamTrail.jsx` · `intel/` |

**Honest headline (frozen tests):** on 291 real held-out postings (EMSCAD, grouped split) ScamTrail scores **F1 0.83 at 2% false positives**; its classic ML component alone scores 0.81 and the original app 0.76 (9% false positives). Adaption training raised the LLM's own real-posting F1 from 0.19 to 0.40 and cut Hinglish false alarms from 10% to 0%; on synthetic multilingual chats it warns before the money request in 83% of cases (original app 21%). Chat/Hinglish test sets are small and synthetic.

**Run (Apple Silicon, ~3.5 GB free RAM):** `./start.sh` once, set up `intel/` as in [CHECKPOINT.md](CHECKPOINT.md) §4, then `./start_demo.sh` → http://localhost:5173. Other platforms: `intel/scripts/infer_transformers.py` (transformers + peft, untested here).

---


> **Track 01 – AI for Trust & Security · PS 01: Intelligent Detection of Fraudulent Job & Internship Opportunities**
>
> *"Don't Let Fake Opportunities Steal Your Future."*

ScamShield AI analyses job and internship postings and estimates how likely they are to be fraudulent. It combines:

1. **A real NLP classifier.** TF-IDF + Logistic Regression, trained and evaluated on the public **EMSCAD** dataset (17,880 real labelled postings).
2. **A configurable India-specific rule engine.** 20 rules for registration fees, deposits, OTP/Aadhaar/PAN requests, personal UPI payments, task scams, fake certificates and more.
3. **A transparent hybrid score (0–100)** with plain-English explanations, the exact suspicious phrases, and recommendations.

Stack: React 18 + Vite + Tailwind + Recharts · FastAPI + Pydantic + SQLAlchemy · scikit-learn · SQLite.

---

## 1. Quick start (Windows)

**Prerequisites:** [Python 3.11+](https://www.python.org/downloads/) (tick *"Add python.exe to PATH"*) and [Node.js LTS](https://nodejs.org/).

1. Extract `ScamShield-AI-Complete-Project.zip`.
2. Double-click **`start.bat`**.

`start.bat` checks Python and Node, creates `backend\.venv`, installs dependencies (only the first time, or when requirements change), initialises the database, checks the trained model, starts both servers in their own windows and opens your browser.

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |

**First thing to try:** open the Dashboard and click **Load demo data** (Demo Mode). Or go to **Job Analyzer → Demo examples** and click any example.

Linux/macOS: `chmod +x start.sh && ./start.sh`

---

## 2. Manual setup (any OS)

### Backend
```bat
cd backend
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python init_db.py                 # create tables (add --demo to load 37 synthetic examples)
uvicorn app.main:app --reload --port 8000
```

### Frontend (second terminal)
```bat
cd frontend
npm install
npm run dev                       # http://localhost:5173
```
The API address is configurable in `frontend/.env` (`VITE_API_URL=http://localhost:8000`).

### Model (already trained and included)
`backend/trained_models/fraud_model.joblib` and `metrics.json` ship with the project. To reproduce them:
```bat
cd backend
python download_dataset.py        # fetches fake_job_postings.csv (~50 MB) into data/raw/
python train_model.py             # ~2-4 min; writes trained_models/
python evaluate_model.py          # re-evaluates on the identical held-out test split
python predict.py "Pay Rs 999 registration fee to confirm your seat"
```
If the download fails, get `fake_job_postings.csv` from Kaggle ([Real or Fake Job Posting Prediction](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction)) and place it in `backend/data/raw/`.
`python train_model.py --demo` trains on the small **synthetic** set; that model is flagged `is_synthetic` everywhere and is not a validated model.

### Tests
```bat
cd backend && python -m pytest          # 44 tests: API, DB, ML, rules, CSV upload, boundaries
cd frontend && npm test                 # 15 tests: validation, risk boundaries, gauge
```

---

## 3. Model performance (real, held-out test set)

Trained on EMSCAD after cleaning (17,460 unique postings, 855 fraudulent; 420 duplicates removed). Stratified 80/20 split, seed 42; TF-IDF fitted on training data only; C chosen by 5-fold CV on the training set.

| Metric (fraud = positive class) | Test set (3,492 postings) |
|---|---|
| Accuracy | 0.9877 |
| Precision | 0.9211 |
| Recall | 0.8187 |
| F1-score | 0.8669 |
| ROC-AUC | 0.9894 |
| PR-AUC | 0.9280 |
| Confusion matrix | TN 3309 · FP 12 · FN 31 · TP 140 |

These figures are produced by `train_model.py` / `evaluate_model.py` and stored in `backend/trained_models/metrics.json`. Accuracy is inflated by class imbalance (95% genuine), so precision, recall, F1 and PR-AUC are the meaningful numbers.

**Honest limitations:** EMSCAD contains 2012–2014 postings, mostly from outside India. The model has **not** been validated on Indian postings, and on short Indian-style scam texts it often gives low probabilities. That gap is exactly why the rule engine exists. The 37 demo examples are synthetic, so results on them are a sanity check, not evidence of accuracy. See `docs/ML_MODEL.md`.

---

## 4. Features

| Page | What it does |
|---|---|
| Landing | Hero, how it works, features, AI explanation; stats only from real metrics and DB |
| Dashboard | Totals per risk level, risk distribution, weekly activity, top indicators, recent analyses (all from DB) |
| Job Analyzer | **Quick Scan** (paste posting), **Detailed Scan** (15 structured fields), **Bulk CSV** (drag and drop), demo examples, validation |
| Results | Circular risk gauge, model probability vs heuristic score vs evidence, every indicator with matched text, explanation and action, salary/recruiter/application warnings, credibility signals, ML word contributions, score breakdown, PDF, copy, feedback |
| History | Search, risk filter, sort, pagination, open, delete, CSV export, PDF per report |
| Analytics | Risk distribution, daily trends, high vs low trend, indicator frequency, company-wise, score histogram, categories |
| AI Assistant | Uses Anthropic/OpenAI **only if an API key is set in `.env`**; otherwise a local rule-based knowledge base, clearly labelled |
| About & Method | Methodology, live model metrics and confusion matrix, scoring formula, all 20 rules, limitations, privacy |

Plus dark/light mode, responsive mobile layout, toasts, skeleton loaders, empty states and error states.

---

## 5. Risk scoring

```
score = 100 × [ 1 − (1 − a·p_ml) × Π_c (1 − w_c) ]
```
`p_ml` is the model probability; `a` = 0.5 (ML weight); `w_c` is the weight of the strongest rule in category *c*. Rules in the same category (e.g. registration fee and security deposit, both *payment*) count once, so there is no double-counting. LOW 0–29 · MEDIUM 30–59 · HIGH 60–100. Details: `docs/RISK_SCORING.md`. Weights: `backend/app/config/scoring_config.json`, `fraud_rules.json`.

---

## 6. Database

SQLite file `backend/scamshield.db`, created automatically. Tables: `users`, `job_analyses`, `fraud_indicators`, `analysis_reports`, `model_metrics`, `feedback` (foreign keys with cascade delete, timestamps).

* `database/schema.sql`: full DDL (generated from the ORM models)
* `database/seed_data.sql`: a few synthetic rows for inspecting the schema
* `database/inspect_queries.sql`: useful read-only queries
* Inspect with [DB Browser for SQLite](https://sqlitebrowser.org/) → open `backend/scamshield.db`
* PostgreSQL/MySQL: set `DATABASE_URL` in `.env` (and install the driver). All access goes through the SQLAlchemy ORM.

---

## 7. Security & privacy
* Aadhaar, PAN, card, bank-account, IFSC and OTP numbers are redacted **before** storage. Recruiter email and phone are stored masked.
* ORM-parameterised queries only; no SQL endpoint for users.
* Pydantic validation, input length limits, request-size middleware, CSV type/size/row limits, CSV formula-injection protection on export.
* No hard-coded keys: configuration lives in `.env` (see `.env.example`).
* CORS restricted to the frontend origin.

---

## 8. API (summary). Full reference: `docs/API.md` or `/docs`

`POST /api/analyze` · `POST /api/analyze/bulk` · `GET /api/history` · `GET /api/history/{id}` · `DELETE /api/history/{id}` · `GET /api/history/{id}/pdf` · `GET /api/history/export/csv` · `GET /api/dashboard/stats` · `GET /api/analytics` · `GET /api/model/metrics` · `GET /api/rules` · `GET /api/health` · `POST /api/feedback` · `GET /api/demo/examples` · `POST /api/demo/load` · `POST /api/assistant/chat` · `GET /api/assistant/status`

---

## 9. Troubleshooting
| Problem | Fix |
|---|---|
| "Cannot reach the ScamShield backend" | Check the *ScamShield Backend* window for errors; make sure port 8000 is free |
| Port 5173/8000 already in use | Close the other program, or change the port (`vite.config.js` / uvicorn `--port`, and `VITE_API_URL`) |
| Model warning about scikit-learn version | `cd backend && .venv\Scripts\python train_model.py` (needs the dataset) |
| `python` opens the Microsoft Store | Install Python from python.org and tick *Add to PATH*, or disable the App Execution Alias |
| Start over with an empty database | `cd backend && .venv\Scripts\python init_db.py --reset` |

`start.bat` was written for Windows 10/11 but could not be executed in the Linux build environment. Every step it runs (venv, pip, npm, init_db, uvicorn, vite) was tested individually. If a step fails, use the manual commands above.

---

## 10. Documentation
* `docs/PRESENTATION_GUIDE.md`: competition pitch structure and demo script
* `docs/ARCHITECTURE.md` · `docs/ML_MODEL.md` · `docs/RISK_SCORING.md` · `docs/API.md` · `docs/TEST_REPORT.md`
* `PROJECT_STRUCTURE.md`: file-by-file map

**Disclaimer:** ScamShield AI gives automated risk estimates. It does not verify companies or recruiters and cannot guarantee that a posting is genuine or fraudulent. If you have lost money, call **1930** or report at **cybercrime.gov.in**.

Dataset credit: EMSCAD, Laboratory of Information & Communication Systems Security, University of the Aegean (Vidros et al., 2017), distributed on Kaggle under CC0.

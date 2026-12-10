# CODE AUDIT: existing ScamShield AI

Audited 2026-12-10 against the source code, not the README. No source files were modified.

## 1. What was run

| Check | Result |
|---|---|
| `start.sh` (installs the Python venv and npm packages, starts both servers) | Works. Port 8000 was taken by an unrelated app, so the backend ran on **8001** (`VITE_API_URL` env override, no file changes) |
| Backend `pytest` | **44 passed** |
| Frontend `vitest` | **15 passed** |
| `GET /api/health` | DB connected, model loaded, 20 rules |
| Probe 1: **Hinglish scam** (₹1,500 joining fee + Aadhaar photo + deadline) | **18 / LOW**, p_ml = 0.06. Only R14 fired. **Missed** |
| Probe 2: **English task-scam chat** (move to Telegram, "top up 2000 to unlock tasks") | **51 / MEDIUM**, p_ml = 0.09. Fee **not** detected |
| Probe 3: legitimate offer (3 interview rounds, "no fee") | 19 / LOW. Correct |
| Earlier probe: English post with a registration fee + Aadhaar + OTP | 97 / HIGH. Correct |

⚠️ **Disclosure:** when you first asked to "run this project", the app loaded `trained_models/fraud_model.joblib` (a pickle, so loading it can execute code). It shipped with the project and its metadata shows it was trained on 2026-12-10. For the benchmark we will **retrain it from source** (`train_model.py`, after reviewing `download_dataset.py`) instead of trusting the shipped file.

## 2. Findings

**ML pipeline** (`backend/app/ml/`)
- Clean, leak-aware sklearn Pipeline: TF-IDF 1–2 grams + LR (balanced), exact-duplicate removal, stratified 80/20 split, CV grid search on C. Test results: **F1 0.867, precision 0.921, recall 0.819, PR-AUC 0.928** (3,492 rows, 171 fraud).
- Weakness 1: the split is **random, not grouped by company or near-duplicate template**. EMSCAD has many templated fraud posts, so the F1 is probably inflated. We will re-measure with a grouped split.
- Weakness 2: English posting text only (`normalize_text` strips everything except `[a-z0-9]`, so **Devanagari text becomes an empty string**). There is no notion of a conversation.

**Rule engine** (`services/rules_engine.py`, `config/fraud_rules.json`)
- 20 rules covering fees, deposits, OTP/Aadhaar, UPI, task scams and certificates. Includes negation handling and is configurable. Good English coverage.
- **Zero Hindi or Hinglish patterns and zero Devanagari characters**, which is why probe 1 failed. It also misses fee euphemisms such as "top up" and "unlock".

**Scoring** (`services/scoring.py`): a transparent noisy-OR over ML + rule categories that cannot be gamed by adding positive signals. Well documented. Its probabilities are not calibrated, and the code says so.

**API** (FastAPI): well-structured routers, Pydantic schemas, body-size limit, sanitised error handler, CORS restricted to the dev origins.

**Database** (SQLite / SQLAlchemy): text is redacted before it is stored (`core/privacy.py`: Aadhaar, PAN, card, IFSC, OTP, account numbers) and recruiter contact details are masked. Good.

**Auth / security:** **no authentication** on any endpoint, including `DELETE /api/history/{id}`, the CSV export and the history list. Acceptable for a local demo, **not for a public URL**. The optional LLM assistant sends user text to Anthropic or OpenAI when a key is set; it is off by default and labelled in the UI.

**Frontend** (React + Vite + Tailwind): complete pages (Analyzer, Results, History, Dashboard, Analytics, Assistant). The results page renders indicators and phrases, so it can be extended rather than rebuilt.

**Deployment:** local scripts only (`start.sh` / `start.bat`). No container. That is fine for a demo run on a laptop.

## 3. Classification

| Verdict | Component |
|---|---|
| **KEEP** | FastAPI app structure, schemas, DB + redaction, the rule engine as a baseline, the React app shell and pages, PDF/CSV export, tests, `start.sh` |
| **IMPROVE** | Baseline training: add a **grouped split** and retrain from source (benchmark A). `normalize_text`: keep Devanagari, or note the limitation in results. Results page: add a conversation view |
| **REPLACE** | Nothing needs a full replacement |
| **REMOVE (from the demo)** | Dashboard/Analytics demo-data emphasis and the rule-based "Assistant" page. Hide them from the pitch rather than delete them |
| **ADD** | (1) Conversation input + the `POST /api/analyze/conversation` endpoint; (2) a client for the Adaption-trained model (local OpenAI-compatible server); (3) grounding validator; (4) stage timeline + evidence highlighting UI; (5) eval harness + test sets (outside the app, in `intel/`) |

**Recommendation: reuse, don't rebuild.** Everything new lives in a separate `intel/` directory plus one new backend service, one new route and one new UI component. The teammate's code paths stay unchanged.

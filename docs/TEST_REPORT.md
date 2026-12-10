# Test & verification report

Build environment: Linux, Python 3.13, Node 22, scikit-learn 1.7.2. Date: 10 Dec 2026.

## Automated tests
| Suite | Result |
|---|---|
| Backend `pytest` (backend/tests) | **44 passed, 0 failed, 0 skipped** |
| Backend tests in a fresh virtualenv from `requirements.txt` only | **44 passed** |
| Frontend `vitest` | **15 passed** |
| Frontend production build (`vite build`) | Success |

Covered by required area: genuine prediction (`test_genuine_job_prediction`), fraudulent prediction, registration-fee detection (incl. negation and the fee field), unrealistic and entry-level salary, sensitive information requests (OTP, Aadhaar/PAN, passport), missing fields, invalid input (short text, missing title, bad email, oversize, bad scan type), API health, database storage and redaction, recruiter masking, history retrieval/search/filter/sort/pagination, delete + 404s, CSV upload (valid, invalid rows, wrong extension, missing text column, empty), CSV and PDF export, risk classification boundaries (0/29/30/59/60/100), scoring (no double-counting, cap, ML bound), dashboard/analytics equal DB counts, feedback, model metrics, demo mode, local assistant, dataset cleaning and reproducible training.

## Model training & evaluation
* `train_model.py` on EMSCAD: run twice, with **identical** metrics both times (seed 42).
* `evaluate_model.py` re-derived the same held-out split and reproduced the metrics exactly: accuracy 0.9877, precision 0.9211, recall 0.8187, F1 0.8669, ROC-AUC 0.9894, PR-AUC 0.9280.

## Manual / end-to-end checks (Playwright headless Chromium against running servers)
* Landing, Dashboard, Analyzer, Results, History, Analytics, Assistant and About render with **no console errors**.
* Demo example → *Analyze posting* → redirected to `/results/{id}` with a correct gauge (HIGH, 90).
* Detailed-scan client validation shows field errors.
* History search ("Nimbus") returns only matching rows.
* Assistant answers a suggested question (local mode, labelled).
* Light mode and 390 px mobile layout checked visually.
* PDF opened and checked visually; CSV export opened.
* Fonts are bundled locally (@fontsource), so the UI works offline.

## Synthetic demo sanity check (NOT validation)
All 35 labelled synthetic examples fall in the expected band (fraudulent ones MEDIUM/HIGH, genuine ones LOW) for detailed scans; quick scans of the genuine examples score 16–26 (LOW). The two UNVERIFIED examples score MEDIUM (51) and HIGH (63). These examples were written by the developers while tuning rule thresholds, so this demonstrates behaviour, not accuracy.

## Known limitations / not verified
* `start.bat` could not be executed (no Windows in the build environment). Each step it performs was run individually; manual commands are in the README.
* The optional LLM assistant path (Anthropic/OpenAI) was not exercised because no API key was available; the fallback to the local assistant on failure is implemented.
* The ML model has not been validated on Indian job postings (see `ML_MODEL.md`).

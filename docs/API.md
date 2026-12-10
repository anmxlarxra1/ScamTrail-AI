# ScamShield AI – REST API

Base URL `http://localhost:8000`. Interactive Swagger UI at **`/docs`**, ReDoc at `/redoc`, OpenAPI JSON at `/openapi.json`.
Errors return `{"detail": "<message>"}`; validation errors (422) also return `errors: [{field, message}]`.

| Method | Path | Description | Success |
|---|---|---|---|
| POST | `/api/analyze` | Analyse one posting (quick or detailed) and store it | 201 |
| POST | `/api/analyze/bulk` | Multipart CSV upload (`file`), ≤5 MB, ≤500 rows | 200 |
| GET | `/api/history` | `search`, `risk_level` (LOW/MEDIUM/HIGH), `sort` (desc/asc/risk_desc/risk_asc), `page`, `page_size` | 200 |
| GET | `/api/history/{id}` | Full stored report + masked/redacted input | 200 / 404 |
| DELETE | `/api/history/{id}` | Delete analysis (indicators, report and feedback cascade) | 204 / 404 |
| GET | `/api/history/{id}/pdf` | PDF report download | 200 |
| GET | `/api/history/export/csv` | CSV export (accepts `search`, `risk_level`) | 200 |
| GET | `/api/dashboard/stats` | Totals, distribution, 7-day activity, top indicators, recent | 200 |
| GET | `/api/analytics?days=30` | Chart datasets (7–365 days) | 200 |
| GET | `/api/model/metrics` | metrics.json + model_metrics history | 200 |
| GET | `/api/rules` | Configured rules and scoring config | 200 |
| GET | `/api/health` | DB, model, rules, assistant status | 200 |
| POST | `/api/feedback` | `{analysis_id, user_label: FRAUDULENT/GENUINE/UNSURE, is_helpful, comment}` | 201 |
| GET | `/api/feedback/summary` | Counts per label | 200 |
| GET | `/api/demo/examples` | 37 synthetic examples | 200 |
| POST | `/api/demo/load` | Demo Mode: analyse and store all examples (scan_type `demo`) | 200 |
| GET | `/api/assistant/status` | `local` or `llm` mode | 200 |
| POST | `/api/assistant/chat` | `{message, history}` → `{reply, mode, provider, sources, note}` | 200 |

## POST /api/analyze
Quick scan:
```json
{ "scan_type": "quick", "job_text": "Urgent! Pay ₹999 registration fee to confirm your internship..." }
```
Detailed scan (only `job_title` and `job_text` required):
```json
{
  "scan_type": "detailed",
  "job_title": "Data Entry Executive", "company_name": "", "company_website": "",
  "recruiter_name": "", "recruiter_email": "hr.jobs@gmail.com", "recruiter_phone": "",
  "job_text": "Earn ₹45,000/month ...", "salary_offered": "₹45,000 per month",
  "job_location": "Remote", "employment_type": "Part-time", "experience_required": "No experience",
  "application_fee": "₹999", "interview_process": "No interview",
  "application_url": "https://bit.ly/x", "additional_requirements": "", "save": true
}
```
Response (abridged):
```json
{
  "id": 12, "job_title": "Data Entry Executive", "company_name": "",
  "risk_score": 98, "risk_level": "HIGH",
  "ml_probability": 0.94, "prediction": "FRAUDULENT", "model_version": "tfidf-lr-emscad-202612100724",
  "detected_indicators": [{"rule_id": "R01", "rule_name": "Registration / application fee requested",
     "category": "payment", "severity": "CRITICAL", "risk_weight": 0.6,
     "matched_text": "Pay ₹999 registration fee to secure your internship slot.",
     "explanation": "Legitimate employers generally do not ask...", "recommended_action": "Do not pay..."}],
  "suspicious_phrases": ["..."], "explanation": ["..."], "recommendations": ["..."],
  "recruiter_warnings": [], "salary_warnings": [], "application_warnings": [], "company_credibility": [],
  "score_breakdown": {"formula": "...", "ml_weight": 0.5, "ml_component": 47.0,
     "category_components": {"payment": 60.0}, "combined_score": 97.9},
  "ml_fraud_terms": [{"term": "data entry", "contribution": 0.41}],
  "evidence_note": "...", "disclaimer": "..."
}
```
Limits: `job_text` ≤ 20,000 characters; request body ≤ ~5 MB.

## Bulk CSV format
Required: one text column named `job_description`, `description`, `job_text`, `text`, `posting` or `content`.
Optional columns: `job_title`, `company_name`, `company_website`, `recruiter_email`, `recruiter_phone`, `salary_offered`, `job_location`, `employment_type`, `experience_required`, `application_fee`, `interview_process`, `application_url`, `additional_requirements`. Sample: `backend/data/demo/demo_bulk_upload.csv`.

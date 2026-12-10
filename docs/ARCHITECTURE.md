# Architecture

```mermaid
flowchart LR
  U[User browser] -->|React SPA :5173| FE[Frontend<br/>React + Vite + Tailwind + Recharts]
  FE -->|REST JSON / multipart| API[FastAPI :8000]
  subgraph Backend
    API --> V[Pydantic validation<br/>size limits]
    V --> AN[Analyzer service]
    AN --> ML[ML model<br/>TF-IDF + LogReg<br/>joblib]
    AN --> RE[Rule engine<br/>20 JSON rules]
    AN --> SC[Hybrid scorer<br/>noisy-OR]
    AN --> PR[Privacy<br/>redact + mask]
    PR --> DB[(SQLite via SQLAlchemy)]
    API --> PDF[ReportLab PDF]
    API --> AS[Assistant<br/>local KB or LLM]
  end
  T[train_model.py] -->|EMSCAD CSV| ML
```

## Request flow (POST /api/analyze)
1. Pydantic validates fields (lengths, email/URL/phone formats, required fields per scan type).
2. `analyzer.run_analysis` builds the ML document and the rule text.
3. `FraudModel.predict` returns the probability and per-term contributions.
4. `RulesEngine.evaluate` runs regex rules (with negation handling) and custom checks: application-fee field, salary parsing, personal email, URL analysis, vague company, interview field.
5. `scoring.compute_score` combines both; explanations and recommendations are generated.
6. `crud.create_analysis` redacts identity numbers, masks recruiter contacts, and stores the analysis, its indicators and the JSON report in one transaction.

## Backend layout
* `app/core`: settings (.env), logging, privacy helpers
* `app/database`: engine/session, ORM models, CRUD and analytics queries
* `app/ml`: preprocessing, training, evaluation, prediction
* `app/services`: rule engine, salary parser, scoring, analyzer, assistant, PDF
* `app/api`: routers (analysis, history, platform)
* `app/config`: `fraud_rules.json`, `scoring_config.json`

## Database (ER)
```mermaid
erDiagram
  users ||--o{ job_analyses : runs
  job_analyses ||--o{ fraud_indicators : has
  job_analyses ||--|| analysis_reports : has
  job_analyses ||--o{ feedback : receives
  model_metrics
```
`model_metrics` is filled from `metrics.json` at start-up (one row per model version).

## Design decisions
* **SQLite + ORM:** zero setup for judges; PostgreSQL only needs a different `DATABASE_URL`.
* **Single local user:** no login is needed for a local tool; the `users` table and FK are in place for multi-user auth later.
* **Backend PDF (ReportLab):** identical, testable reports; recruiter data appears only masked.
* **Rules in JSON:** non-programmers can tune weights or disable a rule without touching code.

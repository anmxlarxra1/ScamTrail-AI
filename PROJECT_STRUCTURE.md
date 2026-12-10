# Project structure

```
ScamShield-AI/
├── start.bat                     # Windows one-click setup + launch
├── start.sh                      # Linux/macOS equivalent
├── .env.example                  # configuration template (copy to .env)
├── .gitignore
├── README.md                     # installation, usage, metrics, troubleshooting
├── PROJECT_STRUCTURE.md          # this file
│
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app: CORS, size limit, error handlers, routers
│   │   ├── api/
│   │   │   ├── routes_analysis.py    # POST /api/analyze, /api/analyze/bulk
│   │   │   ├── routes_history.py     # history list/detail/delete, CSV export, PDF
│   │   │   └── routes_misc.py        # health, dashboard, analytics, model metrics, rules,
│   │   │                             # feedback, demo, assistant
│   │   ├── core/
│   │   │   ├── config.py             # settings from .env (pydantic-settings)
│   │   │   ├── logging_config.py
│   │   │   └── privacy.py            # Aadhaar/PAN/OTP/card redaction, email/phone masking
│   │   ├── database/
│   │   │   ├── database.py           # engine, session, init_db()
│   │   │   ├── models.py             # 6 ORM tables
│   │   │   └── crud.py               # CRUD + dashboard/analytics queries
│   │   ├── ml/
│   │   │   ├── preprocessing.py      # CSV loading, cleaning, dedup, text normalisation
│   │   │   ├── train.py              # Pipeline(TF-IDF, LogisticRegression), CV, save
│   │   │   ├── evaluation.py         # accuracy, precision, recall, F1, CM, ROC/PR-AUC
│   │   │   └── predict.py            # model loading + per-term explanations
│   │   ├── services/
│   │   │   ├── rules_engine.py       # 20 configurable rules + custom checks
│   │   │   ├── salary.py             # salary extraction & normalisation to ₹/month
│   │   │   ├── scoring.py            # hybrid noisy-OR score, risk levels
│   │   │   ├── analyzer.py           # orchestration, explanations, recommendations
│   │   │   ├── assistant.py          # local knowledge base / optional LLM
│   │   │   └── report_pdf.py         # ReportLab PDF report
│   │   ├── schemas/analysis.py       # Pydantic request/response models
│   │   └── config/
│   │       ├── fraud_rules.json      # rule definitions (editable)
│   │       └── scoring_config.json   # ML weight, risk bands, salary thresholds
│   ├── data/
│   │   ├── demo/demo_examples.json           # 37 SYNTHETIC labelled examples
│   │   ├── demo/demo_bulk_upload.csv         # sample bulk-upload file (synthetic)
│   │   ├── demo/demo_training_synthetic.csv  # for `train_model.py --demo` only
│   │   └── raw/                              # EMSCAD CSV goes here (download_dataset.py)
│   ├── trained_models/
│   │   ├── fraud_model.joblib    # trained pipeline (EMSCAD)
│   │   ├── metrics.json          # training/test metrics
│   │   └── evaluation_report.json
│   ├── scripts/generate_demo_files.py
│   ├── tests/                    # pytest: API, DB, ML pipeline, rules, scoring, CSV
│   ├── train_model.py · evaluate_model.py · predict.py · download_dataset.py · init_db.py
│   ├── requirements.txt
│   └── pytest.ini
│
├── frontend/
│   ├── index.html · vite.config.js · tailwind.config.js · postcss.config.js · package.json
│   ├── .env.example              # VITE_API_URL
│   ├── public/shield.svg
│   └── src/
│       ├── main.jsx · App.jsx · index.css
│       ├── components/  Layout.jsx · RiskGauge.jsx · Toast.jsx · ui.jsx
│       ├── pages/       Landing · Dashboard · Analyzer · Results · History · Analytics ·
│       │                Assistant · About · NotFound
│       ├── services/api.js       # API client
│       ├── hooks/       useApi.js · useTheme.js
│       ├── utils/format.js       # risk bands, formatting
│       └── __tests__/            # Vitest tests
│
├── database/
│   ├── schema.sql                # DDL for all 6 tables
│   ├── seed_data.sql             # synthetic rows for schema inspection
│   └── inspect_queries.sql       # owner's read-only queries
│
├── tests/README.md               # where tests live and how to run them
└── docs/
    ├── PRESENTATION_GUIDE.md · ARCHITECTURE.md · ML_MODEL.md
    └── RISK_SCORING.md · API.md · TEST_REPORT.md
```
Backend tests live in `backend/tests` (so imports work without path tweaks) and frontend tests in `frontend/src/__tests__`.

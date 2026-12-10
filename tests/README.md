# Tests

| Suite | Location | Run |
|---|---|---|
| Backend (pytest, 44 tests) | `backend/tests/` | `cd backend && python -m pytest` |
| Frontend (Vitest, 15 tests) | `frontend/src/__tests__/` | `cd frontend && npm test` |

Backend tests use a temporary SQLite database, so your real `scamshield.db` is never touched.
Coverage: genuine/fraudulent prediction, registration fee, unrealistic salary, sensitive information
requests, negation handling, missing fields, invalid input, health, DB storage + redaction, masking,
history search/filter/sort/delete, CSV upload + validation, CSV/PDF export, risk boundaries, scoring
(no double-counting), dashboard/analytics consistency with the DB, feedback, demo mode, assistant,
dataset cleaning and reproducible training. See `docs/TEST_REPORT.md`.

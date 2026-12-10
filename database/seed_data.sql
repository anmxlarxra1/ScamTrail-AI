-- =====================================================================
-- ScamShield AI - Seed data (SYNTHETIC, for inspecting the schema only)
-- Run AFTER schema.sql:  sqlite3 backend/scamshield.db < database/seed_data.sql
-- For realistic demo data use the app's Demo Mode or:  python init_db.py --demo
-- (that runs the real ML model + rules over 37 synthetic postings).
-- =====================================================================
PRAGMA foreign_keys = ON;

INSERT OR IGNORE INTO users (id, username, email, role, created_at)
VALUES (1, 'local_user', NULL, 'analyst', CURRENT_TIMESTAMP);

-- One synthetic high-risk analysis (illustrative values, not produced by the model)
INSERT INTO job_analyses (user_id, scan_type, job_title, company_name, company_website, recruiter_name,
  recruiter_email_masked, recruiter_email_domain, recruiter_phone_masked, salary_offered, job_location,
  employment_type, experience_required, application_fee, application_url, job_text_redacted,
  risk_score, risk_level, ml_probability, prediction, model_version, created_at)
VALUES (1, 'demo', '[SYNTHETIC] Data Entry Executive', '', '', '', 'p******@gmail.com', 'gmail.com', '******3210',
  '₹45,000 per month', 'Remote', 'Part-time', 'No experience', '₹999', 'https://bit.ly/example',
  'SYNTHETIC SEED ROW. Pay ₹999 registration fee to secure your internship. WhatsApp only.',
  95, 'HIGH', 0.90, 'FRAUDULENT', 'seed-example', CURRENT_TIMESTAMP);

INSERT INTO fraud_indicators (analysis_id, rule_id, rule_name, category, severity, risk_weight, matched_text,
  explanation, recommended_action, created_at)
VALUES (last_insert_rowid(), 'R01', 'Registration / application fee requested', 'payment', 'CRITICAL', 0.6,
  'Pay ₹999 registration fee to secure your internship.',
  'Legitimate employers generally do not ask candidates to pay registration fees.',
  'Do not pay.', CURRENT_TIMESTAMP);

INSERT INTO analysis_reports (analysis_id, report_json, summary, created_at)
SELECT id, '{"note": "synthetic seed row"}', 'Synthetic seed row for schema inspection.', CURRENT_TIMESTAMP
FROM job_analyses WHERE model_version = 'seed-example' ORDER BY id DESC LIMIT 1;

INSERT INTO feedback (analysis_id, user_label, is_helpful, comment, created_at)
SELECT id, 'FRAUDULENT', 1, 'Synthetic seed feedback', CURRENT_TIMESTAMP
FROM job_analyses WHERE model_version = 'seed-example' ORDER BY id DESC LIMIT 1;

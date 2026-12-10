-- =====================================================================
-- ScamShield AI - Handy read-only queries for the project owner.
-- Open backend/scamshield.db in "DB Browser for SQLite" (sqlitebrowser.org)
-- or run:  sqlite3 backend/scamshield.db < database/inspect_queries.sql
-- These are for the owner only; the web app never exposes raw SQL.
-- =====================================================================
.headers on
.mode column

-- Tables
SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name;

-- Counts per risk level
SELECT risk_level, COUNT(*) AS n, ROUND(AVG(risk_score), 1) AS avg_score
FROM job_analyses GROUP BY risk_level;

-- 10 most recent analyses
SELECT id, created_at, scan_type, job_title, company_name, risk_score, risk_level, ROUND(ml_probability, 3) AS p_ml
FROM job_analyses ORDER BY created_at DESC LIMIT 10;

-- Most frequent fraud indicators
SELECT rule_id, rule_name, COUNT(*) AS detections
FROM fraud_indicators GROUP BY rule_id, rule_name ORDER BY detections DESC;

-- Indicators for one analysis (change the id)
SELECT rule_id, severity, risk_weight, matched_text FROM fraud_indicators WHERE analysis_id = 1;

-- Model versions and test metrics
SELECT model_version, dataset_name, is_synthetic, accuracy, precision, recall, f1_score, roc_auc, trained_at
FROM model_metrics ORDER BY created_at DESC;

-- Feedback vs model
SELECT f.user_label, a.risk_level, COUNT(*) AS n
FROM feedback f JOIN job_analyses a ON a.id = f.analysis_id GROUP BY f.user_label, a.risk_level;

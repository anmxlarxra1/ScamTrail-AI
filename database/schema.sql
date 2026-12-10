-- =====================================================================
-- ScamShield AI - Database schema (SQLite dialect)
-- Mirrors backend/app/database/models.py (generated from the ORM models).
-- The backend creates these tables automatically on startup (init_db()).
-- To create manually:   sqlite3 backend/scamshield.db < database/schema.sql
-- PostgreSQL/MySQL: point DATABASE_URL at the server and let SQLAlchemy create
-- the tables (types map automatically), or adapt JSON/DATETIME types here.
-- =====================================================================
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS model_metrics (
	id INTEGER NOT NULL, 
	model_version VARCHAR(100) NOT NULL, 
	dataset_name VARCHAR(255) NOT NULL, 
	is_synthetic BOOLEAN NOT NULL, 
	accuracy FLOAT, 
	precision FLOAT, 
	recall FLOAT, 
	f1_score FLOAT, 
	roc_auc FLOAT, 
	metrics_json JSON NOT NULL, 
	trained_at DATETIME, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (model_version)
);

CREATE TABLE IF NOT EXISTS users (
	id INTEGER NOT NULL, 
	username VARCHAR(80) NOT NULL, 
	email VARCHAR(255), 
	role VARCHAR(30) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (username)
);

CREATE TABLE IF NOT EXISTS job_analyses (
	id INTEGER NOT NULL, 
	user_id INTEGER, 
	scan_type VARCHAR(20) NOT NULL, 
	job_title VARCHAR(255) NOT NULL, 
	company_name VARCHAR(255) NOT NULL, 
	company_website VARCHAR(500) NOT NULL, 
	recruiter_name VARCHAR(255) NOT NULL, 
	recruiter_email_masked VARCHAR(255) NOT NULL, 
	recruiter_email_domain VARCHAR(255) NOT NULL, 
	recruiter_phone_masked VARCHAR(50) NOT NULL, 
	salary_offered VARCHAR(255) NOT NULL, 
	job_location VARCHAR(255) NOT NULL, 
	employment_type VARCHAR(50) NOT NULL, 
	experience_required VARCHAR(100) NOT NULL, 
	application_fee VARCHAR(255) NOT NULL, 
	application_url VARCHAR(1000) NOT NULL, 
	job_text_redacted TEXT NOT NULL, 
	risk_score INTEGER NOT NULL, 
	risk_level VARCHAR(10) NOT NULL, 
	ml_probability FLOAT, 
	prediction VARCHAR(20) NOT NULL, 
	model_version VARCHAR(100) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS ix_job_analyses_company_name ON job_analyses (company_name);
CREATE INDEX IF NOT EXISTS ix_job_analyses_created_at ON job_analyses (created_at);
CREATE INDEX IF NOT EXISTS ix_job_analyses_job_title ON job_analyses (job_title);
CREATE INDEX IF NOT EXISTS ix_job_analyses_risk_level ON job_analyses (risk_level);
CREATE INDEX IF NOT EXISTS ix_job_analyses_risk_score ON job_analyses (risk_score);
CREATE INDEX IF NOT EXISTS ix_job_analyses_user_id ON job_analyses (user_id);

CREATE TABLE IF NOT EXISTS analysis_reports (
	id INTEGER NOT NULL, 
	analysis_id INTEGER NOT NULL, 
	report_json JSON NOT NULL, 
	summary TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (analysis_id), 
	FOREIGN KEY(analysis_id) REFERENCES job_analyses (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS feedback (
	id INTEGER NOT NULL, 
	analysis_id INTEGER, 
	user_label VARCHAR(20) NOT NULL, 
	is_helpful BOOLEAN, 
	comment TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(analysis_id) REFERENCES job_analyses (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_feedback_analysis_id ON feedback (analysis_id);

CREATE TABLE IF NOT EXISTS fraud_indicators (
	id INTEGER NOT NULL, 
	analysis_id INTEGER NOT NULL, 
	rule_id VARCHAR(20) NOT NULL, 
	rule_name VARCHAR(255) NOT NULL, 
	category VARCHAR(50) NOT NULL, 
	severity VARCHAR(20) NOT NULL, 
	risk_weight FLOAT NOT NULL, 
	matched_text TEXT NOT NULL, 
	explanation TEXT NOT NULL, 
	recommended_action TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(analysis_id) REFERENCES job_analyses (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_fraud_indicators_analysis_id ON fraud_indicators (analysis_id);
CREATE INDEX IF NOT EXISTS ix_fraud_indicators_rule_id ON fraud_indicators (rule_id);

"""ORM models. Mirrors database/schema.sql."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(30), default="analyst", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    analyses: Mapped[list["JobAnalysis"]] = relationship(back_populates="user")


class JobAnalysis(Base):
    __tablename__ = "job_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    scan_type: Mapped[str] = mapped_column(String(20), default="quick", nullable=False)  # quick|detailed|bulk|demo
    job_title: Mapped[str] = mapped_column(String(255), default="", index=True)
    company_name: Mapped[str] = mapped_column(String(255), default="", index=True)
    company_website: Mapped[str] = mapped_column(String(500), default="")
    recruiter_name: Mapped[str] = mapped_column(String(255), default="")
    recruiter_email_masked: Mapped[str] = mapped_column(String(255), default="")
    recruiter_email_domain: Mapped[str] = mapped_column(String(255), default="")
    recruiter_phone_masked: Mapped[str] = mapped_column(String(50), default="")
    salary_offered: Mapped[str] = mapped_column(String(255), default="")
    job_location: Mapped[str] = mapped_column(String(255), default="")
    employment_type: Mapped[str] = mapped_column(String(50), default="")
    experience_required: Mapped[str] = mapped_column(String(100), default="")
    application_fee: Mapped[str] = mapped_column(String(255), default="")
    application_url: Mapped[str] = mapped_column(String(1000), default="")
    job_text_redacted: Mapped[str] = mapped_column(Text, default="")

    risk_score: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    risk_level: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    ml_probability: Mapped[float | None] = mapped_column(Float)
    prediction: Mapped[str] = mapped_column(String(20), nullable=False)
    model_version: Mapped[str] = mapped_column(String(100), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False, index=True)

    user: Mapped[User | None] = relationship(back_populates="analyses")
    indicators: Mapped[list["FraudIndicator"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", passive_deletes=True
    )
    report: Mapped["AnalysisReport | None"] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )
    feedback: Mapped[list["Feedback"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan", passive_deletes=True
    )


class FraudIndicator(Base):
    __tablename__ = "fraud_indicators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("job_analyses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    rule_id: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    rule_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    risk_weight: Mapped[float] = mapped_column(Float, nullable=False)
    matched_text: Mapped[str] = mapped_column(Text, default="")
    explanation: Mapped[str] = mapped_column(Text, default="")
    recommended_action: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    analysis: Mapped[JobAnalysis] = relationship(back_populates="indicators")


class AnalysisReport(Base):
    __tablename__ = "analysis_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("job_analyses.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    report_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    analysis: Mapped[JobAnalysis] = relationship(back_populates="report")


class ModelMetric(Base):
    __tablename__ = "model_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_version: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    dataset_name: Mapped[str] = mapped_column(String(255), default="")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    accuracy: Mapped[float | None] = mapped_column(Float)
    precision: Mapped[float | None] = mapped_column(Float)
    recall: Mapped[float | None] = mapped_column(Float)
    f1_score: Mapped[float | None] = mapped_column(Float)
    roc_auc: Mapped[float | None] = mapped_column(Float)
    metrics_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    trained_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_id: Mapped[int | None] = mapped_column(
        ForeignKey("job_analyses.id", ondelete="CASCADE"), index=True
    )
    user_label: Mapped[str] = mapped_column(String(20), nullable=False)  # FRAUDULENT|GENUINE|UNSURE
    is_helpful: Mapped[bool | None] = mapped_column(Boolean)
    comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    analysis: Mapped[JobAnalysis | None] = relationship(back_populates="feedback")

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.config import get_settings

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
_PHONE_RE = re.compile(r"^[+()\d\s-]{6,20}$")
_URL_RE = re.compile(r"^(https?://)?([\w.-]+\.[A-Za-z]{2,}|\d{1,3}(\.\d{1,3}){3})(:\d+)?(/\S*)?$", re.IGNORECASE)

MAX_TEXT = get_settings().max_text_chars


class AnalyzeRequest(BaseModel):
    """Input for POST /api/analyze.

    * quick scan    -> only `job_text` (the whole pasted advertisement) is required.
    * detailed scan -> `job_title` and `job_text` (job description) are required; the
                       structured recruiter/company fields are optional but improve analysis.
    """

    scan_type: Literal["quick", "detailed"] = "quick"
    job_text: str = Field(default="", max_length=MAX_TEXT, description="Full posting or job description")
    job_title: str = Field(default="", max_length=255)
    company_name: str = Field(default="", max_length=255)
    company_website: str = Field(default="", max_length=500)
    recruiter_name: str = Field(default="", max_length=255)
    recruiter_email: str = Field(default="", max_length=255)
    recruiter_phone: str = Field(default="", max_length=30)
    salary_offered: str = Field(default="", max_length=255)
    job_location: str = Field(default="", max_length=255)
    employment_type: str = Field(default="", max_length=50)
    experience_required: str = Field(default="", max_length=100)
    application_fee: str = Field(default="", max_length=255)
    interview_process: str = Field(default="", max_length=2000)
    application_url: str = Field(default="", max_length=1000)
    additional_requirements: str = Field(default="", max_length=4000)
    save: bool = True

    @field_validator("*", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator("recruiter_email")
    @classmethod
    def _email(cls, v: str) -> str:
        if v and not _EMAIL_RE.match(v):
            raise ValueError("Recruiter email is not a valid email address")
        return v

    @field_validator("recruiter_phone")
    @classmethod
    def _phone(cls, v: str) -> str:
        if v and not _PHONE_RE.match(v):
            raise ValueError("Recruiter phone may only contain digits, spaces, +, -, ( )")
        return v

    @field_validator("company_website", "application_url")
    @classmethod
    def _url(cls, v: str) -> str:
        if v and not _URL_RE.match(v):
            raise ValueError("Not a valid URL (example: https://company.com/careers)")
        return v

    @model_validator(mode="after")
    def _required(self):
        if self.scan_type == "quick":
            if len(self.job_text) < 30:
                raise ValueError("Quick Scan needs the job posting text (at least 30 characters)")
        else:
            if not self.job_title:
                raise ValueError("Detailed Scan requires a job title")
            if len(self.job_text) < 20:
                raise ValueError("Detailed Scan requires a job description (at least 20 characters)")
        return self


class Indicator(BaseModel):
    rule_id: str
    rule_name: str
    category: str
    severity: str
    risk_weight: float
    matched_text: str = ""
    explanation: str = ""
    recommended_action: str = ""


class ScoreBreakdown(BaseModel):
    formula: str
    ml_weight: float
    ml_component: float | None
    category_components: dict[str, float]
    combined_score: float


class AnalysisResult(BaseModel):
    id: int | None = None
    created_at: datetime | None = None
    scan_type: str = "quick"
    job_title: str = ""
    company_name: str = ""
    risk_score: int
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    ml_probability: float | None
    prediction: str
    model_version: str
    model_available: bool
    detected_indicators: list[Indicator]
    suspicious_phrases: list[str]
    explanation: list[str]
    recommendations: list[str]
    recruiter_warnings: list[Indicator] = []
    salary_warnings: list[Indicator] = []
    application_warnings: list[Indicator] = []
    company_credibility: list[dict] = []
    score_breakdown: ScoreBreakdown
    ml_fraud_terms: list[dict] = []
    ml_genuine_terms: list[dict] = []
    evidence_note: str
    disclaimer: str


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scan_type: str
    job_title: str
    company_name: str
    risk_score: int
    risk_level: str
    ml_probability: float | None
    prediction: str
    created_at: datetime
    indicator_count: int = 0


class HistoryPage(BaseModel):
    items: list[HistoryItem]
    total: int
    page: int
    page_size: int


class FeedbackRequest(BaseModel):
    analysis_id: int | None = None
    user_label: Literal["FRAUDULENT", "GENUINE", "UNSURE"]
    is_helpful: bool | None = None
    comment: str = Field(default="", max_length=2000)


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    analysis_id: int | None
    user_label: str
    is_helpful: bool | None
    comment: str
    created_at: datetime


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[dict] = Field(default_factory=list, max_length=20)


class ChatResponse(BaseModel):
    reply: str
    mode: Literal["llm", "local"]
    provider: str
    sources: list[str] = []
    note: str = ""


class BulkResultRow(BaseModel):
    row: int
    id: int | None = None
    job_title: str = ""
    company_name: str = ""
    risk_score: int | None = None
    risk_level: str | None = None
    ml_probability: float | None = None
    indicator_count: int = 0
    error: str | None = None


class BulkResponse(BaseModel):
    filename: str
    total_rows: int
    analyzed: int
    failed: int
    summary: dict[str, int]
    results: list[BulkResultRow]

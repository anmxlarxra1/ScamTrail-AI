"""Database operations. All queries use the SQLAlchemy ORM (parameterised: no SQL injection)."""
from __future__ import annotations

import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.privacy import email_domain, mask_email, mask_phone, redact_sensitive
from app.database.models import (
    AnalysisReport,
    Feedback,
    FraudIndicator,
    JobAnalysis,
    ModelMetric,
    User,
    utcnow,
)

log = logging.getLogger(__name__)
DEFAULT_USERNAME = "local_user"


def ensure_default_user(db: Session) -> User:
    user = db.scalar(select(User).where(User.username == DEFAULT_USERNAME))
    if user is None:
        user = User(username=DEFAULT_USERNAME, role="analyst")
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def sync_model_metrics(db: Session) -> None:
    """Copy trained-model metrics (metrics.json) into the model_metrics table."""
    from app.ml.predict import get_model

    metrics = get_model().metrics()
    if not metrics:
        return
    version = metrics.get("model_version")
    if not version or db.scalar(select(ModelMetric).where(ModelMetric.model_version == version)):
        return
    tm = metrics.get("test_metrics", {})
    trained_at = None
    try:
        trained_at = datetime.fromisoformat(metrics["trained_at"]).replace(tzinfo=None)
    except (KeyError, ValueError):
        pass
    db.add(ModelMetric(
        model_version=version,
        dataset_name=metrics.get("dataset_name", ""),
        is_synthetic=bool(metrics.get("is_synthetic")),
        accuracy=tm.get("accuracy"), precision=tm.get("precision"), recall=tm.get("recall"),
        f1_score=tm.get("f1_score"), roc_auc=tm.get("roc_auc"),
        metrics_json=metrics, trained_at=trained_at,
    ))
    db.commit()
    log.info("Stored metrics for model %s", version)


def _redact_report(report: dict) -> dict:
    for ind in report.get("detected_indicators", []):
        ind["matched_text"] = redact_sensitive(ind.get("matched_text"))
    for key in ("recruiter_warnings", "salary_warnings", "application_warnings"):
        for ind in report.get(key, []):
            ind["matched_text"] = redact_sensitive(ind.get("matched_text"))
    report["suspicious_phrases"] = [redact_sensitive(p) for p in report.get("suspicious_phrases", [])]
    return report


def create_analysis(db: Session, req, result, scan_type: str = "quick") -> JobAnalysis:
    user = ensure_default_user(db)
    full_text = req.job_text
    if req.additional_requirements:
        full_text += "\n\nAdditional requirements: " + req.additional_requirements
    if req.interview_process:
        full_text += "\n\nInterview process: " + req.interview_process

    record = JobAnalysis(
        user_id=user.id,
        scan_type=scan_type,
        job_title=result.job_title,
        company_name=result.company_name,
        company_website=req.company_website,
        recruiter_name=req.recruiter_name,
        recruiter_email_masked=mask_email(req.recruiter_email),
        recruiter_email_domain=email_domain(req.recruiter_email),
        recruiter_phone_masked=mask_phone(req.recruiter_phone),
        salary_offered=req.salary_offered,
        job_location=req.job_location,
        employment_type=req.employment_type,
        experience_required=req.experience_required,
        application_fee=req.application_fee,
        application_url=req.application_url,
        job_text_redacted=redact_sensitive(full_text),
        risk_score=result.risk_score,
        risk_level=result.risk_level,
        ml_probability=result.ml_probability,
        prediction=result.prediction,
        model_version=result.model_version,
    )
    for ind in result.detected_indicators:
        record.indicators.append(FraudIndicator(
            rule_id=ind.rule_id, rule_name=ind.rule_name, category=ind.category,
            severity=ind.severity, risk_weight=ind.risk_weight,
            matched_text=redact_sensitive(ind.matched_text),
            explanation=ind.explanation, recommended_action=ind.recommended_action,
        ))
    report = _redact_report(result.model_dump(mode="json"))
    record.report = AnalysisReport(report_json=report, summary=result.explanation[0] if result.explanation else "")
    db.add(record)
    db.commit()
    db.refresh(record)
    record.report.report_json = {**record.report.report_json, "id": record.id,
                                 "created_at": record.created_at.isoformat(), "scan_type": scan_type}
    db.commit()
    return record


def get_analysis(db: Session, analysis_id: int) -> JobAnalysis | None:
    return db.scalar(
        select(JobAnalysis)
        .options(selectinload(JobAnalysis.indicators), selectinload(JobAnalysis.report))
        .where(JobAnalysis.id == analysis_id)
    )


def delete_analysis(db: Session, analysis_id: int) -> bool:
    record = db.get(JobAnalysis, analysis_id)
    if record is None:
        return False
    db.delete(record)
    db.commit()
    return True


def list_history(
    db: Session,
    search: str = "",
    risk_level: str = "",
    sort: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[tuple[JobAnalysis, int]], int]:
    count_sub = (
        select(FraudIndicator.analysis_id, func.count(FraudIndicator.id).label("n"))
        .group_by(FraudIndicator.analysis_id).subquery()
    )
    q = select(JobAnalysis, func.coalesce(count_sub.c.n, 0)).outerjoin(
        count_sub, count_sub.c.analysis_id == JobAnalysis.id
    )
    filters = []
    if search:
        like = f"%{search.strip()}%"
        filters.append(or_(JobAnalysis.job_title.ilike(like), JobAnalysis.company_name.ilike(like)))
    if risk_level:
        filters.append(JobAnalysis.risk_level == risk_level.upper())
    if filters:
        q = q.where(*filters)
    total = db.scalar(select(func.count()).select_from(JobAnalysis).where(*filters)) or 0
    order = {
        "asc": JobAnalysis.created_at.asc(),
        "risk_desc": JobAnalysis.risk_score.desc(),
        "risk_asc": JobAnalysis.risk_score.asc(),
    }.get(sort, JobAnalysis.created_at.desc())
    q = q.order_by(order, JobAnalysis.id.desc()).offset((page - 1) * page_size).limit(page_size)
    return [(row[0], int(row[1])) for row in db.execute(q).all()], int(total)


def all_for_export(db: Session, search: str = "", risk_level: str = "") -> list[JobAnalysis]:
    q = select(JobAnalysis).options(selectinload(JobAnalysis.indicators)).order_by(JobAnalysis.created_at.desc())
    if search:
        like = f"%{search.strip()}%"
        q = q.where(or_(JobAnalysis.job_title.ilike(like), JobAnalysis.company_name.ilike(like)))
    if risk_level:
        q = q.where(JobAnalysis.risk_level == risk_level.upper())
    return list(db.scalars(q).all())


def _level_counts(db: Session) -> dict[str, int]:
    rows = db.execute(select(JobAnalysis.risk_level, func.count()).group_by(JobAnalysis.risk_level)).all()
    counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0}
    counts.update({lvl: int(n) for lvl, n in rows})
    return counts


def _indicator_frequency(db: Session, limit: int = 10) -> list[dict]:
    rows = db.execute(
        select(FraudIndicator.rule_id, FraudIndicator.rule_name, FraudIndicator.category, func.count())
        .group_by(FraudIndicator.rule_id, FraudIndicator.rule_name, FraudIndicator.category)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()
    return [{"rule_id": r, "rule_name": n, "category": c, "count": int(k)} for r, n, c, k in rows]


def _daily(db: Session, days: int) -> list[dict]:
    start = (utcnow() - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
    rows = db.execute(
        select(JobAnalysis.created_at, JobAnalysis.risk_level, JobAnalysis.risk_score)
        .where(JobAnalysis.created_at >= start)
    ).all()
    buckets: dict[str, dict] = {}
    for i in range(days):
        d = (start + timedelta(days=i)).date().isoformat()
        buckets[d] = {"date": d, "total": 0, "LOW": 0, "MEDIUM": 0, "HIGH": 0, "_scores": []}
    for created, level, score in rows:
        d = created.date().isoformat()
        if d in buckets:
            buckets[d]["total"] += 1
            buckets[d][level] += 1
            buckets[d]["_scores"].append(score)
    out = []
    for b in buckets.values():
        scores = b.pop("_scores")
        b["avg_score"] = round(sum(scores) / len(scores), 1) if scores else None
        out.append(b)
    return out


def dashboard_stats(db: Session) -> dict:
    counts = _level_counts(db)
    total = sum(counts.values())
    avg = db.scalar(select(func.avg(JobAnalysis.risk_score)))
    recent, _ = list_history(db, page=1, page_size=6)
    weekly = _daily(db, 7)
    demo = db.scalar(select(func.count()).select_from(JobAnalysis).where(JobAnalysis.scan_type == "demo")) or 0
    return {
        "total_analyzed": total,
        "demo_records": int(demo),  # synthetic Demo-Mode examples, not real user analyses
        "high_risk": counts["HIGH"],
        "medium_risk": counts["MEDIUM"],
        "low_risk": counts["LOW"],
        "average_risk_score": round(float(avg), 1) if avg is not None else None,
        "risk_distribution": [{"level": k, "count": v} for k, v in counts.items()],
        "weekly_activity": weekly,
        "top_indicators": _indicator_frequency(db, 6),
        "recent_analyses": [
            {"id": a.id, "job_title": a.job_title, "company_name": a.company_name, "risk_score": a.risk_score,
             "risk_level": a.risk_level, "created_at": a.created_at.isoformat(), "indicator_count": n,
             "scan_type": a.scan_type}
            for a, n in recent
        ],
    }


def analytics(db: Session, days: int = 30) -> dict:
    counts = _level_counts(db)
    daily = _daily(db, days)
    rows = db.execute(
        select(JobAnalysis.company_name, func.count(), func.avg(JobAnalysis.risk_score), func.max(JobAnalysis.risk_score))
        .where(JobAnalysis.company_name != "")
        .group_by(JobAnalysis.company_name)
        .order_by(func.count().desc(), func.avg(JobAnalysis.risk_score).desc())
        .limit(12)
    ).all()
    companies = [{"company": c, "count": int(n), "avg_score": round(float(a), 1), "max_score": int(m)} for c, n, a, m in rows]
    cat_rows = db.execute(select(FraudIndicator.category, func.count()).group_by(FraudIndicator.category)).all()
    scan_rows = db.execute(select(JobAnalysis.scan_type, func.count()).group_by(JobAnalysis.scan_type)).all()
    scores = [s for (s,) in db.execute(select(JobAnalysis.risk_score)).all()]
    histogram = Counter(min(s // 10, 9) for s in scores)
    return {
        "total_analyzed": sum(counts.values()),
        "risk_distribution": [{"level": k, "count": v} for k, v in counts.items()],
        "daily_trends": daily,
        "indicator_frequency": _indicator_frequency(db, 20),
        "category_frequency": [{"category": c, "count": int(n)} for c, n in sorted(cat_rows, key=lambda r: -r[1])],
        "company_analysis": companies,
        "scan_types": [{"scan_type": s, "count": int(n)} for s, n in scan_rows],
        "score_histogram": [{"range": f"{i*10}-{i*10+9}", "count": histogram.get(i, 0)} for i in range(10)],
    }


def create_feedback(db: Session, data) -> Feedback:
    fb = Feedback(analysis_id=data.analysis_id, user_label=data.user_label,
                  is_helpful=data.is_helpful, comment=data.comment)
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return fb


def feedback_summary(db: Session) -> dict:
    rows = db.execute(select(Feedback.user_label, func.count()).group_by(Feedback.user_label)).all()
    agg: dict = defaultdict(int)
    for label, n in rows:
        agg[label] = int(n)
    return dict(agg)

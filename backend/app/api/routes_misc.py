from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import BACKEND_DIR, get_settings
from app.database import crud
from app.database.database import get_db
from app.database.models import JobAnalysis, ModelMetric
from app.ml.predict import get_model
from app.schemas.analysis import AnalyzeRequest, ChatRequest, ChatResponse, FeedbackRequest, FeedbackResponse
from app.services import assistant
from app.services.analyzer import analyze_posting, get_engine, get_scoring_config

router = APIRouter(prefix="/api", tags=["platform"])
DEMO_FILE = BACKEND_DIR / "data" / "demo" / "demo_examples.json"


@router.get("/health", summary="Service health")
def health(db: Session = Depends(get_db)) -> dict:
    model = get_model()
    db_ok = True
    try:
        db.execute(select(1))
    except Exception:
        db_ok = False
    s = get_settings()
    return {
        "status": "ok" if db_ok else "degraded",
        "app": s.app_name,
        "version": s.app_version,
        "database": "connected" if db_ok else "error",
        "database_engine": s.database_url.split(":")[0],
        "model_loaded": model.available,
        "model_version": model.version,
        "model_error": model.load_error,
        "model_warning": model.version_warning,
        "model_is_synthetic": bool(model.metadata.get("is_synthetic")) if model.available else None,
        "rules_loaded": len(get_engine().rules),
        "assistant_mode": assistant.assistant_status()["mode"],
    }


@router.get("/dashboard/stats", summary="Dashboard statistics (from the database)")
def dashboard_stats(db: Session = Depends(get_db)) -> dict:
    return crud.dashboard_stats(db)


@router.get("/analytics", summary="Analytics datasets for charts (from the database)")
def analytics(days: int = Query(30, ge=7, le=365), db: Session = Depends(get_db)) -> dict:
    return crud.analytics(db, days)


@router.get("/model/metrics", summary="Trained model evaluation metrics")
def model_metrics(db: Session = Depends(get_db)) -> dict:
    model = get_model()
    metrics = model.metrics()
    history = db.scalars(select(ModelMetric).order_by(ModelMetric.created_at.desc())).all()
    return {
        "model_loaded": model.available,
        "model_version": model.version,
        "load_error": model.load_error,
        "metrics": metrics,
        "history": [
            {"model_version": m.model_version, "dataset_name": m.dataset_name, "is_synthetic": m.is_synthetic,
             "accuracy": m.accuracy, "precision": m.precision, "recall": m.recall, "f1_score": m.f1_score,
             "roc_auc": m.roc_auc, "trained_at": m.trained_at.isoformat() if m.trained_at else None}
            for m in history
        ],
    }


@router.get("/rules", summary="Configured fraud detection rules")
def rules() -> dict:
    cfg = get_scoring_config()
    return {
        "scoring": {k: v for k, v in cfg.items() if not k.startswith("_")},
        "rules": [
            {"id": r.id, "name": r.name, "category": r.category, "severity": r.severity, "weight": r.weight,
             "enabled": r.enabled, "description": r.description, "explanation": r.explanation,
             "recommendation": r.recommendation}
            for r in get_engine().rules
        ],
    }


@router.post("/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED,
             summary="Submit feedback on an analysis")
def feedback(data: FeedbackRequest, db: Session = Depends(get_db)) -> FeedbackResponse:
    if data.analysis_id is not None and db.get(JobAnalysis, data.analysis_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")
    return FeedbackResponse.model_validate(crud.create_feedback(db, data))


@router.get("/feedback/summary", summary="Counts of user feedback labels")
def feedback_summary(db: Session = Depends(get_db)) -> dict:
    return crud.feedback_summary(db)


def _demo_examples() -> list[dict]:
    return json.loads(Path(DEMO_FILE).read_text(encoding="utf-8"))["examples"]


@router.get("/demo/examples", summary="Synthetic demo examples")
def demo_examples() -> dict:
    return {
        "notice": "All demo examples are SYNTHETIC (written for demonstration). Companies and contacts are fictional.",
        "examples": _demo_examples(),
    }


@router.post("/demo/load", summary="Demo Mode: analyse and store all synthetic examples")
def demo_load(db: Session = Depends(get_db)) -> dict:
    fields = AnalyzeRequest.model_fields.keys()
    created = 0
    for e in _demo_examples():
        req = AnalyzeRequest(scan_type="detailed", **{k: v for k, v in e.items() if k in fields})
        analyze_posting(req, db, scan_type="demo")
        created += 1
    return {"created": created, "note": "Stored with scan_type='demo'. Delete them anytime from History."}


@router.get("/assistant/status", summary="Which assistant backend is active")
def assistant_status() -> dict:
    return assistant.assistant_status()


@router.post("/assistant/chat", response_model=ChatResponse, summary="Ask the recruitment-safety assistant")
def assistant_chat(req: ChatRequest) -> ChatResponse:
    return ChatResponse(**assistant.chat(req.message, req.history))

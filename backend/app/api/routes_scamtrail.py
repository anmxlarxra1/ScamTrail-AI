"""ScamTrail endpoints (our Adaption-trained model). Additive: existing /api/analyze is unchanged."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.services import scamtrail

router = APIRouter(prefix="/api/scamtrail", tags=["scamtrail"])
SUMMARY = Path(__file__).resolve().parents[3] / "intel" / "results" / "summary.json"


class ScamTrailRequest(BaseModel):
    artifact_type: Literal["job_post", "chat", "offer_letter", "email", "sms"] = "job_post"
    text: str = Field(..., min_length=10, max_length=20000)
    upto_turn: int | None = Field(None, ge=1, description="Chats only: analyse only the first N lines (early-warning replay)")


@router.get("/status", summary="Is the ScamTrail model server running?")
def status_() -> dict:
    return scamtrail.model_status()


@router.post("/analyze", summary="Analyse a posting or recruiter chat with the ScamTrail model")
def analyze(req: ScamTrailRequest) -> dict:
    text = req.text
    if req.upto_turn and req.artifact_type == "chat":
        lines = [l for l in text.splitlines() if l.strip()]
        text = "\n".join(lines[: req.upto_turn])
    try:
        return scamtrail.analyze(req.artifact_type, text)
    except scamtrail.ModelBusy as exc:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, str(exc)) from exc
    except scamtrail.ModelUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "The ScamTrail model is starting or unavailable (a cold start can take a few minutes). Please retry shortly.") from exc


RESULTS_DIR = SUMMARY.parent
RUN_KEYS = ("id", "dataset_id", "model", "status", "iterations_completed", "max_iterations", "best_win_rate", "target_win_rate", "best_hyperparams")


@router.get("/results", summary="Measured A/B/C evaluation summary + AutoScientist run records (files under intel/results)")
def results() -> dict:
    if not SUMMARY.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No evaluation summary yet")
    out = json.loads(SUMMARY.read_text())
    runs = {}
    for label in ("run1", "run2"):
        f = RESULTS_DIR / f"autoscientist_{label}.json"
        if f.exists():
            r = json.loads(f.read_text())
            runs[label] = {k: r.get(k) for k in RUN_KEYS}
    out["training_runs"] = runs
    sel = RESULTS_DIR / "selection.json"
    out["selection"] = json.loads(sel.read_text()).get("selected") if sel.exists() else None
    return out

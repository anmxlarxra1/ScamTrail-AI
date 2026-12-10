"""ScamTrail endpoints (our Adaption-trained model). Additive: existing /api/analyze is unchanged."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.services import scamtrail

router = APIRouter(prefix="/api/scamtrail", tags=["scamtrail"])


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
    except scamtrail.ModelUnavailable as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc

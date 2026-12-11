"""ScamTrail: analysis by OUR Adaption-trained model (served locally by mlx_lm.server, OpenAI-compatible).

Flow: user text -> model (same prompt as training) -> JSON parse (+1 retry) -> schema check ->
drop any evidence not found verbatim in the input -> safety floor from the existing rule engine ->
deterministic next-step guidance per stage. Nothing leaves the machine.
"""
from __future__ import annotations

import logging
import os
import re
import threading
import time

import httpx

from app.services.analyzer import get_engine
from app.services.rules_engine import PostingInput
from app.services.scamtrail_schema import (
    ARTIFACT_TYPES, extract_json, is_grounded, strip_ungrounded, user_message, validate,
)

log = logging.getLogger(__name__)

MODEL_URL = os.getenv("SCAMTRAIL_MODEL_URL", "http://127.0.0.1:8080/v1/chat/completions")
MODEL_NAME = os.getenv("SCAMTRAIL_MODEL_NAME", "default_model")
MODEL_LABEL = os.getenv("SCAMTRAIL_MODEL_LABEL", "Qwen3.5-4B (label not set: start via start_demo.sh)")
TIMEOUT_S = float(os.getenv("SCAMTRAIL_TIMEOUT_S", "90"))
MAX_TOKENS = 450
MAX_CHARS = 6000
FLOOR_CATEGORIES = {"payment", "identity"}  # a fired payment/identity rule means at least "suspicious"

# Deterministic (not generated) guidance: what typically comes next at each stage.
NEXT_STEP = {
    "advert": "Scam adverts usually move you to a personal WhatsApp/Telegram chat and promise selection without a real interview.",
    "first_contact": "Next, scammers typically claim you are 'selected' quickly and push you towards a private chat or a form.",
    "screening": "After a token 'interview', expect an offer that comes with a fee, deposit or document request.",
    "offer": "The usual next step is a payment (registration, kit, verification, deposit) or a request for Aadhaar/PAN/bank details.",
    "payment_or_data_request": "This is the point where money or identity is taken. Do not pay or share documents.",
    "post_payment": "Expect further 'mandatory' fees. Stop paying, keep evidence and report at cybercrime.gov.in or call 1930.",
}


class ModelUnavailable(RuntimeError):
    pass


class ModelBusy(RuntimeError):
    pass


# Protect small hosts (e.g. a free 2-vCPU Space): one generation at a time, a short bounded queue.
MAX_CONCURRENT = int(os.getenv("SCAMTRAIL_MAX_CONCURRENT", "1"))
MAX_QUEUE = int(os.getenv("SCAMTRAIL_MAX_QUEUE", "4"))
EXPECTED_SECONDS = int(os.getenv("SCAMTRAIL_EXPECTED_SECONDS", "12"))
_slots = threading.BoundedSemaphore(MAX_CONCURRENT)
_state_lock = threading.Lock()
_state = {"waiting": 0, "running": 0}


class _Slot:
    def __enter__(self):
        with _state_lock:
            if _state["waiting"] >= MAX_QUEUE:
                raise ModelBusy(f"ScamTrail is busy ({_state['waiting']} analyses waiting). Please try again in a minute.")
            _state["waiting"] += 1
        got = _slots.acquire(timeout=TIMEOUT_S)
        with _state_lock:
            _state["waiting"] -= 1
            if got:
                _state["running"] += 1
        if not got:
            raise ModelBusy("ScamTrail is busy. Please try again in a minute.")
        return self

    def __exit__(self, *exc):
        with _state_lock:
            _state["running"] -= 1
        _slots.release()
        return False


def _call_model(prompt: str) -> str:
    body = {"model": MODEL_NAME, "messages": [{"role": "user", "content": prompt}], "temperature": 0.0,
            "max_tokens": MAX_TOKENS, "chat_template_kwargs": {"enable_thinking": False}}
    try:
        with httpx.Client(timeout=TIMEOUT_S) as c:
            r = c.post(MODEL_URL, json=body)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"] or ""
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise ModelUnavailable(f"ScamTrail model server not reachable at {MODEL_URL}: {exc}") from exc


def model_status() -> dict:
    base = MODEL_URL.rsplit("/chat/completions", 1)[0]
    try:
        with httpx.Client(timeout=3) as c:
            r = c.get(f"{base}/models")
            ok = r.status_code == 200
    except httpx.HTTPError:
        ok = False
    with _state_lock:
        q = dict(_state)
    return {"available": ok, "url": MODEL_URL, "label": MODEL_LABEL, "public_demo": os.getenv("PUBLIC_DEMO") == "1",
            "expected_seconds": EXPECTED_SECONDS, "queue_waiting": q["waiting"], "running": q["running"],
            "host_note": os.getenv("SCAMTRAIL_HOST_NOTE", "")}


CLASSIC_THRESHOLD = 0.5


def _classic_probability(text: str) -> float | None:
    """Probability from the original ScamShield TF-IDF+LR model (None if unavailable)."""
    try:
        from app.ml.predict import get_model
        m = get_model()
        return m.predict(text)["probability"] if m.available else None
    except Exception:  # noqa: BLE001 - the hybrid must never break the main analysis
        return None


_CANDIDATE_LINE = re.compile(r"^\s*\[(candidate|me|you)\]\s*:", re.IGNORECASE)


def _rule_floor(text: str) -> list[dict]:
    # Only the other side's words can show a payment/ID demand: ignore the job seeker's own lines
    # (e.g. "[Candidate]: Is there any joining fee?" must not trigger the fee rule).
    text = "\n".join(l for l in text.splitlines() if not _CANDIDATE_LINE.match(l))
    matches = get_engine().evaluate(PostingInput(full_text=text))
    return [{"rule_id": m.rule_id, "name": m.rule_name, "category": m.category, "matched_text": m.matched_text}
            for m in matches if m.category in FLOOR_CATEGORIES]


def analyze(artifact_type: str, text: str) -> dict:
    if artifact_type not in ARTIFACT_TYPES:
        raise ValueError(f"artifact_type must be one of {ARTIFACT_TYPES}")
    text = text.strip()[:MAX_CHARS]
    prompt = user_message(artifact_type, text)
    t0 = time.time()
    obj, raw, attempts = None, "", 0
    with _Slot():
        for attempts in (1, 2):  # one retry on invalid JSON
            raw = _call_model(prompt)
            obj = extract_json(raw)
            if obj is not None and validate(obj).ok:
                break
    latency = round(time.time() - t0, 2)
    if obj is None:
        return {"status": "model_output_invalid", "latency_s": latency, "attempts": attempts}

    raw_tactics = obj.get("tactics") if isinstance(obj.get("tactics"), list) else []
    clean = strip_ungrounded(obj, text)
    dropped = len(raw_tactics) - len(clean["tactics"])
    floor = _rule_floor(text)
    verdict = clean.get("verdict")
    floor_applied = False
    if floor and verdict in ("likely_legit", "insufficient_info"):
        verdict, floor_applied = "suspicious", True
    # Hybrid D1 (chosen on dev data): the classic TF-IDF+LR model also flags real-posting fraud the LLM misses.
    p_ml = _classic_probability(text)
    classic_applied = False
    if p_ml is not None and p_ml >= CLASSIC_THRESHOLD and verdict in ("likely_legit", "insufficient_info"):
        verdict, classic_applied = "suspicious", True
    floor_applied = floor_applied or classic_applied
    risk = clean.get("risk_score") if isinstance(clean.get("risk_score"), int) else None
    if floor_applied:
        risk = max(risk or 0, 50)
    return {
        "status": "ok",
        "model": MODEL_LABEL,
        "verdict": verdict,
        "model_verdict": clean.get("verdict"),
        "risk_score": risk,
        "stage": clean.get("stage"),
        # Stage-based "what usually comes next" only makes sense when the conversation looks like a scam.
        "next_step_warning": NEXT_STEP.get(clean.get("stage"), "") if verdict in ("likely_scam", "suspicious") else "",
        "tactics": clean["tactics"],
        "evidence_dropped_ungrounded": dropped,
        "scam_family": clean.get("scam_family"),
        "language": clean.get("language"),
        "explanation": clean.get("explanation", ""),
        "next_safe_action": clean.get("next_safe_action", ""),
        "rule_floor": {"applied": floor_applied, "rules": floor},
        "classic_model": {"probability": None if p_ml is None else round(p_ml, 3), "raised_verdict": classic_applied},
        "schema_errors": validate(clean, text).errors,
        "latency_s": latency,
        "attempts": attempts,
    }


__all__ = ["analyze", "model_status", "ModelUnavailable", "ModelBusy", "NEXT_STEP", "is_grounded"]

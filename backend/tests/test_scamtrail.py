"""ScamTrail route/service tests. Uses a minimal app with only the new router (no ML pickle is loaded);
the model server is mocked."""
import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import routes_scamtrail
from app.services import scamtrail

CHAT = ("[Recruiter]: You are selected without interview.\n"
        "[Recruiter]: Pay the registration fee of Rs 1,500 today to confirm your seat.")
GOOD = {"verdict": "likely_scam", "risk_score": 88, "stage": "payment_or_data_request",
        "tactics": [{"tactic": "fee_or_deposit", "evidence": "registration fee of Rs 1,500"},
                    {"tactic": "urgency", "evidence": "this quote is invented"}],
        "scam_family": "advance_fee", "language": "en", "explanation": "A fee is requested.",
        "next_safe_action": "Do not pay."}


@pytest.fixture
def api():
    app = FastAPI()
    app.include_router(routes_scamtrail.router)
    return TestClient(app)


def test_schema_copy_identical_to_intel():
    root = Path(__file__).resolve().parents[2]
    a = (root / "intel/schema.py").read_text().splitlines()[1:]
    b = (root / "backend/app/services/scamtrail_schema.py").read_text().splitlines()[1:]
    assert a == b, "backend/app/services/scamtrail_schema.py drifted from intel/schema.py"


def test_ungrounded_evidence_is_dropped(api, monkeypatch):
    monkeypatch.setattr(scamtrail, "_call_model", lambda p: "```json\n" + json.dumps(GOOD) + "\n```")
    d = api.post("/api/scamtrail/analyze", json={"artifact_type": "chat", "text": CHAT}).json()
    assert d["status"] == "ok" and d["verdict"] == "likely_scam"
    assert [t["tactic"] for t in d["tactics"]] == ["fee_or_deposit"]
    assert d["evidence_dropped_ungrounded"] == 1
    assert d["next_step_warning"]


def test_rule_floor_overrides_legit(api, monkeypatch):
    legit = dict(GOOD, verdict="likely_legit", risk_score=10, tactics=[], scam_family="none", stage="offer")
    monkeypatch.setattr(scamtrail, "_call_model", lambda p: json.dumps(legit))
    d = api.post("/api/scamtrail/analyze", json={"artifact_type": "chat", "text": CHAT}).json()
    assert d["model_verdict"] == "likely_legit" and d["verdict"] == "suspicious"
    assert d["rule_floor"]["applied"] and d["risk_score"] >= 50


def test_upto_turn_truncates(api, monkeypatch):
    seen = {}
    def fake(prompt):
        seen["p"] = prompt
        return json.dumps(dict(GOOD, verdict="suspicious", tactics=[], stage="first_contact", scam_family="none"))
    monkeypatch.setattr(scamtrail, "_call_model", fake)
    api.post("/api/scamtrail/analyze", json={"artifact_type": "chat", "text": CHAT, "upto_turn": 1})
    assert "registration fee" not in seen["p"]


def test_invalid_json_retries_then_reports(api, monkeypatch):
    calls = []
    monkeypatch.setattr(scamtrail, "_call_model", lambda p: calls.append(1) or "not json")
    d = api.post("/api/scamtrail/analyze", json={"artifact_type": "job_post", "text": "Some job posting text here"}).json()
    assert d["status"] == "model_output_invalid" and len(calls) == 2


def test_model_down_returns_503(api, monkeypatch):
    def down(p):
        raise scamtrail.ModelUnavailable("down")
    monkeypatch.setattr(scamtrail, "_call_model", down)
    r = api.post("/api/scamtrail/analyze", json={"artifact_type": "sms", "text": "Hello, job available"})
    assert r.status_code == 503


def test_results_endpoint(api):
    r = api.get("/api/scamtrail/results")
    assert r.status_code in (200, 404)
    if r.status_code == 200:
        assert "A" in r.json()


def test_classic_model_raises_legit(api, monkeypatch):
    legit = dict(GOOD, verdict="likely_legit", risk_score=10, tactics=[], scam_family="none", stage="advert")
    monkeypatch.setattr(scamtrail, "_call_model", lambda p: json.dumps(legit))
    monkeypatch.setattr(scamtrail, "_classic_probability", lambda t: 0.9)
    d = api.post("/api/scamtrail/analyze", json={"artifact_type": "job_post", "text": "Administrative assistant, apply via the link below for fast hiring"}).json()
    assert d["verdict"] == "suspicious" and d["classic_model"]["raised_verdict"] and d["model_verdict"] == "likely_legit"


def test_candidate_question_does_not_trigger_fee_rule(api, monkeypatch):
    legit = dict(GOOD, verdict="likely_legit", risk_score=8, tactics=[], scam_family="none", stage="offer")
    monkeypatch.setattr(scamtrail, "_call_model", lambda p: json.dumps(legit))
    monkeypatch.setattr(scamtrail, "_classic_probability", lambda t: 0.1)
    chat = "[Recruiter]: You cleared two interviews, offer attached.\n[Candidate]: Is there any joining fee?\n[Recruiter]: No fee at all."
    d = api.post("/api/scamtrail/analyze", json={"artifact_type": "chat", "text": chat}).json()
    assert d["verdict"] == "likely_legit" and not d["rule_floor"]["applied"]
    assert d["next_step_warning"] == ""  # no scam-stage warning for a legitimate verdict


def test_queue_full_returns_429(api, monkeypatch):
    monkeypatch.setattr(scamtrail, "MAX_QUEUE", 0)
    monkeypatch.setattr(scamtrail, "_call_model", lambda p: json.dumps(GOOD))
    r = api.post("/api/scamtrail/analyze", json={"artifact_type": "chat", "text": CHAT})
    assert r.status_code == 429


def test_status_reports_queue(api, monkeypatch):
    d = api.get("/api/scamtrail/status").json()
    assert {"expected_seconds", "queue_waiting", "running"} <= d.keys()

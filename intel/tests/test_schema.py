import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from schema import extract_json, is_grounded, strip_ungrounded, validate  # noqa: E402

ART = "[Recruiter]: Aapka selection ho gaya hai. Joining ke liye ₹1,500 registration fee  bhejna hoga."
GOOD = {
    "verdict": "likely_scam", "risk_score": 90, "stage": "payment_or_data_request",
    "tactics": [{"tactic": "fee_or_deposit", "evidence": "₹1,500 registration fee bhejna hoga"},
                {"tactic": "no_real_selection", "evidence": "selection ho gaya"}],
    "scam_family": "advance_fee", "language": "hinglish",
    "explanation": "Fee maangi ja rahi hai.", "next_safe_action": "Do not pay; report at cybercrime.gov.in.",
}


def test_valid_and_grounded():
    v = validate(GOOD, ART)
    assert v.ok, v.errors
    assert v.grounding_rate == 1.0  # whitespace-collapsed match


def test_ungrounded_detected_and_stripped():
    bad = dict(GOOD, tactics=GOOD["tactics"] + [{"tactic": "urgency", "evidence": "pay within 2 hours"}])
    v = validate(bad, ART)
    assert v.ungrounded == 1
    assert len(strip_ungrounded(bad, ART)["tactics"]) == 2


def test_schema_errors():
    v = validate(dict(GOOD, verdict="scam", risk_score=120), ART)
    assert not v.ok and "bad:verdict" in v.errors and "bad:risk_score" in v.errors
    assert validate(None).errors == ["invalid_json"]
    assert "inconsistent:legit_with_family" in validate(dict(GOOD, verdict="likely_legit"), ART).errors


def test_extract_json_fenced():
    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json("no json") is None


def test_short_evidence_rejected():
    assert not is_grounded("fee", ART)

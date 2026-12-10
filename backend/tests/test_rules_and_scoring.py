"""Unit tests for the rule engine, salary parser, scoring and privacy helpers."""
import pytest

from app.core.privacy import mask_email, mask_phone, redact_sensitive
from app.services.analyzer import get_engine, get_scoring_config
from app.services.rules_engine import Match, PostingInput
from app.services.salary import extract_salary_claims
from app.services.scoring import compute_score, risk_level


def rules_for(text, **kw):
    return {m.rule_id for m in get_engine().evaluate(PostingInput(full_text=text, **kw))}


# ---------------------------------------------------------------- rule detection
def test_registration_fee_detected():
    assert "R01" in rules_for("Pay ₹999 registration fee to secure your internship.")


def test_registration_fee_negation_not_flagged():
    ids = rules_for("We never charge any registration fee. There is no registration fee at any stage.")
    assert "R01" not in ids


def test_application_fee_field_detected():
    assert "R01" in rules_for("Normal job description text here.", application_fee="₹500")
    assert "R01" not in rules_for("Normal job description text here.", application_fee="None")


def test_security_deposit_detected():
    assert "R02" in rules_for("Pay a refundable security deposit of Rs 2000 to join.")


def test_otp_request_detected():
    assert "R05" in rules_for("Please share the OTP you receive to verify your profile.")
    assert "R05" not in rules_for("Never share your OTP with anyone.")


def test_sensitive_information_request_detected():
    ids = rules_for("Send your Aadhaar card and PAN card copy on WhatsApp for registration.")
    assert "R06" in ids
    assert "R20" in rules_for("Send passport copy and date of birth before the interview.")


def test_upi_payment_detected():
    assert "R19" in rules_for("Pay to UPI hrdesk@ybl and share the screenshot.")


def test_guaranteed_job_and_no_interview():
    ids = rules_for("100% job guarantee. Direct joining without interview.")
    assert {"R09", "R10"} <= ids


def test_task_scam_detected():
    assert "R16" in rules_for("Like YouTube videos and earn ₹3000 daily commission from home.")


def test_personal_email_is_contextual_medium_weight():
    engine = get_engine()
    m = [x for x in engine.evaluate(PostingInput(full_text="Job", recruiter_email="hr.jobs@gmail.com")) if x.rule_id == "R12"]
    assert m and m[0].severity == "MEDIUM" and m[0].risk_weight < 0.3


def test_suspicious_url_detected():
    assert "R15" in rules_for("Apply here", application_url="https://bit.ly/apply-now")
    assert "R15" not in rules_for("Apply here", application_url="https://www.linkedin.com/jobs/view/1",
                                  company_website="https://acme.example")


def test_genuine_posting_has_no_rules():
    text = ("Acme Analytics is hiring an Associate Software Engineer in Pune. You will build Python services "
            "with senior engineers. Interview: coding test and two technical rounds. Company: Acme Analytics")
    assert rules_for(text, company_name="Acme Analytics", company_website="https://acme.example") == set()


def test_every_rule_has_required_fields():
    rules = get_engine().rules
    assert len(rules) == 20
    for r in rules:
        assert r.id and r.name and r.description and r.severity and r.explanation and r.recommendation
        assert 0 <= r.weight <= 1


# ---------------------------------------------------------------- salary
@pytest.mark.parametrize("text,monthly,period", [
    ("₹25,000 per month", 25000, "month"),
    ("earn ₹3,000 per day", 78000, "day"),
    ("12 LPA", 100000, "year"),
    ("₹25,000 - ₹32,000 per month", 25000, "month"),
])
def test_salary_parsing(text, monthly, period):
    c = extract_salary_claims(text, {})[0]
    assert round(c.monthly_inr) == monthly and c.period == period


def test_unrealistic_salary_detected():
    assert "R07" in rules_for("Earn ₹5,00,000 per month as a data entry operator.")
    assert "R08" in rules_for("Freshers wanted. Salary ₹2,50,000 per month.", job_title="Python Developer - Freshers")


def test_realistic_salary_not_flagged():
    ids = rules_for("Graduate Software Engineer, 0-1 years. Salary 9-12 LPA.", job_title="Graduate Software Engineer")
    assert not ids & {"R07", "R08"}


# ---------------------------------------------------------------- scoring
def test_risk_classification_boundaries():
    cfg = get_scoring_config()
    assert risk_level(0, cfg) == "LOW"
    assert risk_level(29, cfg) == "LOW"
    assert risk_level(29.4, cfg) == "LOW"
    assert risk_level(30, cfg) == "MEDIUM"
    assert risk_level(59, cfg) == "MEDIUM"
    assert risk_level(60, cfg) == "HIGH"
    assert risk_level(100, cfg) == "HIGH"


def _m(rule_id, cat, w):
    return Match(rule_id, rule_id, cat, "HIGH", w, "", "", "")


def test_same_category_not_double_counted():
    cfg = get_scoring_config()
    one = compute_score(None, [_m("R01", "payment", 0.6)], cfg)["risk_score"]
    two = compute_score(None, [_m("R01", "payment", 0.6), _m("R02", "payment", 0.6)], cfg)["risk_score"]
    assert one == two == 60


def test_independent_categories_combine_and_cap_at_100():
    cfg = get_scoring_config()
    s = compute_score(0.99, [_m("a", "payment", 0.6), _m("b", "identity", 0.6), _m("c", "selection", 0.45)], cfg)
    assert 90 <= s["risk_score"] <= 100


def test_ml_only_contribution_is_bounded():
    cfg = get_scoring_config()
    assert compute_score(1.0, [], cfg)["risk_score"] == round(cfg["ml_weight"] * 100)
    assert compute_score(0.0, [], cfg)["risk_score"] == 0


# ---------------------------------------------------------------- privacy
def test_redaction_and_masking():
    out = redact_sensitive("Aadhaar 1234 5678 9012, PAN ABCDE1234F, OTP 482913, card 4111 1111 1111 1111")
    assert "1234 5678 9012" not in out and "ABCDE1234F" not in out and "482913" not in out and "4111" not in out
    assert mask_email("priya.hr@gmail.com") == "p******@gmail.com"
    assert mask_phone("+91 98765 43210") == "********3210"

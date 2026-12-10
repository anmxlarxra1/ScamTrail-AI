"""Orchestrates one analysis: ML model + rule engine + hybrid score + explanations."""
from __future__ import annotations

import json
import os
import re
from functools import lru_cache

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.ml.predict import get_model
from app.schemas.analysis import AnalysisResult, AnalyzeRequest, Indicator, ScoreBreakdown
from app.services.rules_engine import COMPANY_IN_TEXT_RE, PostingInput, RulesEngine
from app.services.scoring import compute_score

DISCLAIMER = (
    "This risk score is an automated estimate based on text patterns and a machine-learning model. "
    "It is not proof that a posting is fraudulent or genuine. A LOW score does not guarantee that an "
    "opportunity is safe. Always verify the employer independently before sharing documents or money."
)
EVIDENCE_NOTE = (
    "Model probability = how strongly the posting's wording resembles known fraudulent postings in the "
    "training data. Risk score = heuristic combination of that probability with rule-based warning signs. "
    "Verified evidence = none: ScamShield does not verify company registration, recruiter identity or "
    "domain ownership. Fields you entered (e.g. an application fee) are treated as facts you reported."
)

RECRUITER_CATS = {"recruiter_contact"}
SALARY_CATS = {"salary"}
APPLICATION_CATS = {"payment", "identity", "selection", "url", "certificate", "work_from_home", "pressure"}

CATEGORY_ADVICE = {
    "payment": "Do not pay any registration, deposit, training or kit fee. Genuine employers do not charge candidates.",
    "identity": "Do not share OTPs, bank details, Aadhaar or PAN until the employer is verified and you hold a formal offer.",
    "salary": "Compare the offered salary with the same role on trusted portals such as Naukri, LinkedIn or AmbitionBox.",
    "selection": "Insist on a real interview with identifiable company staff before accepting any offer.",
    "recruiter_contact": "Confirm the recruiter on the company's official website or LinkedIn page and ask for an official email.",
    "company": "Look up the company on the MCA portal (mca.gov.in), LinkedIn and Google Maps to confirm it exists.",
    "url": "Apply only via the company's official careers page or a trusted job portal, not through shortened links.",
    "work_from_home": "Avoid 'earn daily by liking videos / data entry' offers and never deposit money to unlock tasks.",
    "certificate": "Do not pay for internship certificates. Valuable internships involve real work and mentorship.",
    "pressure": "Slow down. Take time to verify; genuine offers do not expire in a few hours.",
}


@lru_cache
def get_scoring_config() -> dict:
    with open(get_settings().scoring_path, encoding="utf-8") as f:
        return json.load(f)


_engine: RulesEngine | None = None


def get_engine() -> RulesEngine:
    global _engine
    if _engine is None:
        _engine = RulesEngine(get_settings().rules_path, get_scoring_config())
    return _engine


def reload_configuration() -> int:
    get_scoring_config.cache_clear()
    global _engine
    _engine = RulesEngine(get_settings().rules_path, get_scoring_config())
    return len(_engine.rules)


def _guess_title(text: str) -> str:
    m = re.search(r"\b(?:job title|position|role|title)\s*[:\-]\s*([^\n]{3,100})", text, re.I)
    if m:
        return m.group(1).strip()
    for line in text.splitlines():
        line = line.strip(" *#-•\t")
        if 3 <= len(line) <= 90:
            return line
    return text.strip()[:60]


def _guess_company(text: str) -> str:
    m = COMPANY_IN_TEXT_RE.search(text)
    return m.group(3).strip(" .,") if m else ""


def _ml_document(req: AnalyzeRequest) -> str:
    if req.scan_type == "quick":
        return req.job_text
    parts = [req.job_title, req.job_location, req.salary_offered, req.company_name, req.job_text,
             req.additional_requirements, req.employment_type, req.experience_required]
    return "\n".join(p for p in parts if p)


def _rule_text(req: AnalyzeRequest) -> str:
    parts = [req.job_title, req.job_text, req.salary_offered and f"Salary: {req.salary_offered}",
             req.additional_requirements, req.interview_process and f"Interview process: {req.interview_process}"]
    return "\n".join(p for p in parts if p)


def run_analysis(req: AnalyzeRequest) -> AnalysisResult:
    cfg = get_scoring_config()
    model = get_model()
    engine = get_engine()

    job_title = req.job_title or _guess_title(req.job_text)
    company = req.company_name or _guess_company(req.job_text)

    posting = PostingInput(
        full_text=_rule_text(req),
        job_title=job_title,
        company_name=req.company_name or company,
        company_website=req.company_website,
        recruiter_email=req.recruiter_email,
        salary_offered=req.salary_offered,
        experience_required=req.experience_required,
        employment_type=req.employment_type,
        application_fee=req.application_fee,
        interview_process=req.interview_process,
        application_url=req.application_url,
        scan_type=req.scan_type,
    )
    matches = engine.evaluate(posting)
    ml = model.predict(_ml_document(req))
    p_ml = ml["probability"] if ml else None
    scored = compute_score(p_ml, matches, cfg)
    score, level = scored["risk_score"], scored["risk_level"]
    labels = cfg.get("category_labels", {})

    indicators = [Indicator(**m.to_dict()) for m in sorted(matches, key=lambda m: -m.risk_weight)]
    phrases = []
    for ind in indicators:
        if ind.matched_text and ind.matched_text not in phrases:
            phrases.append(ind.matched_text)

    # ---- plain-English explanation
    explanation: list[str] = []
    level_text = {"LOW": "few warning signs", "MEDIUM": "several warning signs", "HIGH": "strong warning signs"}[level]
    explanation.append(f"Overall risk score is {score}/100 ({level} risk): the posting shows {level_text}.")
    if ml:
        verdict = "resembles fraudulent" if ml["prediction"] == "FRAUDULENT" else "resembles genuine"
        explanation.append(
            f"The machine-learning model gives a fraud probability of {p_ml:.0%}: the wording {verdict} postings "
            f"in its training data (model {model.version})."
        )
        if ml["fraud_terms"]:
            terms = ", ".join(f"'{t['term']}'" for t in ml["fraud_terms"][:5])
            explanation.append(f"Words that pushed the model towards 'fraudulent': {terms}.")
        if ml["known_terms"] < 15:
            explanation.append("The posting is very short, so the model has little text to judge and its estimate is less reliable.")
    else:
        explanation.append("The machine-learning model is not loaded, so this score is based on rule-based checks only.")
    if indicators:
        cats = sorted({labels.get(i.category, i.category) for i in indicators})
        explanation.append(f"{len(indicators)} rule-based warning sign(s) detected across: {', '.join(cats)}.")
    else:
        explanation.append("No rule-based warning signs were detected in the text provided.")
    for ind in indicators:
        explanation.append(f"{ind.rule_name}: {ind.explanation}")

    # ---- recommendations
    recs: list[str] = []
    seen_cats = []
    for ind in indicators:
        if ind.category not in seen_cats:
            seen_cats.append(ind.category)
            recs.append(CATEGORY_ADVICE.get(ind.category, ind.recommended_action))
    if level == "HIGH":
        recs.insert(0, "Treat this opportunity as likely unsafe. Do not pay money or share personal documents.")
        recs.append("If you have already paid or shared details, report it at cybercrime.gov.in or call 1930 immediately.")
    elif level == "MEDIUM":
        recs.insert(0, "Proceed with caution and verify the company and recruiter independently before continuing.")
    else:
        recs.insert(0, "No major red flags found, but still verify the company through its official website before sharing documents.")
    recs.append("Never pay to get a job, and never share OTPs, passwords or bank PINs with anyone.")

    def _pick(cats):
        return [i for i in indicators if i.category in cats]

    return AnalysisResult(
        scan_type=req.scan_type,
        job_title=job_title[:255],
        company_name=(req.company_name or company)[:255],
        risk_score=score,
        risk_level=level,
        ml_probability=round(p_ml, 4) if p_ml is not None else None,
        prediction=(ml["prediction"] if ml else "UNAVAILABLE"),
        model_version=model.version,
        model_available=model.available,
        detected_indicators=indicators,
        suspicious_phrases=phrases,
        explanation=explanation,
        recommendations=recs,
        recruiter_warnings=_pick(RECRUITER_CATS | {"company"}),
        salary_warnings=_pick(SALARY_CATS),
        application_warnings=_pick(APPLICATION_CATS),
        company_credibility=engine.credibility_signals(posting),
        score_breakdown=ScoreBreakdown(**scored["breakdown"]),
        evidence_note=EVIDENCE_NOTE,
        disclaimer=DISCLAIMER,
        ml_fraud_terms=(ml["fraud_terms"] if ml else []),
        ml_genuine_terms=(ml["genuine_terms"] if ml else []),
    )


def analyze_posting(req: AnalyzeRequest, db: Session | None = None, scan_type: str | None = None) -> AnalysisResult:
    result = run_analysis(req)
    # Public demo: never persist visitors' text (pages stay read-only over local data).
    if db is not None and req.save and os.getenv("PUBLIC_DEMO") != "1":
        from app.database import crud

        record = crud.create_analysis(db, req, result, scan_type=scan_type or req.scan_type)
        result.id = record.id
        result.created_at = record.created_at
        result.scan_type = record.scan_type
    return result

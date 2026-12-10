"""COPY of intel/schema.py (kept identical; checked by tests/test_scamtrail.py). ScamTrail label schema, validators and grounding check.

Single source of truth for: training-data QC, evaluation parsing and (copied at integration
time) backend validation. Pure standard library so it runs anywhere.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field

SCHEMA_VERSION = "1.1"  # 1.1: scam_family must be a single string (prompt frozen before any B/C test run)

ARTIFACT_TYPES = ("job_post", "chat", "offer_letter", "email", "sms")
VERDICTS = ("likely_scam", "suspicious", "likely_legit", "insufficient_info")
POSITIVE_VERDICTS = ("likely_scam", "suspicious")
STAGES = ("advert", "first_contact", "screening", "offer", "payment_or_data_request", "post_payment")
LANGUAGES = ("en", "hinglish", "hi")
SCAM_FAMILIES = (
    "advance_fee", "fake_internship_certificate", "brand_impersonation", "data_harvesting",
    "overseas_visa", "task_scam", "none",
)
# Held out of ALL training data; used only for the unseen-family test.
HELD_OUT_FAMILIES = ("task_scam",)
TACTICS = (
    "fee_or_deposit",           # registration / training / kit / security deposit
    "personal_payment_channel",  # personal UPI, wallet, crypto
    "identity_data_request",     # Aadhaar, PAN, bank, OTP
    "unrealistic_pay",           # salary / earnings out of line with role
    "no_real_selection",         # no interview, guaranteed selection
    "urgency",                   # deadlines, seat-will-lapse pressure
    "channel_shift",             # move to WhatsApp / Telegram / personal number
    "unverifiable_identity",     # free-mail domain, vague company, no address
    "task_topup",                # pay/top-up to unlock tasks or withdraw earnings
    "certificate_for_money",     # pay for internship certificate
    "vague_role",                # no concrete duties / requirements
)
REQUIRED_KEYS = ("verdict", "risk_score", "stage", "tactics", "scam_family", "language", "explanation", "next_safe_action")

SYSTEM_PROMPT = (
    "You are ScamTrail, a recruitment-fraud analyst for students and job seekers in India and worldwide. "
    "Analyse ONLY the artifact provided (job post, recruiter chat, offer letter, email or SMS). "
    "Return ONLY one JSON object with keys: verdict, risk_score, stage, tactics, scam_family, language, "
    "explanation, next_safe_action. "
    f"verdict is one of {list(VERDICTS)}. risk_score is an integer 0-100. stage is one of {list(STAGES)}. "
    f"tactics is a list of objects {{\"tactic\": one of {list(TACTICS)}, \"evidence\": exact quote}}; every evidence "
    "string MUST be copied verbatim from the artifact. "
    f"scam_family is ONE string from {list(SCAM_FAMILIES)} (use none when not a scam). language is one of {list(LANGUAGES)}. "
    "explanation: 2-3 plain sentences in the artifact's language. next_safe_action: one concrete step. "
    "If the artifact is too short or ambiguous to judge, use verdict insufficient_info and say what to verify. "
    "Never invent facts about companies."
)


def user_message(artifact_type: str, artifact: str) -> str:
    """The ONE input format used for SFT training rows, system B and system C (no separate system role,
    because AutoScientist's chat template for prompt/completion rows is not documented)."""
    return f"{SYSTEM_PROMPT}\n\n{build_prompt(artifact_type, artifact)}"


def build_prompt(artifact_type: str, artifact: str) -> str:
    """User-turn text given to every model (B and C) and used as the SFT prompt."""
    if artifact_type not in ARTIFACT_TYPES:
        raise ValueError(f"unknown artifact_type {artifact_type!r}")
    return f"ARTIFACT_TYPE: {artifact_type}\nARTIFACT:\n{artifact.strip()}"


# ---------------------------------------------------------------- grounding
_WS = re.compile(r"\s+")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def _norm(s: str) -> str:
    """Normalisation used ONLY for grounding: NFKC, unify quotes/dashes, collapse whitespace, casefold."""
    s = unicodedata.normalize("NFKC", s).translate(_QUOTES)
    return _WS.sub(" ", s).strip().casefold()


MIN_EVIDENCE_CHARS = 4


def is_grounded(evidence: str, artifact: str) -> bool:
    ev = _norm(evidence or "")
    return len(ev) >= MIN_EVIDENCE_CHARS and ev in _norm(artifact)


# ---------------------------------------------------------------- parsing
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def extract_json(text: str) -> dict | None:
    """Parse model output: strip code fences, take the outermost {...}. Returns None if invalid."""
    if not text:
        return None
    t = _FENCE.sub("", text.strip())
    start, end = t.find("{"), t.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        obj = json.loads(t[start:end + 1])
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


@dataclass
class Validation:
    ok: bool
    errors: list[str] = field(default_factory=list)
    grounded: int = 0
    ungrounded: int = 0

    @property
    def grounding_rate(self) -> float | None:
        n = self.grounded + self.ungrounded
        return self.grounded / n if n else None


def validate(obj: dict | None, artifact: str | None = None) -> Validation:
    """Schema check (+ grounding check when the artifact is given)."""
    if obj is None:
        return Validation(False, ["invalid_json"])
    errs: list[str] = []
    for k in REQUIRED_KEYS:
        if k not in obj:
            errs.append(f"missing:{k}")
    if obj.get("verdict") not in VERDICTS:
        errs.append("bad:verdict")
    rs = obj.get("risk_score")
    if not (isinstance(rs, int) and not isinstance(rs, bool) and 0 <= rs <= 100):
        errs.append("bad:risk_score")
    if obj.get("stage") not in STAGES:
        errs.append("bad:stage")
    if obj.get("scam_family") not in SCAM_FAMILIES:
        errs.append("bad:scam_family")
    if obj.get("language") not in LANGUAGES:
        errs.append("bad:language")
    for k in ("explanation", "next_safe_action"):
        if not isinstance(obj.get(k), str) or not obj.get(k, "").strip():
            errs.append(f"bad:{k}")
    g = u = 0
    tactics = obj.get("tactics")
    if not isinstance(tactics, list):
        errs.append("bad:tactics")
    else:
        for t in tactics:
            if not isinstance(t, dict) or t.get("tactic") not in TACTICS or not isinstance(t.get("evidence"), str):
                errs.append("bad:tactic_item")
                continue
            if artifact is not None:
                if is_grounded(t["evidence"], artifact):
                    g += 1
                else:
                    u += 1
    # Internal consistency
    v = obj.get("verdict")
    if v == "likely_legit" and obj.get("scam_family") not in (None, "none"):
        errs.append("inconsistent:legit_with_family")
    if v == "likely_scam" and obj.get("scam_family") == "none":
        errs.append("inconsistent:scam_without_family")
    return Validation(not errs, errs, g, u)


def strip_ungrounded(obj: dict, artifact: str) -> dict:
    """Product-side safety: drop tactics whose evidence is not in the input (never show invented reasons)."""
    out = dict(obj)
    out["tactics"] = [t for t in obj.get("tactics", []) if isinstance(t, dict) and is_grounded(t.get("evidence", ""), artifact)]
    return out


def is_positive(verdict: str, insufficient_as_positive: bool = False) -> bool:
    return verdict in POSITIVE_VERDICTS or (insufficient_as_positive and verdict == "insufficient_info")

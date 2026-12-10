"""Privacy helpers.

* Redact identity / financial numbers (Aadhaar, PAN, card, bank account, IFSC, OTP codes)
  from pasted job text BEFORE it is stored in the database.
* Mask recruiter contact details so stored data and exported reports do not expose
  private recruiter information.

Rule detection runs on the original text in memory; only redacted text is persisted.
"""
from __future__ import annotations

import re

_REDACTIONS: list[tuple[re.Pattern, str]] = [
    # Card numbers (13-19 digits, optional spaces/dashes) - check before Aadhaar
    (re.compile(r"\b(?:\d[ -]?){15,18}\d\b"), "[REDACTED-NUMBER]"),
    # Aadhaar: 12 digits, optionally grouped 4-4-4
    (re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b"), "[REDACTED-AADHAAR]"),
    # PAN: ABCDE1234F
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[REDACTED-PAN]"),
    # IFSC: ABCD0123456
    (re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"), "[REDACTED-IFSC]"),
    # OTP followed by a 4-8 digit code
    (re.compile(r"(?i)\b(otp|one[- ]time password|verification code)(\W{0,5})(\d{4,8})\b"), r"\1\2[REDACTED-OTP]"),
    # Bank account numbers when labelled
    (re.compile(r"(?i)\b(a/?c|account)(\s*(?:no\.?|number)?\s*[:#-]?\s*)(\d{9,18})\b"), r"\1\2[REDACTED-ACCOUNT]"),
]


def redact_sensitive(text: str | None) -> str:
    if not text:
        return ""
    out = text
    for pattern, repl in _REDACTIONS:
        out = pattern.sub(repl, out)
    return out


def mask_email(email: str | None) -> str:
    if not email or "@" not in email:
        return ""
    local, _, domain = email.strip().partition("@")
    if len(local) <= 1:
        masked = "*"
    else:
        masked = local[0] + "*" * min(len(local) - 1, 6)
    return f"{masked}@{domain.lower()}"


def mask_phone(phone: str | None) -> str:
    if not phone:
        return ""
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 4:
        return "*" * len(digits)
    return "*" * (len(digits) - 4) + digits[-4:]


def email_domain(email: str | None) -> str:
    if not email or "@" not in email:
        return ""
    return email.strip().rsplit("@", 1)[1].lower()

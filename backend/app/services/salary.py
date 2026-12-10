"""Extract salary / earnings claims from free text and normalise to monthly INR."""
from __future__ import annotations

import re
from dataclasses import dataclass

_MULT = {
    "k": 1_000, "thousand": 1_000,
    "l": 100_000, "lakh": 100_000, "lakhs": 100_000, "lac": 100_000, "lacs": 100_000,
    "cr": 10_000_000, "crore": 10_000_000, "crores": 10_000_000,
}

_PERIOD_PATTERNS = [
    ("hour", re.compile(r"^\s*(?:/|per|an?|every|each)?\s*(?:hour|hr)s?\b|^\s*hourly\b", re.I)),
    ("day", re.compile(r"^\s*(?:/|per|a|every|each)?\s*day\b|^\s*daily\b|^\s*/\s*d\b", re.I)),
    ("week", re.compile(r"^\s*(?:/|per|a|every|each)?\s*week\b|^\s*weekly\b|^\s*/\s*wk\b", re.I)),
    ("month", re.compile(r"^\s*(?:/|per|a|every|each)?\s*(?:month|mon|mo)\b|^\s*monthly\b|^\s*(?:pm|p\.m\.)\b", re.I)),
    ("year", re.compile(r"^\s*(?:/|per|a|every|each)?\s*(?:annum|year|yr)\b|^\s*(?:yearly|annually|annual|pa|p\.a\.|lpa|ctc)\b", re.I)),
]

# ₹ 25,000 | Rs. 25k | INR 3.5 lakh | $500
_CURRENCY_AMOUNT = re.compile(
    r"(?P<cur>₹|rs\.?|inr|rupees|\$|usd)\s?(?P<num>\d[\d,]*(?:\.\d+)?)\s*(?P<mult>k|thousand|lakhs?|lacs?|l|cr|crores?)?\b",
    re.I,
)
# 25,000 rupees | 25000/- | 12 LPA | 3.5 lakh per annum
_SUFFIX_AMOUNT = re.compile(
    r"(?P<num>\d[\d,]*(?:\.\d+)?)\s*(?P<mult>k|thousand|lakhs?|lacs?|l|cr|crores?)?\s*(?P<cur>rupees|/-|inr|lpa|l\.p\.a\.?)",
    re.I,
)


@dataclass
class SalaryClaim:
    text: str
    amount_inr: float
    period: str          # hour/day/week/month/year
    monthly_inr: float


_RANGE_RE = re.compile(r"^\s*(?:-|–|to)\s*(?:₹|rs\.?|inr|\$|usd)?\s?\d[\d,]*(?:\.\d+)?\s*(?:k|thousand|lakhs?|lacs?|l)?\b", re.I)
_HEAD_MONTH = re.compile(r"\b(stipend|monthly|per month|a month)\b[^.\n]{0,15}$", re.I)
_HEAD_YEAR = re.compile(r"\b(per annum|annual|annually|yearly|ctc|package)\b[^.\n]{0,15}$", re.I)


def _period_after(text: str, end: int) -> str | None:
    tail = text[end:end + 40]
    rng = _RANGE_RE.match(tail)
    if rng:  # "₹25,000 - ₹32,000 per month": first amount shares the range's period
        tail = tail[rng.end():]
    tail = tail[:25]
    for name, pat in _PERIOD_PATTERNS:
        if pat.search(tail):
            return name
    return None


def extract_salary_claims(text: str, cfg: dict) -> list[SalaryClaim]:
    if not text:
        return []
    usd = float(cfg.get("usd_to_inr", 85))
    days = float(cfg.get("working_days_per_month", 26))
    hours = float(cfg.get("working_hours_per_day", 8))
    claims: list[SalaryClaim] = []
    seen_spans: list[tuple[int, int]] = []

    for regex in (_CURRENCY_AMOUNT, _SUFFIX_AMOUNT):
        for m in regex.finditer(text):
            if any(s <= m.start() < e for s, e in seen_spans):
                continue
            try:
                num = float(m.group("num").replace(",", ""))
            except ValueError:
                continue
            mult = (m.group("mult") or "").lower()
            cur = (m.group("cur") or "").lower()
            num *= _MULT.get(mult, 1)
            if cur in ("$", "usd"):
                num *= usd
            is_lpa = cur.startswith("lpa") or cur.startswith("l.p.a")
            if is_lpa and num < 1000:  # "12 LPA" -> 12 lakh per year
                num *= 100_000
            if num < 100:  # too small to be a salary (e.g. "Rs 5 per form" is task pay)
                continue
            period = "year" if is_lpa else _period_after(text, m.end())
            if period is None:
                # Look backwards for "per month salary of ₹..." style phrasing
                head = text[max(0, m.start() - 30):m.start()]
                if _HEAD_YEAR.search(head):
                    period = "year"
                else:
                    period = "month"  # "stipend"/"monthly" or an unlabelled salary
            monthly = {
                "hour": num * hours * days,
                "day": num * days,
                "week": num * 4.33,
                "month": num,
                "year": num / 12,
            }[period]
            seen_spans.append((m.start(), m.end()))
            snippet = text[m.start():min(len(text), m.end() + 15)].strip()
            claims.append(SalaryClaim(snippet, num, period, monthly))
    return claims

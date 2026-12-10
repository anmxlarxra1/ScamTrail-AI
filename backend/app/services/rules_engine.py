"""Configurable, explainable rule-based fraud detection engine (India-focused).

Rules are loaded from app/config/fraud_rules.json. Every match returns the rule id, name,
category, severity, weight, the matched text (with sentence context), a plain-English
explanation and a recommended action.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from app.core.privacy import email_domain
from app.services.salary import extract_salary_claims

log = logging.getLogger(__name__)

FREE_EMAIL_DOMAINS = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.in", "yahoo.in", "ymail.com", "hotmail.com",
    "outlook.com", "live.com", "msn.com", "rediffmail.com", "aol.com", "icloud.com", "me.com",
    "protonmail.com", "proton.me", "zoho.com", "zohomail.in", "gmx.com", "mail.com", "yandex.com",
}
URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "goo.gl", "t.co", "cutt.ly", "rb.gy", "is.gd", "shorturl.at", "ow.ly",
    "tiny.cc", "rebrand.ly", "t.ly", "s.id", "shorte.st", "adf.ly", "bitly.com", "linktr.ee", "forms.gle",
}
FREE_HOSTS = (
    "blogspot.", "wixsite.com", "weebly.com", "wordpress.com", "sites.google.com", "000webhostapp.com",
    "godaddysites.com", "carrd.co", "webflow.io", "github.io", "netlify.app", "vercel.app", "glitch.me",
)
SUSPICIOUS_TLDS = (".xyz", ".top", ".click", ".loan", ".work", ".buzz", ".tk", ".ml", ".ga", ".cf", ".gq", ".icu", ".monster", ".rest")
TRUSTED_JOB_DOMAINS = (
    "linkedin.com", "naukri.com", "indeed.com", "indeed.co.in", "internshala.com", "glassdoor.com",
    "glassdoor.co.in", "foundit.in", "monster.com", "wellfound.com", "unstop.com", "instahyre.com",
    "lever.co", "greenhouse.io", "myworkdayjobs.com", "workday.com", "smartrecruiters.com", "ashbyhq.com",
    "icims.com", "taleo.net", "successfactors.com", "hirist.tech", "cutshort.io", "apna.co", "shine.com",
    "freshersworld.com", "ncs.gov.in",
)
NEGATION_RE = re.compile(
    r"\b(no|not|never|don'?t|do not|doesn'?t|does not|won'?t|will not|without|zero|free of|nor|neither|avoid|beware|warning|cannot|can'?t)\b[^.\n]{0,30}$",
    re.I,
)
ENTRY_LEVEL_RE = re.compile(
    r"\b(intern|internship|fresher|freshers|entry[- ]level|no experience|0\s*(-|to)\s*1 years?|0 years?|trainee|students?|graduates? welcome|any graduate|10th|12th pass)\b",
    re.I,
)
INTERN_RE = re.compile(r"\b(intern|internship|stipend)\b", re.I)
SENIOR_RE = re.compile(r"\b(senior|sr\.?|lead|principal|manager|director|head of|architect|vp|cxo|cto|\d{2}\+? years)\b", re.I)
EASY_WORK_RE = re.compile(
    r"\b(work from home|wfh|part[- ]time|from (your )?home|data entry|typing|copy[- ]paste|form filling|online tasks?|simple tasks?|mobile|smartphone)\b",
    re.I,
)
URL_IN_TEXT_RE = re.compile(r"(https?://[^\s<>\"')]+|www\.[^\s<>\"')]+|\b[\w-]+(?:\.[\w-]+)*\.(?:ly|gl|co|xyz|top|click|link)/[^\s<>\"')]+)", re.I)
EMAIL_IN_TEXT_RE = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
COMPANY_IN_TEXT_RE = re.compile(r"\b(company|employer|organi[sz]ation)\s*(name)?\s*[:\-]\s*([A-Z][\w&.,' -]{2,60})", re.I)
EMPTY_FEE_RE = re.compile(r"^\s*(0|0\.0+|nil|none|no|na|n/a|free|not applicable|no fee|zero|-)?\s*$", re.I)
NO_INTERVIEW_FIELD_RE = re.compile(r"^\s*(none|no|nil|na|n/a|direct( joining| selection)?|no interview|not required|instant|-)\s*$", re.I)


@dataclass
class Rule:
    id: str
    name: str
    category: str
    severity: str
    weight: float
    description: str
    explanation: str
    recommendation: str
    patterns: list[str] = field(default_factory=list)
    enabled: bool = True
    negatable: bool = False
    check: str | None = None
    compiled: list[re.Pattern] = field(default_factory=list, repr=False)


@dataclass
class Match:
    rule_id: str
    rule_name: str
    category: str
    severity: str
    risk_weight: float
    matched_text: str
    explanation: str
    recommended_action: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PostingInput:
    """Everything the engine may look at. `full_text` is all free text joined together."""
    full_text: str
    job_title: str = ""
    company_name: str = ""
    company_website: str = ""
    recruiter_email: str = ""
    salary_offered: str = ""
    experience_required: str = ""
    employment_type: str = ""
    application_fee: str = ""
    interview_process: str = ""
    application_url: str = ""
    scan_type: str = "quick"


def _sentence_context(text: str, start: int, end: int, max_len: int = 220) -> str:
    """Return the sentence that contains text[start:end]."""
    left = max(text.rfind(ch, 0, start) for ch in ".!?\n")
    left = 0 if left < 0 else left + 1
    rights = [i for i in (text.find(ch, end) for ch in ".!?\n") if i != -1]
    right = min(rights) + 1 if rights else len(text)
    snippet = " ".join(text[left:right].split())
    if len(snippet) > max_len:
        mid = text[start:end]
        s = max(0, start - 80)
        snippet = ("..." if s > 0 else "") + " ".join(text[s:end + 80].split()) + "..."
        if mid not in snippet:
            snippet = mid
    return snippet.strip()


def _domain(url: str) -> str:
    if not url:
        return ""
    u = url.strip()
    if not re.match(r"^https?://", u, re.I):
        u = "http://" + u
    host = (urlparse(u).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _base_domain(host: str) -> str:
    parts = host.split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "com", "org", "net", "gov", "ac", "edu") and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


class RulesEngine:
    def __init__(self, rules_path: str | Path, scoring_cfg: dict):
        self.rules_path = Path(rules_path)
        self.scoring_cfg = scoring_cfg
        self.rules: list[Rule] = []
        self.reload()

    def reload(self) -> None:
        with open(self.rules_path, encoding="utf-8") as f:
            data = json.load(f)
        rules = []
        for r in data["rules"]:
            rule = Rule(
                id=r["id"], name=r["name"], category=r["category"], severity=r["severity"],
                weight=float(r["weight"]), description=r.get("description", ""),
                explanation=r.get("explanation", ""), recommendation=r.get("recommendation", ""),
                patterns=r.get("patterns", []), enabled=r.get("enabled", True),
                negatable=r.get("negatable", False), check=r.get("check"),
            )
            if not 0 <= rule.weight <= 1:
                raise ValueError(f"Rule {rule.id}: weight must be between 0 and 1")
            rule.compiled = [re.compile(p, re.IGNORECASE) for p in rule.patterns]
            rules.append(rule)
        self.rules = rules
        log.info("Loaded %d fraud rules (%d enabled)", len(rules), sum(r.enabled for r in rules))

    # ------------------------------------------------------------------ helpers
    def _match(self, rule: Rule, text: str) -> str | None:
        for pat in rule.compiled:
            for m in pat.finditer(text):
                if rule.negatable:
                    before = text[max(0, m.start() - 45):m.start()]
                    if NEGATION_RE.search(before) or NEGATION_RE.search(m.group(0)[:20] + "$"):
                        continue
                return _sentence_context(text, m.start(), m.end())
        return None

    def _make(self, rule: Rule, matched: str, extra: str = "") -> Match:
        expl = rule.explanation + (f" {extra}" if extra else "")
        return Match(rule.id, rule.name, rule.category, rule.severity, rule.weight,
                     matched[:400], expl, rule.recommendation)

    # ------------------------------------------------------------- custom checks
    def _check_application_fee_field(self, p: PostingInput) -> tuple[str, str] | None:
        if p.application_fee and not EMPTY_FEE_RE.match(p.application_fee):
            return f"Application fee: {p.application_fee}", "You entered this fee in the Application Fee field."
        return None

    def _check_interview_field(self, p: PostingInput) -> tuple[str, str] | None:
        if p.scan_type == "detailed" and p.interview_process and NO_INTERVIEW_FIELD_RE.match(p.interview_process):
            return f"Interview process: {p.interview_process}", ""
        return None

    def _salary_claims(self, p: PostingInput):
        cfg = self.scoring_cfg.get("salary", {})
        text = "\n".join(x for x in (p.salary_offered, p.full_text) if x)
        return extract_salary_claims(text, cfg), cfg

    def _check_salary_unrealistic(self, p: PostingInput) -> tuple[str, str] | None:
        claims, cfg = self._salary_claims(p)
        if not claims:
            return None
        context = " ".join([p.job_title, p.experience_required, p.full_text[:3000]])
        senior = bool(SENIOR_RE.search(p.job_title + " " + p.experience_required))
        easy = bool(EASY_WORK_RE.search(context))
        for c in claims:
            if c.monthly_inr >= cfg.get("unrealistic_monthly_inr", 300000) and not senior:
                return c.text, f"That works out to roughly ₹{c.monthly_inr:,.0f} per month."
            if c.period in ("hour", "day", "week") and easy and c.monthly_inr >= cfg.get("easy_money_monthly_inr", 40000):
                return c.text, f"Paid per {c.period}, that is about ₹{c.monthly_inr:,.0f} per month for simple remote work."
        return None

    def _check_salary_entry_level(self, p: PostingInput) -> tuple[str, str] | None:
        claims, cfg = self._salary_claims(p)
        if not claims:
            return None
        context = " ".join([p.job_title, p.experience_required, p.employment_type, p.full_text[:3000]])
        if not ENTRY_LEVEL_RE.search(context) or SENIOR_RE.search(p.job_title + " " + p.experience_required):
            return None
        is_intern = bool(INTERN_RE.search(p.job_title + " " + p.employment_type + " " + p.full_text[:1500]))
        limit = cfg.get("internship_monthly_inr", 80000) if is_intern else cfg.get("entry_level_monthly_inr", 150000)
        for c in claims:
            if c.monthly_inr >= limit:
                role = "an internship" if is_intern else "an entry-level role"
                return c.text, f"About ₹{c.monthly_inr:,.0f} per month for {role}."
        return None

    def _check_personal_email(self, p: PostingInput) -> tuple[str, str] | None:
        emails = [p.recruiter_email] if p.recruiter_email else []
        emails += EMAIL_IN_TEXT_RE.findall(p.full_text)
        for e in emails:
            d = email_domain(e)
            if d in FREE_EMAIL_DOMAINS:
                shown = "@" + d
                extra = ""
                site = _domain(p.company_website)
                if site:
                    extra = f"The company website is {site}, but the recruiter writes from {shown}."
                return f"Recruiter email domain: {shown}", extra
        return None

    def _check_vague_company(self, p: PostingInput) -> tuple[str, str] | None:
        named = bool(p.company_name) or bool(COMPANY_IN_TEXT_RE.search(p.full_text))
        has_site = bool(p.company_website) or bool(URL_IN_TEXT_RE.search(p.full_text))
        if not named and not has_site:
            return "No company name or website found in the posting.", ""
        return None

    def _check_suspicious_url(self, p: PostingInput) -> tuple[str, str] | None:
        urls = [u for u in (p.application_url, p.company_website) if u]
        urls += URL_IN_TEXT_RE.findall(p.full_text)
        company_base = _base_domain(_domain(p.company_website)) if p.company_website else ""
        for url in urls:
            host = _domain(url)
            if not host:
                continue
            base = _base_domain(host)
            if host in URL_SHORTENERS or base in URL_SHORTENERS:
                return url, f"'{host}' is a link shortener / form link that hides the real destination."
            if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", host):
                return url, "The link points to a raw IP address instead of a company domain."
            if any(f in host for f in FREE_HOSTS):
                return url, f"'{host}' is a free website builder, which anyone can create in minutes."
            if host.endswith(SUSPICIOUS_TLDS):
                return url, f"The domain ending of '{host}' is frequently abused for scams."
            if url.lower().startswith("http://"):
                return url, "The link is not secured with HTTPS."
        if p.application_url and company_base:
            app_base = _base_domain(_domain(p.application_url))
            trusted = any(app_base == t or app_base.endswith("." + t) for t in TRUSTED_JOB_DOMAINS)
            if app_base and app_base != company_base and not trusted:
                return p.application_url, (
                    f"The application link ({app_base}) does not match the company website ({company_base}) "
                    "and is not a recognised job portal."
                )
        return None

    # ------------------------------------------------------------------- public
    def evaluate(self, p: PostingInput) -> list[Match]:
        text = p.full_text or ""
        results: list[Match] = []
        for rule in self.rules:
            if not rule.enabled:
                continue
            hit: tuple[str, str] | None = None
            if rule.check:
                fn = getattr(self, f"_check_{rule.check}", None)
                if fn is None:
                    log.warning("Rule %s references unknown check %s", rule.id, rule.check)
                else:
                    hit = fn(p)
            if hit is None and rule.compiled:
                m = self._match(rule, text)
                if m:
                    hit = (m, "")
            if hit:
                results.append(self._make(rule, hit[0], hit[1]))
        return results

    def credibility_signals(self, p: PostingInput) -> list[dict]:
        """Positive/neutral signals. Informational only: they never lower the score."""
        sig: list[dict] = []
        site = _domain(p.company_website)
        mail = email_domain(p.recruiter_email)
        if p.company_name:
            sig.append({"signal": "Company name provided", "positive": True,
                        "detail": f"The posting names the employer ({p.company_name}), so it can be verified."})
        else:
            sig.append({"signal": "No company name", "positive": False,
                        "detail": "The employer is not clearly named."})
        if site:
            sig.append({"signal": "Company website provided", "positive": True,
                        "detail": f"Website: {site}. Check that it is the company's real, established domain."})
        if mail and site and _base_domain(mail) == _base_domain(site):
            sig.append({"signal": "Recruiter email matches company domain", "positive": True,
                        "detail": "The recruiter writes from the same domain as the company website."})
        if p.application_url:
            app = _base_domain(_domain(p.application_url))
            if any(app == t or app.endswith("." + t) for t in TRUSTED_JOB_DOMAINS):
                sig.append({"signal": "Recognised job portal / ATS", "positive": True,
                            "detail": f"Applications go through {app}, a recognised hiring platform."})
        if re.search(r"\b(technical|hr|coding|aptitude|panel|final) (interview|round|test|assessment)\b|\binterview rounds?\b",
                     p.interview_process + " " + p.full_text, re.I):
            sig.append({"signal": "Structured interview process described", "positive": True,
                        "detail": "A multi-step selection process is typical of genuine employers."})
        if re.search(r"\b(no|never|do not|don't)\b[^.\n]{0,30}\b(fee|charge|payment|money)\b", p.full_text, re.I):
            sig.append({"signal": "States that no fee is charged", "positive": True,
                        "detail": "The posting explicitly says candidates are not charged. Still confirm this independently."})
        return sig

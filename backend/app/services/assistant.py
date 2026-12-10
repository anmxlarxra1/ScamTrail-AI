"""AI Assistant for recruitment-safety questions.

* If ANTHROPIC_API_KEY or OPENAI_API_KEY is configured, questions go to that LLM (mode="llm").
* Otherwise a local, rule-based knowledge base answers (mode="local"). The UI always shows
  which mode produced the answer, so nobody is misled into thinking an LLM is running.
"""
from __future__ import annotations

import logging
import re

import httpx

from app.core.config import get_settings

log = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are ScamShield Assistant, a recruitment-safety helper for students and job seekers in India. "
    "Answer questions about job and internship scams clearly and practically, in short paragraphs or bullet points. "
    "Key facts: genuine employers do not charge registration, training, deposit or kit fees; never share OTPs, "
    "PINs or passwords; verify companies on mca.gov.in, LinkedIn and official careers pages; report fraud at "
    "cybercrime.gov.in or call the 1930 helpline. Be honest about uncertainty and do not claim to verify specific "
    "companies. Keep answers under 200 words."
)

KNOWLEDGE_BASE: list[dict] = [
    {
        "id": "fees", "title": "Registration or other fees",
        "keywords": ["registration", "fee", "fees", "pay", "payment", "charge", "charges", "money", "deposit", "refundable", "processing"],
        "answer": (
            "**Yes, asking for a registration fee is a major red flag.**\n\n"
            "Legitimate employers and most reputable placement agencies do not charge candidates to apply, "
            "interview or join. Common disguises include *registration fee, processing fee, refundable security deposit, "
            "ID-card charges, training fee* and *laptop or kit charges*.\n\n"
            "- Do not pay, even small amounts like ₹99 or ₹499; scammers often escalate later.\n"
            "- 'Refundable' deposits are rarely refunded.\n"
            "- If you already paid, call **1930** and file a complaint at **cybercrime.gov.in** quickly, and inform your bank."
        ),
    },
    {
        "id": "verify_recruiter", "title": "Verifying a recruiter",
        "keywords": ["verify", "recruiter", "hr", "genuine", "real", "check", "linkedin", "identity", "legit", "authentic"],
        "answer": (
            "**How to verify a recruiter:**\n\n"
            "1. Search their name on LinkedIn and confirm they list the company as their current employer.\n"
            "2. Check the email domain: it should match the company's official website (name@company.com).\n"
            "3. Find the company's official careers page and confirm the job is listed there.\n"
            "4. Call the company's official number (from its website, not from the message) and ask HR to confirm.\n"
            "5. Be wary if they refuse video calls, only use WhatsApp or Telegram, or pressure you to decide quickly."
        ),
    },
    {
        "id": "no_interview", "title": "Offer letter without an interview",
        "keywords": ["offer", "letter", "interview", "without", "direct", "selected", "selection", "instant", "joining"],
        "answer": (
            "**An offer letter without any interview is highly suspicious.**\n\n"
            "Real employers assess candidates through tests, interviews or at least a detailed conversation. "
            "Fake offer letters are used to collect 'joining fees', documents or bank details.\n\n"
            "Check the letter for: a generic email address, spelling mistakes, no CIN or registered address, "
            "a salary far above market, and any request for payment. Confirm with the company's HR through official contacts."
        ),
    },
    {
        "id": "aadhaar", "title": "Sharing Aadhaar, PAN or bank details",
        "keywords": ["aadhaar", "aadhar", "pan", "bank", "account", "documents", "kyc", "share", "details", "id", "proof", "ifsc"],
        "answer": (
            "**Do not share Aadhaar, PAN or bank details before the employer is verified and you have a formal offer.**\n\n"
            "Genuine companies collect KYC during onboarding, through an official HR portal or company email. "
            "Even then:\n\n"
            "- Use a **masked Aadhaar** (only the last 4 digits visible), downloadable from the UIDAI website.\n"
            "- Write the purpose and date across photocopies, e.g. *'For employment verification at X only'*.\n"
            "- Never share OTPs, UPI PIN, ATM PIN, CVV or net-banking passwords; no employer needs them."
        ),
    },
    {
        "id": "website", "title": "Verifying a company website",
        "keywords": ["website", "domain", "site", "url", "link", "whois", "company", "official", "careers"],
        "answer": (
            "**How to check a company's website:**\n\n"
            "- Look up the domain's age with a WHOIS lookup; scam sites are often only weeks old.\n"
            "- Make sure the job link is on the company's own domain or a known portal (LinkedIn, Naukri, Internshala).\n"
            "- Watch for look-alike spellings (e.g. *infosys-careers.co* instead of *infosys.com*) and shortened links (bit.ly).\n"
            "- Search the company on **mca.gov.in** (MCA21) for its CIN and registered address.\n"
            "- Check reviews on Glassdoor or AmbitionBox, and that its office exists on Google Maps."
        ),
    },
    {
        "id": "otp", "title": "OTP requests",
        "keywords": ["otp", "code", "verification", "one-time", "password", "pin"],
        "answer": (
            "**Never share an OTP with a recruiter or anyone else.**\n\n"
            "An OTP authorises bank transactions, UPI payments, SIM changes or account logins. A recruiter asking for "
            "an OTP 'to verify your profile' is trying to take over an account or make a payment from it. Block the contact "
            "and report the number at **cybercrime.gov.in** or via the **Sanchar Saathi Chakshu** service."
        ),
    },
    {
        "id": "task_scam", "title": "WhatsApp / Telegram task scams",
        "keywords": ["whatsapp", "telegram", "task", "tasks", "youtube", "like", "likes", "review", "rating", "part", "time", "daily", "prepaid"],
        "answer": (
            "**'Earn ₹3,000 daily by liking YouTube videos or rating hotels' is a well-known task scam.**\n\n"
            "How it works: you get small payouts at first to build trust, then you are added to a Telegram group and asked "
            "to pay for 'prepaid' or 'merchant' tasks with promised high returns. Withdrawals get blocked and more deposits are demanded.\n\n"
            "Do not join such groups, never deposit money to unlock tasks, and report the numbers at cybercrime.gov.in."
        ),
    },
    {
        "id": "scammed", "title": "What to do if you've been scammed",
        "keywords": ["scammed", "lost", "cheated", "fraud", "report", "complaint", "police", "already", "paid", "help", "victim", "1930"],
        "answer": (
            "**If you have paid money or shared details, act quickly:**\n\n"
            "1. Call the **National Cyber Crime Helpline 1930** immediately; fast reporting improves the chances of freezing funds.\n"
            "2. File a complaint at **cybercrime.gov.in** with screenshots, UPI transaction IDs, numbers and emails.\n"
            "3. Contact your bank to block or reverse transactions, and change passwords and UPI PIN.\n"
            "4. If you shared Aadhaar, lock your biometrics on the UIDAI website or mAadhaar app.\n"
            "5. Warn others and report the posting to the job portal."
        ),
    },
    {
        "id": "salary", "title": "Unrealistic salaries",
        "keywords": ["salary", "high", "unrealistic", "lakh", "lakhs", "stipend", "package", "lpa", "earn", "income", "fresher"],
        "answer": (
            "**A salary far above market for the role is a common lure.**\n\n"
            "Compare the offer with the same role and city on Naukri, LinkedIn Salary, Glassdoor or AmbitionBox. "
            "Examples of red flags: ₹50,000+/month for data entry, ₹1 lakh+/month for freshers with 'no interview', or 'earn lakhs from home'. "
            "Some top companies do pay freshers well, but they always run rigorous, multi-round selection processes."
        ),
    },
    {
        "id": "certificate", "title": "Paid internship certificates",
        "keywords": ["certificate", "internship", "intern", "experience", "letter", "training", "course"],
        "answer": (
            "**Be cautious of internships that sell certificates or charge 'training fees'.**\n\n"
            "Many fake internships promise a certificate and 'letter of recommendation' in exchange for a fee, with little or no real work. "
            "Recruiters value what you actually built and learned, not paid certificates. Prefer internships with real projects, mentors, "
            "and listings on trusted platforms; check reviews from previous interns."
        ),
    },
    {
        "id": "gmail", "title": "Recruiters using Gmail",
        "keywords": ["gmail", "yahoo", "email", "mail", "outlook", "hotmail", "address"],
        "answer": (
            "**A Gmail or Yahoo recruiter address is a warning sign, but not proof of fraud.**\n\n"
            "Large companies almost always recruit from their own domain. Small startups and independent consultants sometimes use free email. "
            "Ask the recruiter to email you from an official address, or confirm their role with the company directly. Be especially careful "
            "if a free email claims to represent a big brand such as TCS, Amazon or Google."
        ),
    },
    {
        "id": "mca", "title": "Checking company registration",
        "keywords": ["registered", "registration", "mca", "cin", "gst", "legal", "exists", "incorporated", "company"],
        "answer": (
            "**To check that an Indian company is registered:**\n\n"
            "- Search the company name on **mca.gov.in** (MCA21, 'Check company or LLP name' / master data) to find its CIN and status.\n"
            "- Verify the GSTIN on the GST portal if one is quoted.\n"
            "- Make sure the registered address and directors match what the recruiter claims.\n\n"
            "A registered company can still be impersonated, so also confirm the job through official contacts."
        ),
    },
    {
        "id": "score", "title": "How ScamShield's risk score works",
        "keywords": ["score", "scamshield", "model", "risk", "accuracy", "how", "works", "ai", "ml", "algorithm"],
        "answer": (
            "**ScamShield combines two kinds of evidence:**\n\n"
            "1. A **TF-IDF + Logistic Regression** model trained on the public EMSCAD dataset of 17,880 real labelled postings, which "
            "estimates how much the wording resembles fraudulent postings.\n"
            "2. **20 configurable rules** for India-specific red flags (fees, OTP or Aadhaar requests, UPI payments, task scams...).\n\n"
            "They are combined with a transparent formula into a 0–100 score (LOW < 30, MEDIUM 30–59, HIGH ≥ 60). The score is an estimate, "
            "not proof: always verify independently. See the About & Methodology page for details and model limitations."
        ),
    },
    {
        "id": "wfh", "title": "Safe work-from-home jobs",
        "keywords": ["work", "home", "wfh", "remote", "online", "safe", "legit", "freelance"],
        "answer": (
            "**Genuine remote jobs exist, but follow these checks:**\n\n"
            "- Use trusted platforms (LinkedIn, Naukri, Internshala, Wellfound, Upwork with escrow).\n"
            "- Real remote roles need actual skills and a proper interview; 'no skills needed, earn daily' is a warning sign.\n"
            "- Never pay for kits, software or 'activation'.\n"
            "- Payment should come from the employer, never the other way round."
        ),
    },
]

FALLBACK = (
    "I'm the local ScamShield assistant (no LLM configured), so I answer from a built-in safety knowledge base. "
    "I couldn't match your question to a topic. Try asking about:\n\n"
    "- registration or deposit fees\n- verifying a recruiter or company website\n- offer letters without interviews\n"
    "- sharing Aadhaar, PAN, OTP or bank details\n- WhatsApp or Telegram task scams\n- what to do if you've been scammed\n\n"
    "You can also paste the job posting into the **Analyzer** for a full risk report."
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _local_answer(message: str) -> tuple[str, list[str]]:
    tokens = set(_TOKEN_RE.findall(message.lower()))
    if tokens & {"hi", "hello", "hey", "namaste"} and len(tokens) <= 3:
        return ("Hello! I can help you check whether a job or internship offer looks safe. Ask me about fees, "
                "verifying recruiters, offer letters, Aadhaar/OTP requests or what to do if you've been scammed."), []
    scored = []
    for item in KNOWLEDGE_BASE:
        score = sum(1 for k in item["keywords"] if k in tokens)
        if score:
            scored.append((score, item))
    if not scored:
        return FALLBACK, []
    scored.sort(key=lambda s: -s[0])
    best_score = scored[0][0]
    top = [it for sc, it in scored if sc == best_score][:1]
    # Add a second, closely related topic if it is also a strong match
    second = [it for sc, it in scored[1:2] if sc >= 2 and sc >= best_score - 1 and it not in top]
    picked = top + second
    answer = "\n\n---\n\n".join(it["answer"] for it in picked)
    return answer, [it["title"] for it in picked]


def assistant_status() -> dict:
    s = get_settings()
    provider = _provider()
    return {
        "mode": "llm" if provider else "local",
        "provider": provider or "local-knowledge-base",
        "model": _model_name(provider) if provider else None,
        "topics": [k["title"] for k in KNOWLEDGE_BASE],
        "note": "" if provider else "No LLM API key configured: answers come from the built-in rule-based knowledge base.",
        "configured_provider_setting": s.llm_provider or None,
    }


def _provider() -> str:
    s = get_settings()
    pref = s.llm_provider.lower().strip()
    if pref == "anthropic" and s.anthropic_api_key:
        return "anthropic"
    if pref == "openai" and s.openai_api_key:
        return "openai"
    if not pref:
        if s.anthropic_api_key:
            return "anthropic"
        if s.openai_api_key:
            return "openai"
    return ""


def _model_name(provider: str) -> str:
    s = get_settings()
    if s.llm_model:
        return s.llm_model
    return "claude-haiku-5-5" if provider == "anthropic" else "gpt-4o-mini"


def _llm_answer(provider: str, message: str, history: list[dict]) -> str:
    s = get_settings()
    msgs = []
    for h in history[-8:]:
        role = h.get("role")
        content = str(h.get("content", ""))[:2000]
        if role in ("user", "assistant") and content:
            msgs.append({"role": role, "content": content})
    msgs.append({"role": "user", "content": message})
    with httpx.Client(timeout=30) as client:
        if provider == "anthropic":
            r = client.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": s.anthropic_api_key, "anthropic-version": "2023-06-01",
                         "content-type": "application/json"},
                json={"model": _model_name(provider), "max_tokens": 600, "system": SYSTEM_PROMPT, "messages": msgs},
            )
            r.raise_for_status()
            return "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
        r = client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {s.openai_api_key}"},
            json={"model": _model_name(provider), "max_tokens": 600,
                  "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *msgs]},
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]


def chat(message: str, history: list[dict] | None = None) -> dict:
    provider = _provider()
    if provider:
        try:
            reply = _llm_answer(provider, message, history or [])
            if reply.strip():
                return {"reply": reply, "mode": "llm", "provider": f"{provider}:{_model_name(provider)}", "sources": [], "note": ""}
        except Exception as exc:
            log.warning("LLM call failed, falling back to local assistant: %s", exc)
            answer, sources = _local_answer(message)
            return {"reply": answer, "mode": "local", "provider": "local-knowledge-base", "sources": sources,
                    "note": f"The configured LLM ({provider}) could not be reached, so the local knowledge base answered."}
    answer, sources = _local_answer(message)
    return {"reply": answer, "mode": "local", "provider": "local-knowledge-base", "sources": sources,
            "note": "Answered by the built-in rule-based knowledge base (no LLM configured)."}

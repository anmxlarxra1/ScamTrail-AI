"""Write targeted Invent-a-Dataset prompts (data/invent_prompts/*.txt), each <= 10,000 chars.
Prompts describe TACTICS and FORMATS only; no test/dev text is ever included. task_scam is excluded.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from schema import LANGUAGES, SCAM_FAMILIES, STAGES, TACTICS, VERDICTS  # noqa: E402

HEADER = f"""Generate training examples for ScamTrail, a model that protects Indian students and job seekers from
fraudulent job and internship opportunities. Each row has a PROMPT and a COMPLETION.

PROMPT must be EXACTLY this format (nothing before or after):
ARTIFACT_TYPE: <job_post|chat|offer_letter|email|sms>
ARTIFACT:
<the artifact text>
Chats are WhatsApp/Telegram style, one message per line, each line starting with "[Recruiter]: " or "[Candidate]: ".

COMPLETION must be ONE valid JSON object and nothing else, with keys:
verdict (one of {list(VERDICTS)}), risk_score (integer 0-100), stage (one of {list(STAGES)}),
tactics (list of {{"tactic": one of {list(TACTICS)}, "evidence": "<EXACT substring copied character-for-character from the ARTIFACT>"}}),
scam_family (ONE string from {[f for f in SCAM_FAMILIES if f != 'task_scam']}), language (one of {list(LANGUAGES)}),
explanation (2-3 plain sentences in the artifact's language that say WHY, referring to the quoted evidence),
next_safe_action (one concrete step, e.g. verify on the company's official careers page, never pay, report at cybercrime.gov.in or call 1930).

HARD RULES
- Every evidence string MUST appear verbatim in the ARTIFACT (same spelling, numbers and punctuation). Prefer short quotes (3-12 words).
- likely_legit => scam_family "none" and tactics []. likely_scam => at least one tactic. suspicious => ambiguous, risk 35-65.
- stage = the furthest step the artifact has reached: advert, first_contact, screening, offer, payment_or_data_request, post_payment.
- Indian context: Indian cities, INR (Rs / ₹ / LPA / hazaar), UPI apps, Naukri/Internshala/LinkedIn/college T&P cells.
- Use only fictional company and person names. Phone numbers must look like 98XXXXXX12; emails must be example-style
  (e.g. hr.team@gmail.com for free-mail, careers@acme-example.in for corporate). No real people, brands' real contacts or real URLs.
- NEVER generate task/"pay-to-earn" scams (liking videos, rating products or hotels, top-ups, recharge tasks, unlocking withdrawals).
- Vary length, tone, grammar quality, salary levels, roles (tech, BPO, sales, accounts, teaching, warehouse, healthcare, design)
  and sophistication (30% obvious, 40% moderate, 30% subtle and professional-looking).
"""

ROWS = {"s1_india_posts": 240, "s2_chats_by_stage": 320, "s3_hard_negatives": 160, "s4_ambiguous_short": 80, "s5_hinglish_only": 300}  # v1: s1-s4 (800 rows = 80 credits); v2: s5 (300 rows = 30 credits)

SLICES = {
    "s1_india_posts": ("""SLICE: JOB AND INTERNSHIP POSTINGS (ARTIFACT_TYPE job_post or sms), India.
Mix: 50% scam, 50% legitimate. Languages: 55% en, 45% hinglish (Hindi in Latin script mixed with English).
Scam postings: registration/kit/ID-card/training/verification fees, refundable deposits, unrealistic pay for the role
(e.g. Rs 40,000+/month for 2 hours of data entry), no interview or guaranteed selection, paid internship certificates,
free-mail recruiter addresses, vague or hidden company identity, overseas visa jobs with processing fees, document/ID harvesting.
Legitimate postings: concrete duties, realistic pay, clear multi-step selection, official application channel, and many state
explicitly that no fee is charged. Include legitimate postings with LOW stipends or unpaid internships that have real duties.
Include many SUBTLE scams that look professional: good grammar, plausible salary, real-sounding company, where the
only giveaways are e.g. a look-alike or free-mail domain (careers-brandname-hr.in, brandname.jobs@gmail.com) presented as
official, selection "based on your profile" with no assessment, or a fee hidden in onboarding steps. A domain that merely
contains a company name is NOT verification; tag it unverifiable_identity."""),
    "s2_chats_by_stage": ("""SLICE: RECRUITER CONVERSATIONS (ARTIFACT_TYPE chat, 2-8 lines; some offer_letter/email), India.
Mix: 65% scam, 35% legitimate. Languages: 50% en, 50% hinglish.
IMPORTANT FOR EARLY WARNING: about half of the scam chats must END BEFORE any money or document request, at stage
first_contact, screening or offer, with verdict suspicious or likely_scam based only on the early warning signs present
(e.g. selection without interview, unrealistic pay, moving to personal WhatsApp/Telegram, recruiter has no company email,
pressure to decide fast, impersonating a known-sounding company with a free-mail address). The other half reach
payment_or_data_request or post_payment (second fee after a first payment, 'refundable' deposits, fees to a personal UPI ID,
Aadhaar/PAN/bank/OTP requests). Legitimate chats: real interview steps, company email, no fees; some genuine small companies
use WhatsApp.
Early-warning labels: when a chat ends at first_contact/screening/offer with selection-without-interview, unrealistic
pay, a move to private chat or an unverifiable recruiter, use verdict suspicious (one weak sign) or likely_scam (two or more),
and tag no_real_selection / unverifiable_identity / channel_shift / unrealistic_pay with exact quotes. Use stage screening
when any (fake or real) assessment/interview is being discussed, first_contact for the opening approach."""),
    "s3_hard_negatives": ("""SLICE: HARD NEGATIVES - LEGITIMATE artifacts that superficially resemble scams (all ARTIFACT_TYPEs).
Verdict likely_legit for 85% of rows; suspicious only when a genuinely ambiguous signal exists (15%).
Languages: 55% en, 45% hinglish. Include: government recruitment notices whose application fee is paid only on the
official portal; startups and small shops hiring over WhatsApp with clear duties and an in-person interview; unpaid or low-stipend
internships with mentors and real tasks; high but realistic tech salaries with several interview rounds; staffing agencies that
name the client and never charge candidates; commission-based sales roles that say so honestly; background verification by an
agency that charges the EMPLOYER, not the candidate; campus drives through the college T&P cell; remote roles with contracts."""),
    "s5_hinglish_only": ("""SLICE: HINGLISH ONLY. EVERY artifact MUST be written in Hinglish: Hindi words in LATIN script mixed with English,
exactly how Indian recruiters and job seekers type on WhatsApp (e.g. "Aapka selection ho gaya hai", "kal tak fees bhej dena",
"interview kab hai?", "salary kitni milegi"). No Devanagari, no pure English artifacts. language must be "hinglish".
Mix: 40% job_post/sms, 60% chat. 50% scam, 50% legitimate. Half of the scam chats must END BEFORE any money or document request
(early warning: selection without interview, unrealistic pay, moving to private WhatsApp, recruiter without company email),
the rest reach a fee/deposit/UPI/Aadhaar/OTP request. Legitimate ones: real interview rounds, realistic local salaries
(e.g. 12-25 hazaar for freshers), shop/office walk-ins, startups using WhatsApp honestly, government fees only on official portals.
Explanations must also be in Hinglish."""),
    "s4_ambiguous_short": ("""SLICE: SHORT OR AMBIGUOUS FIRST MESSAGES (ARTIFACT_TYPE sms or chat with 1-2 lines).
Languages: 50% en, 50% hinglish. 60% verdict insufficient_info (too little evidence: e.g. 'Hi, are you interested in a part
time job?'), with next_safe_action asking for specific details to verify (company name, official email, role, interview
process); 40% suspicious when one short line already contains a red flag (e.g. guaranteed job, unrealistic pay).
Stage first_contact or advert. Do not label a short message likely_scam unless it explicitly asks for money or ID documents."""),
}


def main() -> None:
    out = ROOT / "data/invent_prompts"
    out.mkdir(parents=True, exist_ok=True)
    for name, spec in SLICES.items():
        text = HEADER + "\n" + spec + "\n"
        assert len(text) <= 10_000, (name, len(text))
        (out / f"{name}.txt").write_text(text, encoding="utf-8")
        print(name, len(text), "chars")


if __name__ == "__main__":
    main()

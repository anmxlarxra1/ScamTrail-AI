# COMPETITORS (Task 2)

Vendor claims are **not** independently verified. No competitor in this list publishes accuracy numbers on a public benchmark.

| # | Solution | Type | Approach | Strengths | Weaknesses / missing | Pricing | Our opening |
|---|---|---|---|---|---|---|---|
| 1 | **Norton Genie** [S37] | Commercial app, general scams | LLM analysis of pasted text or screenshots (SMS, email, web, social) | Big brand, screenshot input, free to try, now also a Claude connector | Not job-specific. No recruiter or company verification. No evidence quotes. One early review found phishing mislabeled or missed | Free app (vendor page) | Domain-specific taxonomy, Indian context, Hinglish, staged guidance |
| 2 | **LinkedIn verification + automated defenses** [S38][S39] | Platform feature | ID / workplace verification badges, automated removal (claims 98.7% of detected scam content removed pre-view) | Huge scale, identity signals | Only covers LinkedIn. LinkedIn itself says a badge does not prove a posting is legitimate. Nothing once the chat moves to WhatsApp | Free (built in) | Works across channels, especially after the move to WhatsApp |
| 3 | **Indeed trust & safety** [S40] | Platform feature | Automated systems + human review + reporting | Scale | Only covers Indeed. Opaque. Gives the seeker no explanation | Free (built in) | Explanations a seeker can act on |
| 4 | **Apna Safety (India)** [S26] | Platform feature | GST/PAN/CIN company checks, Aadhaar recruiter verification, scam-pattern flags (registration fee, deposits) | Strongest Indian identity verification | Only covers Apna. Does not help with offers from WhatsApp/Telegram/email | Free for seekers | Off-platform artifacts: chats, PDFs, screenshots |
| 5 | **IntelliHireX** (2026 research prototype) [S25] | Academic | 5 non-text modules: MCA lookup (2.2M records), email/domain analysis, live career-page check, NCRP support, offer-letter clause scan | **Very close to the preliminary HireShield concept** | Prototype only. Verification-heavy with a weak learned model. No conversation-stage modeling | N/A | Shows that **"verification + checks" alone is not novel** |
| 6 | **Chrome/Firefox extensions**: Trouvr, ScamShield, DoubleCheck (LinkedIn/Messenger/Telegram), Fake Job Detector India (~11 users), JobGuard [S41–S44] | Indie tools | AI "trust score" over posting pages; DoubleCheck also covers chats | Inline UX | Tiny user bases, no published evaluation, opaque scores, broad permissions | Mostly free | Measured accuracy, evidence, honest uncertainty |
| 7 | **Ghost-job detectors**: Subspace, VantageCV [S45] | Extensions | Probability that a listing is never filled | Inline | Solve a **different problem** (ghost jobs ≠ fraud) | Free / freemium | Keep the problem clear in the pitch |
| 8 | **EMSCAD research models**: Fraud-BERT (F1≈0.93), DistilBERT+SHAP web app, BiLSTM, LightGBM+SHAP [S27–S29][S60] | Research / open source | Binary classifiers on 2012–14 US/UK postings | Reproducible baselines | Posting-only, English-only, dated, fails on modern task/WhatsApp scams, SHAP tokens ≠ human explanations | Free | Modern, multi-artifact, journey-aware, grounded explanations |
| 9 | **Official reporting**: cybercrime.gov.in / 1930 helpline; Sanchar Saathi "Chakshu" [S58][S59] (K) | Government | Reporting after the fact | Authority | Reactive, no detection | Free | We hand users off to them as the "next safe action" |

## Is HireShield (the preliminary concept) differentiated?

**Mostly no, as scoped.** Each of its pieces exists somewhere already:
- text and screenshot scam analysis: Genie
- company, CIN and recruiter verification: Apna, IntelliHireX
- email/domain and career-page cross-checks: IntelliHireX
- posting classifiers: EMSCAD literature
- browser extension: many small tools

Combining them makes a strong demo but a weak innovation story. A 10-feature build also cannot be done well in 48 h.

**What nobody in the list does** (our openings):
1. Models the **scam journey**: where the victim is now (advert → chat → offer → fee request) and what the scammer will most likely ask for next, warning *before* the payment step.
2. **Evidence-grounded** explanations, where every red flag is a verbatim quote that is checked to exist in the input. This rules out hallucinated reasons.
3. Native **Hinglish / Indian-context** recruitment scams (UPI, "joining kit", internship certificates).
4. **Honest uncertainty**: an `insufficient_info` outcome paired with a concrete verification step, instead of a false-confidence score.
5. A published evaluation on **held-out scam families** (generalizing to unseen scams).

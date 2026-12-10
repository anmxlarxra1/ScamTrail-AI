# IDEA EVALUATION (Tasks 6 & 7)

## 1. Candidate approaches

| ID | Approach | Core idea | Novelty vs COMPETITORS | Data availability | Model-training relevance | 48 h feasibility |
|---|---|---|---|---|---|---|
| A | **Baseline posting classifier** (reference) | EMSCAD binary classifier + SHAP | None: F1≈0.93 already published [S27] | High | Low (could skip Adaption) | Very high |
| B | **Scam-journey interception** | Model a chat or offer as stages (hook → channel shift → legitimacy theatre → urgency → payment/data ask). Output the current stage and the **likely next scammer move**, and warn before the payment step | High: no tool found models stages | Low, so it must be synthesised with Invent | High: needs a custom model | Medium |
| C | **Evidence-grounded analyst** | Structured JSON in which every red flag is a verbatim quote, plus a programmatic grounding check that rejects hallucinated evidence | Medium-high (Genie and extensions give opaque scores) | Medium | High (SFT on structured output) | High |
| D | **Identity & claim verification** | The model extracts claims (company, domain, email, URL, phone); deterministic tools check them (WHOIS age, MX/SPF/DMARC, look-alike distance, link to the official careers page or MCA search) | Low-medium (IntelliHireX and Apna already do this [S25][S26]) | N/A (tools) | Low | Medium (network flakiness) |
| E | **Uncertainty-aware triage** | An `insufficient_info` class, plus self-consistency (3 local samples → agreement score) and calibrated thresholds. Every verdict comes with a "safe next action" | Medium | Medium | Medium | High |
| F | **Hinglish / Indian recruitment safety** | Native handling of Hinglish chats, UPI/"joining kit"/internship-certificate patterns, and a 1930/cybercrime.gov.in hand-off | High for recruitment (no dataset or tool found) | Low, so synthesise it plus curate a test set | High | Medium |
| G | **Tactic-compositional generalization** | Train on tactic primitives (fee, urgency, isolation, unrealistic pay…), not scam labels. Prove detection of a **held-out scam family** (task scams) never seen in training | Medium-high (research-grade evaluation) | Medium | High | Medium |

## 2. Scoring method

- Each criterion is scored 1–5 by the team acting as 5 judge personas (below), averaged and rounded.
- The weighted total is normalized to 100: Σ(weight × score) / 5.
- **These are relative planning scores, not probabilities of winning.**

| Criterion | Weight | Primary persona |
|---|---|---|
| Innovation | 15 | Product innovation judge |
| Meaningful use of Adaption | 15 | Adaption representative |
| Model quality (measurable) | 15 | AI/ML technical judge |
| Real-world usefulness | 15 | End user (student) |
| Technical depth | 10 | AI/ML technical judge |
| Demo impact | 10 | All |
| 48 h feasibility | 15 | Team / architect |
| Commercial potential | 5 | Business customer (placement cell / job board) |

## 3. Scores

| ID | Inn | Ada | MQ | Use | Tech | Demo | Feas | Com | **Total /100** |
|---|---|---|---|---|---|---|---|---|---|
| A | 1 | 2 | 3 | 2 | 2 | 2 | 5 | 2 | **49** |
| **B** | 5 | 4 | 3 | 5 | 4 | 5 | 3 | 4 | **82** |
| **C** | 3 | 5 | 4 | 4 | 4 | 4 | 4 | 3 | **79** |
| D | 2 | 2 | 2 | 4 | 3 | 4 | 3 | 4 | **57** |
| E | 3 | 3 | 4 | 4 | 4 | 3 | 4 | 3 | **71** |
| **F** | 4 | 5 | 3 | 5 | 3 | 4 | 3 | 4 | **78** |
| G | 4 | 4 | 4 | 3 | 5 | 3 | 3 | 2 | **72** |

## 4. Persona notes (the deciding arguments)

- **AI/ML judge:** A is a solved benchmark. C and G give *measurable* claims: grounding rate, PR-AUC on real data, and OOD-family recall. The judge will ask "how do you know it isn't memorizing synthetic templates?". G's held-out family answers that.
- **Product judge:** B is the "aha" moment: *"It saw this chat is at the 'joining kit fee' step, and told me the next ask will be a bigger 'refundable deposit'."* D on its own feels like existing checklists.
- **Adaption representative:** the strongest uses need synthetic data the team could not otherwise get (B, F) **and** run the full Invent → Adaptive Data → AutoScientist loop with a second error-driven iteration (C). A and D barely need Adaption.
- **End user (student):** wants to paste a WhatsApp chat or screenshot in Hinglish and get a clear verdict, the reason, and what to do. That is F + C + E.
- **Business customer (placement cell / job board):** wants a JSON API, a low false-positive rate on legitimate postings (hard negatives), and audit-ready evidence. That is C + E.

## 5. Conclusion

No single approach wins. The best combination is **B + C + F as the core**, **E** as a cheap layer, **G** as the evaluation protocol, and **D** kept to a minimum (3–4 deterministic checks only). Everything except D is **one fine-tuned model with one JSON schema**, so it is still feasible in 48 h. → `FINAL_RECOMMENDATION.md`

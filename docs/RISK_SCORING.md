# Hybrid risk scoring

## Formula
```
score = 100 × [ 1 − (1 − a · p_ml) × Π_c (1 − w_c) ]
```
| Symbol | Meaning | Where configured |
|---|---|---|
| `p_ml` | Fraud probability from the TF-IDF + Logistic Regression model (0–1) | trained model |
| `a` | ML weight (default **0.5**), so the model alone gives at most 50 points | `scoring_config.json → ml_weight` |
| `c` | Rule category: payment, identity, salary, selection, pressure, recruiter_contact, company, url, work_from_home, certificate | `fraud_rules.json → category` |
| `w_c` | Weight of the **strongest** fired rule in category *c* (0–1) | `fraud_rules.json → weight` |

Implemented in `backend/app/services/scoring.py`.

## Why this design
* **Noisy-OR:** each independent piece of evidence can only increase risk, and the score saturates at 100 instead of overflowing.
* **No double-counting:** "registration fee" (R01), "security deposit" (R02) and "payment before joining" (R04) all express the same signal (a payment demand). Within a category only the maximum weight counts.
* **Model and rules are independent views:** the model captures general writing patterns of fraud from real data, and the rules capture explicit India-specific red flags the model never saw.
* **Positive signals don't reduce the score.** A corporate email or a website is shown as a credibility indicator but cannot "buy" a lower score, because scammers easily fake them.
* **Missing data:** if the model is not available, the ML term is dropped and the result says so (`model_available: false`, prediction `UNAVAILABLE`).

## Risk levels
| Score | Level |
|---|---|
| 0–29 | LOW |
| 30–59 | MEDIUM |
| 60–100 | HIGH |
(`scoring_config.json → risk_levels`; boundaries tested in `test_rules_and_scoring.py::test_risk_classification_boundaries`.)

## Worked examples
* One critical payment rule (w = 0.6), p_ml = 0 → 100 × (1 − 0.4) = **60 → HIGH**
* Personal Gmail (0.2) + WhatsApp-only (0.25), p_ml = 0.1 → 100 × [1 − 0.95 × 0.8 × 0.75] = **43 → MEDIUM**
* Clean posting, p_ml = 0.05 → 100 × 0.025 = **3 → LOW**

## Three separate concepts shown to users
1. **Model confidence:** `ml_probability`, how fraud-like the wording is compared with training data. Class-balanced training means it is a relative score, not a calibrated real-world probability.
2. **Heuristic risk score:** the formula above.
3. **Verified evidence:** none. ScamShield does not verify registrations, domains or identities. Values the user typed into structured fields (e.g. *Application fee*) are treated as facts they reported.

## Rule weights (defaults)
| Severity | Typical weight | Examples |
|---|---|---|
| CRITICAL | 0.60 | fee, deposit, payment before joining, OTP, personal UPI |
| HIGH | 0.40–0.50 | training fee, kit purchase, Aadhaar/PAN/bank, guarantees, no interview, salary, task scams |
| MEDIUM | 0.20–0.30 | Gmail recruiter, WhatsApp-only, suspicious link, certificates, identity docs, urgency |
| LOW | 0.15 | vague company information |

Personal email and WhatsApp contact are deliberately **medium/contextual**: on their own they cannot push a posting to HIGH.

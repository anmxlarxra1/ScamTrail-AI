# FINAL DECISION

## Recommendation: **ScamTrail: early-warning analyst for recruitment conversations**, built into ScamShield

A fine-tuned 4B model, trained with Adaption on a new dataset of English + Hinglish recruitment conversations. Given a chat so far, it returns structured JSON:
- a verdict (`likely_scam | suspicious | likely_legit | insufficient_info`)
- the scam **stage**
- **tactics**, each backed by a **verbatim evidence quote** that we check exists in the chat
- a safe next action

**Headline claim, if the results support it:** *"It warns you N messages before the money request, including in Hinglish, where today's tool scores the same chat LOW."*

## What changed from the research concept (and why)

| Research concept (`research/FINAL_RECOMMENDATION.md`) | Decision | Reason |
|---|---|---|
| Journey stage + **"likely next scammer move"** from the model | Keep stage. **The next move comes from a fixed stage→move table**, not the model | You cannot evaluate a generated prediction of the next move. A lookup table is honest and still good for the demo |
| **Early detection** was implied | **Make it the headline metric** (prefix evaluation) | Measurable, original, and it matches how victims actually lose money (`research/RESEARCH.md` §2) |
| OCR, WHOIS/DNS verifiers, look-alike domains, Hindi UI toggle, Gradio UI | **Drop for today** | These are not the contribution, each one adds failure points, and the React UI already exists |
| ~4.5k training rows, 2 AutoScientist runs | **A pilot of ~1,200 rows and 1 run.** Scale only if the pilot passes its gate | AutoScientist's minimum is 1,000 rows, and run duration is unknown |
| Devanagari Hindi | **Hinglish (Latin script) first.** Devanagari only as a small labelled test slice | That is how most WhatsApp recruitment messages are written. Keeps scope realistic |

## Why not a different direction (critically checked)

- **A better EMSCAD classifier:** already solved (published F1 ≈ 0.93). The existing model gets 0.87. No novelty.
- **A verification-heavy tool** (MCA / WHOIS / domain checks): IntelliHireX and Apna already do this (`research/COMPETITORS.md`). Adaption would be superficial.
- **A general multi-channel scam detector:** Norton Genie already exists. Being general weakens the dataset story.
- **Measured evidence for the gap:** our audit probes show the current system scores a Hinglish fee + Aadhaar scam **18/100 (LOW)**, and a task-scam chat 51 (MEDIUM). Text tools built on postings fail on conversations and on Hinglish (`CODE_AUDIT.md` §1).

No competitor we found models recruitment conversations by stage with grounded evidence. **We will not claim "first" or "unique".**

## Strongest differentiator

**Early, grounded warnings on recruitment conversations in Hinglish, backed by a measured before/after comparison** against the same base model without fine-tuning and against the existing TF-IDF + rules system. The dataset itself is the artifact the judges review, and it fits the Hackyard criteria directly (`HACKATHON_REQUIREMENTS.md` §2).

## Reuse vs rebuild

**Reuse.** The existing app stays as it is. We add `intel/` (data, training, evaluation) plus one backend route and one UI panel. See `FINAL_ARCHITECTURE.md`.

## Conditions on this decision

1. The event identity and rules are confirmed (blocker #1).
2. Credits cover roughly 1.2k Invent rows + 1 AutoScientist run on a 4B model, shown by `estimate=True`.
3. **If the pilot's fine-tuned model does not beat the base model, we report that honestly.** The submission then stands on the dataset plus its evaluation (still valid under a dataset-centred brief).

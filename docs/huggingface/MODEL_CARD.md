---
base_model: Qwen/Qwen3.5-4B
library_name: peft
license: apache-2.0   # VERIFY base-model licence before publishing
language: [en, hi]
tags: [lora, recruitment-fraud, scam-detection, hinglish, autoscientist, adaption]
---
# ScamTrail LoRA (Qwen3.5-4B) — trained with Adaption AutoScientist
LoRA adapter (r=32) that reads a job posting, recruiter chat, email, SMS or offer letter and returns JSON: verdict, risk, scam-journey stage, red-flag tactics with verbatim evidence, explanation, safe next step. **Trained with AutoScientist by Adaption** (run `7d7cdba0`, 3 iterations).
**Training data:** 2,000 unique rows: 964 from real EMSCAD postings via Adaption Adaptive Data (human fraud labels), 1,036 from Adaption Invent-a-Dataset (chats, hard negatives, ambiguous, Hinglish).
**Evaluation (frozen tests):** real postings F1 0.40 alone (0.83 when OR-combined with a TF-IDF+LR classifier); Hinglish/Hindi synthetic F1 1.00; evidence grounding 98.5%. See RESULTS.md. Low recall on real postings without quotable red flags.
**Use:** prompt format in `intel/schema.py:user_message`; always verify evidence quotes against the input. Not a substitute for verifying an employer.

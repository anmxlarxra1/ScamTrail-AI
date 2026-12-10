# FINAL RECOMMENDATION (Task 8)

## 1. Concept: **ScamTrail** (working name). A recruitment-scam *journey* interceptor

A user pastes or uploads whatever they actually have: a job post, a WhatsApp/Telegram chat, an offer-letter PDF or a screenshot, in English, Hindi or Hinglish. ScamTrail's own fine-tuned model (trained with Adaption) tells them:
1. **Where they are in a scam journey**: advert → first contact → "interview" → offer → payment request.
2. **Why**: red flags, each a highlighted verbatim quote, automatically checked to exist in the input.
3. **What the scammer will likely ask next**, so the user is warned before money moves.
4. **How sure it is**: an honest `insufficient_info` outcome and an agreement score.
5. **The next safe action**: specific verification steps, plus a 1930 / cybercrime.gov.in hand-off.

**USP:** *"Other tools score a job post. ScamTrail reads the whole recruitment conversation, shows the exact lines that give the scam away, and warns you before the fee request, in the language the scam was written in."*

## 2. Three strongest differentiators
1. **Journey-stage modeling with next-move prediction.** No competitor found does this (COMPETITORS.md).
2. **Verified-evidence explanations.** A grounding rate is reported as a metric, so hallucinated reasons are rejected rather than shown.
3. **Hinglish / India-first chats and offers, with proven generalization.** Evaluated on real Indian examples and on a scam family the model never saw in training.

## 3. Features

**Mandatory (these cover all 5 PS requirements)**
- Text input for post, chat or offer, with type auto-detected. Model JSON → verdict card, risk meter, stage timeline, highlighted evidence, explanation, next safe action. (Req 1, 3, 4)
- Salary and requirement anomaly flags (unrealistic pay, fees, "no experience / no interview") as model tactics, plus a simple INR salary-sanity rule table per role level. (Req 2)
- 3 deterministic checks on extracted claims:
  - free-mail vs corporate domain
  - domain age (WHOIS)
  - look-alike domain vs a small list of top-100 Indian recruiters' official domains
  
  Each check is shown as a separate "Verification" panel.
- Screenshot OCR (macOS Vision locally; Tesseract `hin+eng` fallback).
- Accessible UI: large text, high contrast, keyboard navigable, screen-reader labels, Hindi/English UI toggle, simple wording. (Req 5)
- Downloadable one-page report (Markdown → PDF via the browser's print dialog).

**Optional (only if ahead of schedule)**
- URL fetch (trafilatura)
- self-consistency sampling (3×)
- WhatsApp chat `.txt` export import
- "share-safe" redacted report

**Avoid in 48 h**
- browser extension
- live MCA scraping (fragile, terms unclear; link to the official MCA search instead)
- Telegram/WhatsApp bots
- deepfake/voice analysis
- user accounts, databases or payments
- >10B models
- DPO
- claims of "99% accuracy"

## 4. Architecture
```
UI (Gradio or Streamlit, accessible theme)
  │  text / screenshot / file
  ▼
FastAPI service
  ├─ preprocess: OCR (ocrmac/Tesseract) → normalize → artifact-type guess
  ├─ model client ──► local OpenAI-compatible server (mlx-lm) running
  │                   base model + merged ScamTrail LoRA (from AutoScientist .tgz)
  │                   constrained JSON (outlines/grammar) + retry-on-invalid
  ├─ grounding validator: drop/flag evidence not found verbatim
  ├─ verifiers: free-mail, WHOIS age, look-alike distance (cached, timeout 3 s)
  ├─ fusion: final risk = model score, floored by hard rules
  │          (payment request + unverified domain ⇒ ≥ high)
  └─ report generator
Fallback model: TF-IDF+LR trained on the same data (always available)
```

## 5. Model training and evaluation
- **Training:** SFT with Adaption AutoScientist on ~4.5k rows (DATASET_STRATEGY). Base model `gemma-3-4b-it` (fallbacks in ADAPTION_WORKFLOW §3). Run 1 by hour ~14; run 2 warm-started with error-targeted Invent data.
- **Metrics:** reported on 3 frozen real test sets, plus Adaption win rate as a secondary number.

| Metric | Why |
|---|---|
| PR-AUC, F1@threshold, **FPR on legitimate posts** | Fraud detection under imbalance. False alarms hurt trust |
| Recall on held-out `task_scam` family | Generalization to unseen scams |
| JSON validity %, **grounding rate %** | Explanation reliability |
| Stage accuracy (curated chats) | Journey feature |
| ECE / reliability plot of `risk_score` | Uncertainty honesty |
| Hinglish vs English F1 gap | Multilingual fairness |
| Latency on M4 (p50) | Usability |

- **Baselines to beat (same test sets):** keyword rules; TF-IDF+LR; the base model prompted zero-shot with the same system prompt. The base-vs-fine-tuned comparison is **the key slide for the Adaption story**.

## 6. Cost and time estimate

| Item | Cost |
|---|---|
| Adaption (Invent ~4k rows, Adaptive Data ~4.5k rows, 2 AutoScientist runs on a 4B model) | **Unknown: rates are not public.** Use `estimate=True` before every call. Target: stay within hackathon-provided credits. If none are provided, the free tier allows 5,000 Invent rows per request [S4] |
| Open-source stack, local inference, Cloudflare quick tunnel for demo access | $0 |
| HF account (for gated base weights, optional publishing) | $0 |
| Team time | ~150–170 person-hours for 4 people (EXECUTION_PLAN) |

## 7. Team roles
| Size | Roles |
|---|---|
| 4 | **P1 Data lead:** taxonomy, test-set curation, EMSCAD conversion, QC scripts. **P2 Adaption/ML lead:** Invent/Adapt/AutoScientist, eval harness, error analysis. **P3 Backend:** inference serving (MLX/PEFT merge), FastAPI, verifiers, OCR, fallback model. **P4 Frontend/pitch:** accessible UI, report, demo script, slides, video |
| 3 | Merge P1 into P2 and P4 (P4 curates the Indian test set) |
| 2 | A: data + Adaption + eval. B: serving + UI + pitch. Drop OCR and report |

## 8. Deployment
- **Primary:** run locally on the M4 (4-bit 4B model), exposed through a free Cloudflare quick tunnel for judges.
- **Backup:** pre-recorded 2-min demo video, plus a static "golden examples" mode with cached outputs.
- **Publish** the LoRA adapter and the synthetic train set on Hugging Face (only after checking the licenses of EMSCAD-derived rows; exclude them if unclear). Publication may also matter for leaderboard eligibility [S49].

## 9. Demo strategy (3 minutes)
1. **Hook (20 s):** "₹ lost before the job even starts". Use the Telangana or FTC stat and one real-style Hinglish WhatsApp chat on screen.
2. **Live (90 s):** paste the chat → the stage timeline lights up "offer → **payment request next**", evidence lines are highlighted, the domain is 9 days old, and the next safe action shows 1930. Then paste a *legitimate* startup WhatsApp offer → "likely legit". This shows a low false-positive rate.
3. **Proof (45 s):** one slide comparing base vs fine-tuned vs TF-IDF on real tests, unseen task-scam recall, and grounding rate.
4. **Adaption (15 s):** the Invent → Adaptive Data → AutoScientist pipeline, including the error-driven iteration 2.
5. **Close (10 s):** placement-cell / job-board API path.

## 10. Risks and fallbacks
| Risk | Likelihood | Fallback |
|---|---|---|
| Credits insufficient or unknown | Med | Shrink to ~2k rows and `max_iterations=1`. Ask the organizers on hour 0 |
| AutoScientist run slow or fails (4 h timeout) | Med | Start run 1 by H14 with a minimal set. Keep the TF-IDF fallback + rules. Use `Qwen3.5-0.8B` |
| LoRA won't load locally (PEFT → MLX/GGUF) | Med | Test the conversion on the *first* checkpoint at once. Fallback: transformers+PEFT on MPS (slower), or Ollama ADAPTER |
| Gated base weights not downloadable | Low-Med | Accept the Gemma/Llama licenses on HF at H0. Otherwise choose an ungated model in AutoScientist |
| Synthetic-template overfitting | High | Real frozen tests, OOD family, hard negatives, report honestly |
| Invalid JSON outputs | Med | Constrained decoding + 1 retry + schema repair |
| Hinglish quality weak | Med | Show the gap honestly. Curate 60+ real-style Hinglish test items |
| Live demo network failure | Med | Everything runs locally. WHOIS results cached. Video backup |
| EMSCAD license ambiguity | Low | Use it for research/eval only. Exclude it from the public dataset release |

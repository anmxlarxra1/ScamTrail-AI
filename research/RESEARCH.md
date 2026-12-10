# RESEARCH — Problem, Market, Open-Source (Tasks 1 & 3)

Research date: 2026-12-10. Bracketed numbers like [S3] refer to entries in `SOURCES.md`.
Confidence tags: **V** = verified from a primary or official source; **S** = secondary source (news, vendor, blog); **K** = from model knowledge, not re-checked today, so verify before relying on it.

---

## 1. Size of the problem

| Region | Figure | Source / confidence |
|---|---|---|
| US | Job scam reports grew to >105,000 in 2024, nearly 3× the 2020 level, with reported losses >$513M | FTC [S10] **V** |
| US | Task-scam losses: $90M (2020) → $286M (2023), then $223M in H1-2024 alone. 38.8% of job-scam reports in H1-2024 were task scams (0.6% in 2021). Crypto is the main payment rail | FTC Data Spotlight [S11][S12] **V** |
| US | Q4-2025: 25,002 business/job-opportunity reports, median loss $2,000 | Local news citing FTC [S13] **S** |
| Global | More than 9 in 10 job seekers have encountered fake job offers | Indeed report via Business Today [S14] **S** |
| India | 42% of WhatsApp users received fake job offers asking for money or personal data (2025) | LocalCircles via the420 [S15] **S** |
| India | Telangana alone registered 26,809 fake-job scam cases between Jan 2024 and Aug 2025 | Telangana Police via ETV Bharat [S16] **S** |
| India | Fake internships target final-year students needing mandatory internships. They circulate via WhatsApp groups, take a "registration fee", and then the contact goes silent | Chennai/Bengaluru/Hyderabad reports [S17][S18][S19] **S** |
| Malaysia | Part-time job scams rose 146% in 2025, with losses >RM200M | Malaysian police [S20] **S** |

**Gap:** we found no I4C/NCRP national breakdown of job-scam losses for India. If the pitch needs a national figure, use the Telangana number and say it is one state.

## 2. Emerging scam patterns (these become our taxonomy, reused in DATASET_STRATEGY)

1. **Task / "pay-to-earn" scams.** "Like and review" or "rate hotels" tasks pay small amounts first, then require crypto or UPI "top-ups" before withdrawal. This is the fastest-growing type [S11][S20].
2. **Advance-fee / registration fee.** Training fees, security deposits, "laptop/kit" fees, or document-verification fees [S21][S22].
3. **Fake internship certificate mills.** Victims pay for an "internship + certificate" with no real work. Aimed at students [S17][S18].
4. **Brand impersonation.** The scammer uses a real company's name with a free-email or look-alike domain. The offer letter has no interview behind it [S21][S23].
5. **Channel shift.** The conversation moves from LinkedIn or a job board to WhatsApp or Telegram early, often with a "HR manager" persona [S17][S21].
6. **Overseas job and visa scams.** Unregistered recruiting agents (the MEA lists 3,505 on eMigrate) [S15].
7. **Data harvesting.** Requests for Aadhaar, PAN, bank details or OTPs "for onboarding" [S21].
8. **Deepfake HR interviews.** AI-generated interviewers or voices are emerging [S24] **S**.

**Key insight driving the recommendation:** most losses come from **conversations and payment requests that follow the job post**, not from the post itself. Existing datasets and tools focus on posts.

## 3. Pain points for students and job seekers

- They cannot verify a recruiter or company quickly. MCA, GST and WHOIS checks are manual and unfamiliar [S23][S25].
- Generic advice ("don't pay fees") does not help when the request arrives as "refundable security deposit" or "training cost deducted from salary".
- Victims often have only **WhatsApp chats, screenshots or PDF offer letters**, not a job URL.
- Many messages arrive in **Hindi/Hinglish**. Tools are English-first.
- Binary "scam/not scam" scores are not trusted. Users want **why**, and **what to do next** (verify, report to 1930 / cybercrime.gov.in).

## 4. Customers and monetization (future, not needed for the hackathon)

| Segment | Buyer | Model |
|---|---|---|
| Universities, training & placement cells | Placement office | Per-institution SaaS: a vetting desk for internship offers students forward |
| Job boards / internship platforms | Trust & safety teams | Pre-publication screening API, priced per call |
| Messaging and community admins (college WhatsApp/Telegram groups) | Group admins | Free bot, with a paid tier for analytics |
| Banks and UPI apps | Fraud teams | Pre-payment warning when a payee note matches job-fee patterns (long-term) |
| Cyber-police and NGO awareness programs | Government / CSR | Licensing, plus anonymized trend dashboards |

Apna's "Apna Safety" [S26] shows that Indian platforms already spend on this problem. That supports the B2B API path.

---

## 5. Open-source and reusable components (Task 3)

Licenses and maintenance status are tagged **K** unless marked. Check each repo's LICENSE file before adding it. Prefer the top rows of each group.

| Need | Repo / tool | License | Use for us | Effort |
|---|---|---|---|---|
| Local inference of the downloaded LoRA on M4 | `ml-explore/mlx-lm` https://github.com/ml-explore/mlx-lm | MIT (K) | Run Gemma/Llama/Qwen 3–4B on Apple Silicon; OpenAI-compatible server | Low–Med |
| Merge PEFT LoRA into base | `huggingface/peft` https://github.com/huggingface/peft | Apache-2.0 (K) | Load `adapter_model.safetensors` from AutoScientist [S5] and merge it into the base | Low |
| Alternative local serving | `ollama/ollama` (ADAPTER in Modelfile), `ggml-org/llama.cpp` (`convert_lora_to_gguf.py`) | MIT (K) | Fallback if the MLX conversion fails | Med |
| Structured output enforcement | `dottxt-ai/outlines` https://github.com/dottxt-ai/outlines | Apache-2.0 (K) | Force a valid JSON schema at inference | Low–Med |
| Baseline classifier | `scikit-learn` | BSD-3 (K) | TF-IDF + logistic regression baseline and fallback model | Low |
| Explainability for the baseline | `shap/shap` https://github.com/shap/shap | MIT (K) | Token attributions for the baseline. Our LLM's explanations use verified quotes instead | Low |
| OCR (screenshots) | `straussmaximilian/ocrmac` (macOS Vision) | MIT (K) | Fast local OCR on Mac with no model download | Low |
| OCR (Hindi) | Tesseract + `hin` traineddata; `JaidedAI/EasyOCR` | Apache-2.0 (K) | Devanagari text in screenshots | Low–Med |
| Web extraction | `adbar/trafilatura` https://github.com/adbar/trafilatura | Apache-2.0 since v1.8 (K, verify) | Extract job text from a URL | Low |
| Domain / WHOIS | `richardpenman/whois` (python-whois) | MIT (K) | Domain age. Newly registered domains are a strong red flag | Low |
| DNS / mail auth | `rthalley/dnspython`; `domainaware/checkdmarc` | ISC / Apache-2.0 (K) | MX, SPF and DMARC presence on the recruiter's domain | Low |
| Domain parsing / look-alikes | `john-kurkowski/tldextract`; `rapidfuzz/RapidFuzz` | BSD-3 / MIT (K) | Detect `tcs-careers-hr.in` vs `tcs.com` | Low |
| PII redaction | `microsoft/presidio` | MIT (K) | Strip phone numbers, emails and names from collected real examples | Med |
| Near-duplicate removal (leak prevention) | `ekzhu/datasketch` (MinHash LSH) | MIT (K) | Cluster near-duplicates before the train/test split | Low |
| Evaluation | `scikit-learn.metrics`; `huggingface/evaluate` | BSD-3 / Apache-2.0 (K) | F1, PR-AUC, calibration (ECE computed by hand) | Low |
| UI | `gradio-app/gradio` or Streamlit | Apache-2.0 (K) | Fastest accessible UI in 48 h | Low |
| **Avoid** | `cleanlab` | AGPL-3.0 (K) | Copyleft. Write simple label-noise checks ourselves | — |

**Fake-job detection repos and papers:** the research mostly uses **EMSCAD** with BERT or LSTM models and reports F1 ≈ 0.93 [S27][S28][S29]. These are useful only as **baselines to beat or compare against**. Classifying EMSCAD is a saturated benchmark and should not be our contribution.

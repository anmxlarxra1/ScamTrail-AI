# ScamTrail submission kit

All numbers come from `intel/results/RESULTS.md` (frozen tests, scored once). Synthetic sets are labelled as such.

## Unstop submission text
**Title:** ScamTrail: early-warning analyst for fake jobs and internships (English, Hinglish, Hindi)
**Challenge:** Track 01 – AI for Trust & Security · PS 01
**Problem:** Students lose money to fake jobs mainly in the WhatsApp/Telegram chat after a posting ("you're selected", then a "refundable registration fee"), often in Hinglish. Keyword tools score English postings and miss this; our audit found the original app scored a Hinglish fee + Aadhaar request 18/100.
**Solution:** Paste a posting, chat, email, SMS or screenshot. ScamTrail returns a verdict (or "not enough information"), the scam-journey stage, red flags as exact quotes verified against the input, a plain explanation in the user's language and a safe next step (1930 / cybercrime.gov.in). Replay shows the warning appearing before the money request.
**Adaption:** Adaptive Data turned 971 real EMSCAD postings into training examples (part localised to India/Hindi); Invent-a-Dataset generated targeted chats, hard negatives, ambiguous and Hinglish examples; AutoScientist fine-tuned Qwen3.5-4B (2 runs, LoRA). 123 credits for data; training free (event voucher).
**Results (frozen tests):** 291 real postings: F1 0.83 at 2% false positives (classic ML component alone 0.81; original app 0.76 at 9%). Adaption training raised the LLM's real-posting F1 0.19 → 0.40 and cut Hinglish false alarms 10% → 0%. Synthetic chats: warning before the money request in 83% (original app 21%). Evidence quotes verified 98.5%.
**Links:**
- Live demo (cloud): https://anmxlarxra1--scamtrail-ai-web.us-east.modal.run (Modal free CPU; independent of our laptops; ~10-15 s wake-up, ~25-50 s per analysis; limited by a $1 free credit)
- Fallback demo: https://boracic-jocelynn-netherward.ngrok-free.dev (team's MacBook via ngrok, only while it is on)
- Trained model (LoRA + card): https://huggingface.co/anmol-arora/ScamTrail-AI-LoRA
- Demo video: `docs/demo/scamtrail_demo.mp4` (upload to YouTube and paste the link)
- Evidence: `SUBMISSION.md`, `intel/results/RESULTS.md`, Model & evidence page (`/model`)

## 20 judge questions
1. **Is the trained model doing the work, or the old classifier?** On real postings the classic ML component does most of it (0.81 F1 alone vs 0.83 hybrid; the LLM adds 3 frauds, 1 false alarm). The trained LLM is what handles chats, Hinglish/Hindi, early warning, evidence quotes and stage, where the classic model fails (Hinglish F1 0.25).
2. **What did Adaption training add, measured?** Same base model before vs after: real-posting F1 0.19 → 0.40, Hinglish false alarms 10% → 0%, third-party false alarms 32% → 14%, false alarms on legitimate chat prefixes 9.5% → 4.8%, grounding 96% → 98.5%, stage accuracy up on 3 of 4 sets.
3. **Why is the trained model's recall on real postings only 0.26?** Our output format requires a verbatim red-flag quote; many real EMSCAD frauds contain none (their signal is statistical). The model's risk scores are bimodal (5-15 or 85-95), so no threshold fixes it. We kept the classic model for that signal instead of hiding the gap.
4. **Did you tune on the test set?** No. Selection rules and the hybrid were committed before final test numbers (git: `8d3add4`, `0e083c7`). The classic-only comparison is post-hoc and labelled as such.
5. **Your dev numbers looked better than test. Why?** One dev group of 20 near-identical fraud postings inflated dev recall (0.62); per group it was 0.35. We disclose it.
6. **How did you choose Run 2 over Run 1?** They tied on the pre-set dev rules; a lower-false-positive tie-break, added after the tie and decided by one posting, picked Run 2. In practice they perform the same on dev.
7. **Leakage?** Tests frozen and hashed before any training data; never uploaded to Adaption; MinHash dedup of all training rows against all test items; 0 exact copies; 6 real test postings had a similar training posting (Jaccard ≥ 0.5): excluding them leaves F1 at 0.83.
8. **Isn't a 100% Hinglish score suspicious?** Yes, the authored sets are small (n = 8-26) and written by us, so several systems hit the ceiling; we do not claim they separate B, C and D. The third-party set (n = 159) is the harder multilingual test.
9. **Is any real chat data used?** No public corpus of real recruitment chats exists; chats are synthetic (Invent for training, team-written for testing). Real-world evidence is EMSCAD postings.
10. **EMSCAD is old US/UK data. Does it transfer to India?** Unknown; that is a limitation. India coverage comes from localised and synthetic data only.
11. **Hallucinated evidence?** Every quote is checked server-side; quotes not found word for word are dropped and the UI says how many were hidden.
12. **What happens on thin evidence?** "Not enough information" plus a concrete verification step; short openers are not called scams.
13. **False alarms on genuine offers?** 2% on real genuine postings; candidate questions about fees no longer trigger the rule floor (fixed after browser testing).
14. **Latency?** 7-15 s per analysis on a MacBook Air M4 (4-bit, about 27 tokens/s, prompt prefix cached). Replay costs one call per message.
15. **Can I run it without a Mac?** The adapter is a standard PEFT LoRA for Qwen/Qwen3.5-4B; `intel/scripts/infer_transformers.py` shows CPU/GPU inference with transformers + peft (written, not tested here: no torch on the dev Mac).
16. **Privacy?** Inference is local; no third-party AI API. Public demo mode never stores visitor text; stored history redacts Aadhaar/PAN/OTP/account numbers.
17. **Security of the demo?** Public mode blocks deletes and demo-data writes; same-origin API proxy; no secrets in the repo (scanned history).
18. **Does it verify companies or domains?** No; the UI marks company names and domains as "not verified". Registry checks are future work (competitors like Apna do this on-platform).
19. **How is this different from Norton Genie or Apna Safety?** Off-platform chats and posts, recruitment-specific stages, Hinglish/Hindi, quoted evidence, honest uncertainty and a published evaluation. Weaker: no identity verification, not hosted at scale.
20. **What would you do next?** Real (consented, redacted) chat data from college placement cells; drop the verbatim-quote requirement for posting-level fraud signals; a WhatsApp forward bot; hosted inference.

## Deployment facts (verified 11 Dec)
- Hugging Face Docker/Gradio Spaces on free CPU now require a PRO subscription (HTTP 402 on create), so the prepared Space package (`deploy/hf-space/`) is ready but not deployed. Static Spaces are free but cannot run the model.
- Adaption cannot host custom LoRAs; Vercel/Render free tiers lack memory for a 4B model.
- Live demo = this Mac via ngrok: measured 6.8-15.8 s per analysis through the public URL; one analysis at a time, up to 4 queued, extra requests get HTTP 429; public mode stores nothing and blocks deletes. ngrok's notice page shows the host's public IP.

## Live demo (optional, your decision)
`PUBLIC=1 ./start_demo.sh`, then `ngrok http 5173` in another terminal. Visitor text is never stored; deletes are blocked. The Mac must stay on and awake.

---
license: other   # Invent rows: generated with Adaption (check Adaption terms); EMSCAD-derived rows: see note
language: [en, hi]
tags: [recruitment-fraud, synthetic, hinglish, adaption, invent-a-dataset]
---
# ScamTrail training data (v2)
`train_v2.jsonl`: prompt/completion SFT rows with metadata (source, language, verdict, artifact type).
- 1,036 rows generated with **Adaption Invent-a-Dataset** (synthetic; fictional names, numbers, domains).
- 964 rows derived from **EMSCAD** postings with **Adaption Adaptive Data** (EMSCAD: University of the Aegean; HF mirror lists CC0 — confirm the original terms before redistributing these rows, or publish the Invent rows only).
QC: schema-valid JSON, every evidence quote verbatim in the artifact, labels match EMSCAD human labels, PII repaired, near-duplicates of test items removed. Test sets are NOT included.

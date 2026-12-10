# ScamTrail training dataset v1 (pre-s1 snapshot: 996 rows; final merge adds Invent s1 postings)

## Provenance (all rows labelled by source; registry: data/SOURCES.csv)
| Source | Adaption tool | Input | Output rows | Accepted |
|---|---|---|---|---|
| Real EMSCAD postings (train split only, 1 per near-dup group) | **Adaptive Data** (dedup on, rephrase off, reasoning traces off, label-guided context, 20% localised IN/hi) | 450 | 541 | 470 (37 Hindi) |
| Early-stage recruiter chats | **Invent-a-Dataset** | 320 | 320 | 292 |
| Hard negatives (legit that looks risky) | **Invent-a-Dataset** | 160 | 160 | 159 |
| Short / ambiguous first messages | **Invent-a-Dataset** | 80 | 80 | 75 |
| India postings incl. subtle scams | **Invent-a-Dataset** | 240 | pending | pending |

## Local QC (scripts/qc_train.py), applied to every row
Schema validity; every evidence quote must be a verbatim substring (7 ungrounded tactics removed, 2 rows dropped);
EMSCAD verdict must match the human label (0 conflicts); held-out task-scam family excluded (15 rows);
PII: 51 rows repaired with fictional values (identical replacement in text and evidence), none kept raw;
near-duplicates (MinHash J>=0.6) within training (40) and against ALL test+dev items (1) dropped; 28 invalid JSON dropped.

## Composition (996)
Verdicts: likely_scam 375, likely_legit 504, suspicious 79, insufficient_info 38.
Artifacts: job_post 505, chat 336, sms 64, email 32, offer_letter 10.
Chat stages: 192 of 365 chats end BEFORE any money/ID request (early-warning training signal).
Languages: en 861, hinglish 49, hi 37 (Hinglish under-delivered by Invent vs the 45% requested: known limitation).
Tokens (Qwen tokenizer): 619k prompt + 165k completion.

## Adaption platform quality evidence
Invent s3: grade B (score 7.5 vs 8.0 before), diversity dcscore 0.175 (100-sample). Further slices: see results/adaption_insights.json.

## Isolation
Frozen tests (SHA256SUMS) and dev sets were never uploaded or used in prompts; Invent prompts describe tactics only.

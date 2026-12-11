# ScamTrail evaluation results

A = existing ScamShield (TF-IDF+LR retrained on grouped split + rules). B = Qwen3.5-4B, no training. C = Qwen3.5-4B + Adaption AutoScientist LoRA (Run 2). D = hybrid fixed on dev: C OR classic ML p>=0.5. Same inputs; B/C share prompt, greedy decoding and parser.
Positive = likely_scam or suspicious. 95% CIs: 1,000x bootstrap. Synthetic sets are small: read CIs.

**Method notes.** Test sets were frozen and hashed before any training data existed and never sent to Adaption. Selection used dev data only: Run 1 and Run 2 tied on the pre-set rules; a lower-FPR tie-break (added after the tie, decided by one posting) chose Run 2. Dev EMSCAD recall (0.62) was inflated by one 20-posting template group; counted one posting per group it was 0.35 (C) vs 0.13 (B). Because C alone trailed the classic model on real postings in dev, hybrid D (C OR classic ML p>=0.5) was fixed on dev (commit 0e083c7) before the final C test numbers, then applied once. Leakage audit: 0 exact copies of test items in training; 6 real test postings have a training neighbour with Jaccard >= 0.5, so a sensitivity row excludes them.

## Real-world data

| Set | Sys | n | P | R | F1 [95% CI] | FPR | JSON ok | Grounded | Stage acc |
|---|---|---|---|---|---|---|---|---|---|
| EMSCAD real postings (grouped split, 66 fraud groups / 225 genuine) | A | 291 | 0.73 | 0.80 | 0.76 [0.6774, 0.8387] | 0.09 | - | - | - |
| EMSCAD real postings (grouped split, 66 fraud groups / 225 genuine) | B | 291 | 1.00 | 0.11 | 0.19 [0.0656, 0.3077] | 0.00 | 0.9966 | 0.9615 | None |
| EMSCAD real postings (grouped split, 66 fraud groups / 225 genuine) | C | 291 | 0.89 | 0.26 | 0.40 [0.2529, 0.5263] | 0.01 | 0.9966 | 0.9848 | None |
| EMSCAD real postings (grouped split, 66 fraud groups / 225 genuine) | D | 291 | 0.93 | 0.76 | 0.83 [0.75, 0.8991] | 0.02 | - | - | - |
| EMSCAD real postings minus 6 with a near-duplicate in training (sensitivity check) | A | 285 | 0.72 | 0.79 | 0.75 [0.6719, 0.8299] | 0.09 | - | - | - |
| EMSCAD real postings minus 6 with a near-duplicate in training (sensitivity check) | B | 285 | 1.00 | 0.11 | 0.20 [0.0845, 0.3333] | 0.00 | - | - | - |
| EMSCAD real postings minus 6 with a near-duplicate in training (sensitivity check) | C | 285 | 0.89 | 0.27 | 0.42 [0.2609, 0.5455] | 0.01 | - | - | - |
| EMSCAD real postings minus 6 with a near-duplicate in training (sensitivity check) | D | 285 | 0.94 | 0.74 | 0.83 [0.75, 0.8991] | 0.01 | - | - | - |

**Fair component comparison (post-hoc, same 291 real postings):** classic ML alone F1 0.81 [0.7216, 0.8833] (recall 0.71, FPR 0.01). The hybrid D adds 3 frauds caught only by the trained LLM and 1 extra false alarm(s): on real postings the hybrid's gain over its classic component is small and within the confidence intervals. The trained LLM's measured value is on multilingual messages, chats, false-alarm reduction, evidence and stage.

## Synthetic / external test sets (not real-world evidence)

| Set | Sys | n | P | R | F1 [95% CI] | FPR | JSON ok | Grounded | Stage acc |
|---|---|---|---|---|---|---|---|---|---|
| Authored EN artifacts | A | 26 | 0.87 | 0.81 | 0.84 [0.64, 0.9474] | 0.20 | - | - | - |
| Authored EN artifacts | B | 26 | 1.00 | 0.88 | 0.93 [0.8148, 1.0] | 0.00 | 1.0 | 1.0 | 0.6923 |
| Authored EN artifacts | C | 26 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | 1.0 | 1.0 | 0.8077 |
| Authored EN artifacts | D | 26 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | - | - | - |
| Authored Hinglish + Hindi | A | 24 | 1.00 | 0.14 | 0.25 [0.0, 0.5333] | 0.00 | - | - | - |
| Authored Hinglish + Hindi | B | 24 | 0.93 | 1.00 | 0.97 [0.8696, 1.0] | 0.10 | 1.0 | 1.0 | 0.6667 |
| Authored Hinglish + Hindi | C | 24 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | 1.0 | 1.0 | 0.7083 |
| Authored Hinglish + Hindi | D | 24 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | - | - | - |
| Unseen family: task scams | A | 8 | 1.00 | 0.50 | 0.67 [0.2222, 0.9333] | 0.00 | - | - | - |
| Unseen family: task scams | B | 8 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | 1.0 | 1.0 | 0.75 |
| Unseen family: task scams | C | 8 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | 1.0 | 1.0 | 0.875 |
| Unseen family: task scams | D | 8 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | - | - | - |
| Authored India postings | A | 14 | 0.88 | 0.88 | 0.88 [0.6667, 1.0] | 0.17 | - | - | - |
| Authored India postings | B | 14 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | 1.0 | 1.0 | 0.9286 |
| Authored India postings | C | 14 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | 1.0 | 1.0 | 0.7857 |
| Authored India postings | D | 14 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | - | - | - |
| Third-party code-mixed (MIT) | A | 159 | 0.67 | 0.29 | 0.40 [0.2889, 0.52] | 0.11 | - | - | - |
| Third-party code-mixed (MIT) | B | 159 | 0.68 | 0.90 | 0.78 [0.7006, 0.8462] | 0.32 | 0.9182 | 0.9926 | None |
| Third-party code-mixed (MIT) | C | 159 | 0.79 | 0.71 | 0.75 [0.661, 0.8286] | 0.14 | 0.9371 | 1.0 | None |
| Third-party code-mixed (MIT) | D | 159 | 0.77 | 0.74 | 0.76 [0.6719, 0.8321] | 0.17 | - | - | - |

## Early warning (scam chats: flagged on the messages BEFORE the money/ID request)

| Sys | chats | warned before payment | rate | mean lead (messages) | legit-prefix FPR |
|---|---|---|---|---|---|
| A | 24 | 5 | 0.21 | 0.46 | 0.0476 |
| B | 24 | 20 | 0.83 | 1.88 | 0.0952 |
| C | 24 | 20 | 0.83 | 1.46 | 0.0476 |
| D | 24 | 20 | 0.83 | 1.46 | 0.0476 |

## By language (authored sets T2+T3+T5)

| Sys | lang | n | R | F1 | FPR |
|---|---|---|---|---|---|
| A | en | 38 | 0.83 | 0.84 | 0.20 |
| A | hinglish | 22 | 0.23 | 0.38 | 0.00 |
| A | hi | 4 | 0.00 | 0.00 | 0.00 |
| B | en | 38 | 0.91 | 0.95 | 0.00 |
| B | hinglish | 22 | 1.00 | 0.96 | 0.11 |
| B | hi | 4 | 1.00 | 1.00 | 0.00 |
| C | en | 38 | 1.00 | 1.00 | 0.00 |
| C | hinglish | 22 | 1.00 | 1.00 | 0.00 |
| C | hi | 4 | 1.00 | 1.00 | 0.00 |
| D | en | 38 | 1.00 | 1.00 | 0.00 |
| D | hinglish | 22 | 1.00 | 1.00 | 0.00 |
| D | hi | 4 | 1.00 | 1.00 | 0.00 |

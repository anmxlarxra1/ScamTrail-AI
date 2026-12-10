# ScamTrail evaluation results

A = existing ScamShield (TF-IDF+LR retrained on grouped split + rules). B = Qwen3.5-4B, no training. C = Qwen3.5-4B + Adaption AutoScientist LoRA. Same inputs; B/C share prompt, greedy decoding and parser.
Positive = likely_scam or suspicious. 95% CIs: 1,000x bootstrap. Synthetic sets are small: read CIs.

## Real-world data

| Set | Sys | n | P | R | F1 [95% CI] | FPR | JSON ok | Grounded | Stage acc |
|---|---|---|---|---|---|---|---|---|---|
| EMSCAD real postings (grouped split, 66 fraud groups / 225 genuine) | A | 291 | 0.73 | 0.80 | 0.76 [0.6774, 0.8387] | 0.09 | - | - | - |
| EMSCAD real postings (grouped split, 66 fraud groups / 225 genuine) | B | 291 | 1.00 | 0.11 | 0.19 [0.0656, 0.3077] | 0.00 | 0.9966 | 0.9615 | None |

## Synthetic / external test sets (not real-world evidence)

| Set | Sys | n | P | R | F1 [95% CI] | FPR | JSON ok | Grounded | Stage acc |
|---|---|---|---|---|---|---|---|---|---|
| Authored EN artifacts | A | 26 | 0.87 | 0.81 | 0.84 [0.64, 0.9474] | 0.20 | - | - | - |
| Authored EN artifacts | B | 26 | 1.00 | 0.88 | 0.93 [0.8148, 1.0] | 0.00 | 1.0 | 1.0 | 0.6923 |
| Authored Hinglish + Hindi | A | 24 | 1.00 | 0.14 | 0.25 [0.0, 0.5333] | 0.00 | - | - | - |
| Authored Hinglish + Hindi | B | 24 | 0.93 | 1.00 | 0.97 [0.8696, 1.0] | 0.10 | 1.0 | 1.0 | 0.6667 |
| Unseen family: task scams | A | 8 | 1.00 | 0.50 | 0.67 [0.2222, 0.9333] | 0.00 | - | - | - |
| Unseen family: task scams | B | 8 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | 1.0 | 1.0 | 0.75 |
| Authored India postings | A | 14 | 0.88 | 0.88 | 0.88 [0.6667, 1.0] | 0.17 | - | - | - |
| Authored India postings | B | 14 | 1.00 | 1.00 | 1.00 [1.0, 1.0] | 0.00 | 1.0 | 1.0 | 0.9286 |
| Third-party code-mixed (MIT) | A | 159 | 0.67 | 0.29 | 0.40 [0.2889, 0.52] | 0.11 | - | - | - |
| Third-party code-mixed (MIT) | B | 159 | 0.68 | 0.90 | 0.78 [0.7006, 0.8462] | 0.32 | 0.9182 | 0.9926 | None |

## Early warning (scam chats: flagged on the messages BEFORE the money/ID request)

| Sys | chats | warned before payment | rate | mean lead (messages) | legit-prefix FPR |
|---|---|---|---|---|---|
| A | 24 | 5 | 0.21 | 0.46 | 0.0476 |
| B | 24 | 20 | 0.83 | 1.88 | 0.0952 |

## By language (authored sets T2+T3+T5)

| Sys | lang | n | R | F1 | FPR |
|---|---|---|---|---|---|
| A | en | 38 | 0.83 | 0.84 | 0.20 |
| A | hinglish | 22 | 0.23 | 0.38 | 0.00 |
| A | hi | 4 | 0.00 | 0.00 | 0.00 |
| B | en | 38 | 0.91 | 0.95 | 0.00 |
| B | hinglish | 22 | 1.00 | 0.96 | 0.11 |
| B | hi | 4 | 1.00 | 1.00 | 0.00 |

# ScamTrail evaluation results

A = existing ScamShield (TF-IDF+LR retrained on grouped split + rules). B = Qwen3.5-4B, no training. C = Qwen3.5-4B + Adaption AutoScientist LoRA. Same inputs; B/C share prompt, greedy decoding and parser.
Positive = likely_scam or suspicious. 95% CIs: 1,000x bootstrap. Synthetic sets are small: read CIs.

## Real-world data

| Set | Sys | n | P | R | F1 [95% CI] | FPR | JSON ok | Grounded | Stage acc |
|---|---|---|---|---|---|---|---|---|---|
| EMSCAD real postings (grouped split, 66 fraud groups / 225 genuine) | A | 291 | 0.73 | 0.80 | 0.76 [0.6774, 0.8387] | 0.09 | - | - | - |

## Synthetic / external test sets (not real-world evidence)

| Set | Sys | n | P | R | F1 [95% CI] | FPR | JSON ok | Grounded | Stage acc |
|---|---|---|---|---|---|---|---|---|---|
| Authored EN artifacts | A | 26 | 0.87 | 0.81 | 0.84 [0.64, 0.9474] | 0.20 | - | - | - |
| Authored Hinglish + Hindi | A | 24 | 1.00 | 0.14 | 0.25 [0.0, 0.5333] | 0.00 | - | - | - |
| Unseen family: task scams | A | 8 | 1.00 | 0.50 | 0.67 [0.2222, 0.9333] | 0.00 | - | - | - |
| Authored India postings | A | 14 | 0.88 | 0.88 | 0.88 [0.6667, 1.0] | 0.17 | - | - | - |
| Third-party code-mixed (MIT) | A | 159 | 0.67 | 0.29 | 0.40 [0.2889, 0.52] | 0.11 | - | - | - |

## Early warning (scam chats: flagged on the messages BEFORE the money/ID request)

| Sys | chats | warned before payment | rate | mean lead (messages) | legit-prefix FPR |
|---|---|---|---|---|---|
| A | 24 | 5 | 0.21 | 0.46 | 0.0476 |

## By language (authored sets T2+T3+T5)

| Sys | lang | n | R | F1 | FPR |
|---|---|---|---|---|---|
| A | en | 38 | 0.83 | 0.84 | 0.20 |
| A | hinglish | 22 | 0.23 | 0.38 | 0.00 |
| A | hi | 4 | 0.00 | 0.00 | 0.00 |

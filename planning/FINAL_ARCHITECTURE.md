# FINAL ARCHITECTURE

There are no new services apart from one local model server. The teammate's code paths stay unchanged.

```
intel/                         ← NEW, independent of the app (develop + evaluate here first)
  .env                         ADAPTION_API_KEY, HF_TOKEN (gitignored; you fill these in)
  requirements.txt             adaption, mlx-lm, datasketch (isolated venv: intel/.venv)
  schema.py                    label enums + JSON validator + grounding check (shared by QC, eval, backend)
  data/test/*.jsonl            frozen test sets + SHA256SUMS
  data/train/*.jsonl           Invent output → QC'd → train.jsonl
  scripts/
    01_freeze_tests.py         hash + leakage clusters
    02_invent.py               estimate → (approve) → run; writes raw rows
    03_qc.py                   schema, grounding, PII scan, MinHash vs tests
    04_adapt_and_train.py      Adaptive Data → AutoScientist (estimate first)
    05_download_convert.py     .tgz → PEFT → MLX (fuse, 4-bit)
  eval/run_eval.py             systems A/B/C × test sets × prefix eval → results/
  results/                     metrics JSON + RESULTS.md (source for slides/demo)

Inference:  mlx_lm.server (OpenAI-compatible, localhost:8080)
            serves base (system B) or base+adapter (system C)

backend/ (existing, additive changes only)
  app/services/conversation_model.py   NEW: httpx → mlx server, JSON parse+repair(1 retry),
                                       grounding filter, stage→next-move lookup table,
                                       fallback to the existing analyzer if the server is down
  app/api/routes_analysis.py           +1 route: POST /api/analyze/conversation
  app/schemas/analysis.py              +ConversationResult schema
  tests/test_conversation.py           mocked model server

frontend/ (existing, additive)
  src/components/ConversationReport.jsx  stage timeline, highlighted evidence, earliest warning,
                                         "baseline said X" comparison chip
  src/pages/Analyzer.jsx                 + "Conversation" input tab
```

## How the pieces fit

- **Risk fusion:** final verdict = model verdict, **with a minimum set by existing hard rules**. If a payment or identity rule fires, the verdict is at least `suspicious`. The rule engine stays useful and its result can be explained.
- **Uncertainty:** the model's `insufficient_info` verdict passes straight through to the UI. If JSON is still invalid after one retry, the UI shows the baseline result with a note.
- **Privacy:** conversation text is redacted with `redact_sensitive` before it is stored. Inference is local, so no text leaves the machine.
- **Deployment:** a laptop runs the app and the model. A recorded video is the backup. Public hosting is P2; it would need auth on history/delete first (see `CODE_AUDIT.md`).
- **Shared code:** the `intel/schema.py` validator is copied into `backend/app/services/` at integration time, so the backend does not import from `intel/`.

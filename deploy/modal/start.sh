#!/usr/bin/env bash
set -euo pipefail
# llama.cpp image keeps its shared libraries next to the binary
export LD_LIBRARY_PATH=/app:${LD_LIBRARY_PATH:-}
/app/llama-server -m /srv/models/Qwen3.5-4B-Q4_K_M.gguf --lora /srv/models/scamtrail-lora.gguf \
  --host 127.0.0.1 --port 8080 -c 4096 -np 1 -t "$(nproc)" --temp 0 --jinja --chat-template-kwargs '{"enable_thinking":false}' &
cd /srv/backend
export PUBLIC_DEMO=1 SERVE_STATIC_DIR=/srv/ui SCAMTRAIL_MODEL_URL=http://127.0.0.1:8080/v1/chat/completions \
  SCAMTRAIL_TIMEOUT_S=180 SCAMTRAIL_MAX_QUEUE=4 SCAMTRAIL_EXPECTED_SECONDS="${SCAMTRAIL_EXPECTED_SECONDS:-40}" \
  SCAMTRAIL_HOST_NOTE="free cloud CPU; after 2 idle minutes the first visit wakes the server (about 1 min)" \
  SCAMTRAIL_MODEL_LABEL="ScamTrail: Qwen3.5-4B + Adaption LoRA (llama.cpp, 4-bit, cloud CPU)" \
  MODEL_PATH=/srv/backend/trained_models/retrained_local/fraud_model.joblib METRICS_PATH=/srv/backend/trained_models/retrained_local/metrics.json \
  DATABASE_URL=sqlite:////tmp/scamtrail.db
exec /srv/venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 7860

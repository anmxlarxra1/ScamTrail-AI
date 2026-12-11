#!/usr/bin/env bash
set -euo pipefail
# llama.cpp image keeps its shared libraries next to the binary
export LD_LIBRARY_PATH=/app:${LD_LIBRARY_PATH:-}
# Base model: official-quality 4-bit GGUF of Qwen/Qwen3.5-4B (the model our LoRA was trained on), downloaded at start.
/srv/venv/bin/python -c "from huggingface_hub import hf_hub_download as d; d('unsloth/Qwen3.5-4B-GGUF','Qwen3.5-4B-Q4_K_M.gguf', local_dir='/srv/models')"
/app/llama-server -m /srv/models/Qwen3.5-4B-Q4_K_M.gguf --lora /srv/models/scamtrail-lora.gguf \
  --host 127.0.0.1 --port 8080 -c 4096 -np 1 -t "$(nproc)" --temp 0 --jinja --chat-template-kwargs '{"enable_thinking":false}' &
cd /srv/backend
export PUBLIC_DEMO=1 SERVE_STATIC_DIR=/srv/ui SCAMTRAIL_MODEL_URL=http://127.0.0.1:8080/v1/chat/completions \
  SCAMTRAIL_TIMEOUT_S=300 SCAMTRAIL_MAX_QUEUE=3 SCAMTRAIL_EXPECTED_SECONDS="${SCAMTRAIL_EXPECTED_SECONDS:-75}" \
  SCAMTRAIL_HOST_NOTE="free 2-vCPU cloud host" SCAMTRAIL_MODEL_LABEL="ScamTrail: Qwen3.5-4B + Adaption LoRA (llama.cpp, 4-bit, CPU)" \
  MODEL_PATH=/srv/backend/trained_models/retrained_local/fraud_model.joblib METRICS_PATH=/srv/backend/trained_models/retrained_local/metrics.json \
  DATABASE_URL=sqlite:////tmp/scamtrail.db
exec /srv/venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 7860

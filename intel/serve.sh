#!/usr/bin/env bash
# Serve the ScamTrail model locally (OpenAI-compatible) for the backend at :8080.
#   ./serve.sh            -> base model (system B)
#   ./serve.sh adapter    -> base + Adaption-trained LoRA (system C), from models/scamtrail-mlx-adapter
set -euo pipefail
cd "$(dirname "$0")"
MODEL=models/qwen3.5-4b-4bit
ARGS=(--model "$MODEL" --host 127.0.0.1 --port 8080 --temp 0.0 --max-tokens 450 --chat-template-args '{"enable_thinking":false}')
if [ "${1:-}" = "adapter" ]; then ARGS+=(--adapter-path models/scamtrail-mlx-adapter); fi
exec .venv/bin/python -m mlx_lm.server "${ARGS[@]}"

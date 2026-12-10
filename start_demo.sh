#!/usr/bin/env bash
# ScamTrail demo: local model server (:8080) + ScamShield backend (:${API_PORT:-8000}) + frontend (:5173).
#   ./start_demo.sh                 -> uses intel/models/adapter-selected if present, else the untrained base model
#   API_PORT=8001 ./start_demo.sh   -> if port 8000 is busy
#   PUBLIC=1 ./start_demo.sh        -> single-origin build for a tunnel (history/delete endpoints disabled)
set -euo pipefail
cd "$(dirname "$0")"
PORT=${API_PORT:-8000}
ADAPTER=intel/models/adapter-selected
MODE=base; [ -d "$ADAPTER" ] && MODE=adapter
LABEL="Qwen3.5-4B base (untrained)"; [ "$MODE" = adapter ] && LABEL="ScamTrail: Qwen3.5-4B + Adaption AutoScientist LoRA"
cleanup() { kill ${M_PID:-} ${B_PID:-} ${F_PID:-} 2>/dev/null || true; }
trap cleanup EXIT INT TERM
if [ "$MODE" = adapter ]; then
  (cd intel && .venv/bin/python -m mlx_lm.server --model models/qwen3.5-4b-4bit --adapter-path models/adapter-selected \
     --host 127.0.0.1 --port 8080 --temp 0.0 --max-tokens 450 --chat-template-args '{"enable_thinking":false}') & M_PID=$!
else
  (cd intel && ./serve.sh) & M_PID=$!
fi
(cd backend && PUBLIC_DEMO=${PUBLIC:-0} SCAMTRAIL_MODEL_LABEL="$LABEL" .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT") & B_PID=$!
if [ "${PUBLIC:-0}" = 1 ]; then
  # Single origin for a tunnel: built UI + /api proxy; backend blocks unauthenticated history/delete endpoints.
  (cd frontend && VITE_API_URL=/ npx vite build >/dev/null && DEMO_PUBLIC=1 DEMO_API_TARGET="http://127.0.0.1:$PORT" npx vite preview --host 127.0.0.1) & F_PID=$!
  echo "Public mode: expose ONLY port 5173, e.g.  ngrok http 5173   (you start the tunnel yourself)"
else
  (cd frontend && VITE_API_URL="http://localhost:$PORT" npm run dev) & F_PID=$!
fi
echo "Model: $MODE | API: http://localhost:$PORT | UI: http://localhost:5173/scamtrail"
wait

#!/usr/bin/env bash
# ScamTrail: one command for the whole app (model server + API + UI).
#   ./start_demo.sh            local use  -> http://localhost:<ui>/
#   PUBLIC=1 ./start_demo.sh   single-origin build for a tunnel (you run e.g. `ngrok http <ui>` yourself);
#                              visitors' analyses are never stored, deletes are disabled.
# Ports are chosen automatically (busy ports are skipped); logs go to .demo-logs/.
set -uo pipefail
cd "$(dirname "$0")"
ROOT=$(pwd); LOGS="$ROOT/.demo-logs"; mkdir -p "$LOGS"
PIDS=()
cleanup() { echo; echo "Stopping ScamTrail..."; for p in "${PIDS[@]:-}"; do [ -n "$p" ] && kill "$p" 2>/dev/null; done; }
trap cleanup EXIT INT TERM

busy() { lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1; }
free_port() { local p=$1; while busy "$p"; do p=$((p+1)); done; echo "$p"; }
wait_http() { local url=$1 secs=$2; for _ in $(seq 1 "$secs"); do curl -sf -m 2 "$url" >/dev/null && return 0; sleep 1; done; return 1; }

[ -x backend/.venv/bin/python ] || { echo "Run ./start.sh once first (creates backend/.venv and installs the UI)."; exit 1; }

# 1) Model server (reuse a running one on 8080, else start one)
ADAPTER=intel/models/adapter-selected
LABEL="Qwen3.5-4B base (untrained)"; [ -d "$ADAPTER" ] && LABEL="ScamTrail: Qwen3.5-4B + Adaption AutoScientist LoRA"
MPORT=8080
if wait_http "http://127.0.0.1:$MPORT/v1/models" 1; then
  echo "[ok] Reusing model server on :$MPORT"
elif [ -x intel/.venv/bin/python ] && [ -d intel/models/qwen3.5-4b-4bit ]; then
  MPORT=$(free_port 8080)
  ARGS=(--model models/qwen3.5-4b-4bit --host 127.0.0.1 --port "$MPORT" --temp 0.0 --max-tokens 450 --chat-template-args '{"enable_thinking":false}')
  [ -d "$ADAPTER" ] && ARGS+=(--adapter-path models/adapter-selected)
  (cd intel && exec .venv/bin/python -m mlx_lm.server "${ARGS[@]}") >"$LOGS/model.log" 2>&1 & PIDS+=($!)
  echo "[..] Starting model server on :$MPORT ($LABEL)"
else
  echo "[!] intel/ model not installed: ScamTrail page will show 'model offline' (classic analyzer still works)"
fi

# 2) API
API=$(free_port "${API_PORT:-8000}")
(cd backend && PUBLIC_DEMO="${PUBLIC:-0}" SCAMTRAIL_MODEL_URL="http://127.0.0.1:$MPORT/v1/chat/completions" \
  SCAMTRAIL_MODEL_LABEL="$LABEL" CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174" \
  exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "$API") >"$LOGS/api.log" 2>&1 & PIDS+=($!)
if ! wait_http "http://127.0.0.1:$API/api/health" 60; then echo "[x] API failed to start:"; tail -20 "$LOGS/api.log"; exit 1; fi
echo "[ok] API on :$API (public mode: ${PUBLIC:-0})"

# 3) UI
UI=$(free_port 5173)
if [ "${PUBLIC:-0}" = 1 ]; then
  (cd frontend && VITE_API_URL=/ npx vite build >"$LOGS/build.log" 2>&1 && \
     DEMO_PUBLIC=1 DEMO_API_TARGET="http://127.0.0.1:$API" exec npx vite preview --host 127.0.0.1 --port "$UI" --strictPort) >"$LOGS/ui.log" 2>&1 & PIDS+=($!)
  wait_http "http://127.0.0.1:$UI/" 120 || { echo "[x] UI failed:"; tail -20 "$LOGS/build.log" "$LOGS/ui.log"; exit 1; }
  wait_http "http://127.0.0.1:$UI/api/health" 10 || { echo "[x] UI cannot reach API through the proxy"; exit 1; }
else
  (cd frontend && VITE_API_URL="http://localhost:$API" exec npx vite --port "$UI" --strictPort) >"$LOGS/ui.log" 2>&1 & PIDS+=($!)
  wait_http "http://localhost:$UI/" 60 || { echo "[x] UI failed:"; tail -20 "$LOGS/ui.log"; exit 1; }
fi
[ "$MPORT" ] && (wait_http "http://127.0.0.1:$MPORT/v1/models" 120 && echo "[ok] Model ready") &

echo "============================================================"
echo "  ScamTrail      http://localhost:$UI/"
echo "  Analyse        http://localhost:$UI/scamtrail"
echo "  API docs       http://localhost:$API/docs"
[ "${PUBLIC:-0}" = 1 ] && echo "  Public tunnel  run in another terminal:  ngrok http $UI"
echo "  Logs           $LOGS/   (Ctrl+C stops everything)"
echo "============================================================"
wait

#!/usr/bin/env bash
# ScamTrail: one command for the whole app (model server + API + UI).
#   ./start_demo.sh            local use  -> http://localhost:<ui>/
#   PUBLIC=1 ./start_demo.sh   single-origin build for a tunnel (you run e.g. `ngrok http <ui>` yourself);
#                              visitors' analyses are never stored, deletes are disabled.
# Ports are chosen automatically (busy ports are skipped); logs go to .demo-logs/.
set -uo pipefail
cd "$(dirname "$0")"
ROOT=$(pwd); LOGS="$ROOT/.demo-logs"; mkdir -p "$LOGS"
PIDFILE="$LOGS/pids"
# Restart-safe: stop processes left by a previous run of THIS launcher (tracked in the pid file only).
if [ -f "$PIDFILE" ]; then
  while read -r p; do [ -n "$p" ] && kill "$p" 2>/dev/null && pkill -P "$p" 2>/dev/null; done < "$PIDFILE"; sleep 1; rm -f "$PIDFILE"
fi
PIDS=()
track() { PIDS+=("$1"); echo "$1" >> "$PIDFILE"; }
cleanup() { echo; echo "Stopping ScamTrail..."; for p in "${PIDS[@]:-}"; do [ -n "$p" ] && pkill -P "$p" 2>/dev/null; kill "$p" 2>/dev/null; done; rm -f "$PIDFILE"; }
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
  (cd intel && exec .venv/bin/python -m mlx_lm.server "${ARGS[@]}") >"$LOGS/model.log" 2>&1 & track $!
  echo "[..] Starting model server on :$MPORT ($LABEL)"
else
  echo "[!] intel/ model not installed: ScamTrail page will show 'model offline' (classic analyzer still works)"
fi

# 2) API
API=$(free_port "${API_PORT:-8000}")
(cd backend && PUBLIC_DEMO="${PUBLIC:-0}" SCAMTRAIL_MODEL_URL="http://127.0.0.1:$MPORT/v1/chat/completions" \
  SCAMTRAIL_MODEL_LABEL="$LABEL" CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174" \
  exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "$API") >"$LOGS/api.log" 2>&1 & track $!
if ! wait_http "http://127.0.0.1:$API/api/health" 60; then echo "[x] API failed to start:"; tail -20 "$LOGS/api.log"; exit 1; fi
echo "[ok] API on :$API (public mode: ${PUBLIC:-0})"

# 3) UI
UI=$(free_port 5173)
# UI: always same-origin (`/api` proxied to $API). VITE_API_URL=/ overrides frontend/.env, so no API address
# is ever baked into the bundle. Public mode serves its own build folder (dist-public) that nothing else writes.
export VITE_API_URL=/ DEMO_API_TARGET="http://127.0.0.1:$API"
if [ "${PUBLIC:-0}" = 1 ]; then
  (cd frontend && npx vite build --outDir dist-public --emptyOutDir >"$LOGS/build.log" 2>&1 && \
     DEMO_PUBLIC=1 exec npx vite preview --outDir dist-public --host 127.0.0.1 --port "$UI" --strictPort) >"$LOGS/ui.log" 2>&1 & track $!
  WAIT=180
else
  (cd frontend && exec npx vite --host 127.0.0.1 --port "$UI" --strictPort) >"$LOGS/ui.log" 2>&1 & track $!
  WAIT=60
fi
wait_http "http://127.0.0.1:$UI/" "$WAIT" || { echo "[x] UI failed:"; tail -20 "$LOGS/build.log" "$LOGS/ui.log" 2>/dev/null; exit 1; }
wait_http "http://127.0.0.1:$UI/api/health" 15 || { echo "[x] UI cannot reach the API through /api proxy"; exit 1; }
echo "[ok] UI on :$UI -> /api -> :$API (same origin)"
[ "$MPORT" ] && (wait_http "http://127.0.0.1:$MPORT/v1/models" 120 && echo "[ok] Model ready") &

echo "============================================================"
echo "  ScamTrail      http://127.0.0.1:$UI/"
echo "  Analyse        http://127.0.0.1:$UI/scamtrail"
echo "  API docs       http://localhost:$API/docs"
[ "${PUBLIC:-0}" = 1 ] && echo "  Public tunnel  run in another terminal:  ngrok http $UI"
echo "  Logs           $LOGS/   (Ctrl+C stops everything)"
echo "============================================================"
wait

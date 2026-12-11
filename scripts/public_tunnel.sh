#!/usr/bin/env bash
# Fallback public URL from THIS Mac (works only while the Mac is on, awake and online).
# Requires: ngrok account + `ngrok config add-authtoken <token>` once. Free ngrok URLs change on each start.
set -euo pipefail
cd "$(dirname "$0")/.."
curl -sf -m 3 http://127.0.0.1:5173/api/scamtrail/status >/dev/null || { echo "Start the app first: PUBLIC=1 ./start_demo.sh"; exit 1; }
curl -s http://127.0.0.1:5173/api/scamtrail/status | grep -q '"public_demo":true' || { echo "Refusing: app is not in PUBLIC mode (PUBLIC=1 ./start_demo.sh)"; exit 1; }
caffeinate -dims &   # keep the Mac awake while the tunnel runs
trap 'kill %1 2>/dev/null' EXIT
exec ngrok http 5173 --log stdout --log-format logfmt

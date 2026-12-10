#!/usr/bin/env bash
# ScamShield AI - one-command start for Linux / macOS.   Usage:  ./start.sh
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(pwd)"

say() { printf '%s\n' "$*"; }
say "============================================"
say "  ScamShield AI - Job Fraud Detection System"
say "============================================"

PY=""
for c in python3.13 python3.12 python3.11 python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)'; then PY="$c"; break; fi
done
[ -z "$PY" ] && { say "[ERROR] Python 3.11+ not found. Install it from https://www.python.org/"; exit 1; }
say "[OK] $($PY --version)"
command -v node >/dev/null 2>&1 || { say "[ERROR] Node.js not found. Install the LTS version from https://nodejs.org/"; exit 1; }
say "[OK] Node.js $(node --version)"

[ -f .env ] || { cp .env.example .env; say "[OK] Created .env"; }
[ -f frontend/.env ] || { cp frontend/.env.example frontend/.env; say "[OK] Created frontend/.env"; }

cd backend
[ -x .venv/bin/python ] || { say "[..] Creating virtual environment"; "$PY" -m venv .venv; }
VPY="$ROOT/backend/.venv/bin/python"
if ! cmp -s requirements.txt .venv/.deps_installed 2>/dev/null; then
  say "[..] Installing Python dependencies"
  "$VPY" -m pip install --upgrade pip >/dev/null
  "$VPY" -m pip install -r requirements.txt
  cp requirements.txt .venv/.deps_installed
else
  say "[OK] Python dependencies already installed"
fi

"$VPY" init_db.py

if ! "$VPY" -c "import joblib; joblib.load('trained_models/fraud_model.joblib')" >/dev/null 2>&1; then
  say "[!] No usable trained model found."
  [ -f data/raw/fake_job_postings.csv ] || "$VPY" download_dataset.py || true
  if [ -f data/raw/fake_job_postings.csv ]; then
    say "[..] Training model (2-4 minutes)"; "$VPY" train_model.py
  else
    say "[!] Dataset unavailable: running with RULES ONLY. See README to train later (or: python train_model.py --demo)."
  fi
else
  say "[OK] Trained ML model found"
fi
cd "$ROOT/frontend"
if ! cmp -s package.json node_modules/.deps_installed 2>/dev/null; then
  say "[..] Installing frontend dependencies"; npm install --no-audit --no-fund; cp package.json node_modules/.deps_installed
else
  say "[OK] Frontend dependencies already installed"
fi
cd "$ROOT"

cleanup() { say ""; say "Stopping ScamShield AI..."; kill "${BACK_PID:-}" "${FRONT_PID:-}" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

(cd backend && "$VPY" -m uvicorn app.main:app --host 127.0.0.1 --port 8000) & BACK_PID=$!
(cd frontend && npm run dev) & FRONT_PID=$!
sleep 4
say ""
say "============================================"
say "  Frontend : http://localhost:5173"
say "  Backend  : http://localhost:8000"
say "  API Docs : http://localhost:8000/docs"
say "============================================"
say "Press Ctrl+C to stop."
wait

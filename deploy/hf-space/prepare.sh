#!/usr/bin/env bash
# Assemble the Space folder (deploy/hf-space/build). Uploading it requires your approval and an HF write token:
#   hf upload <user>/scamtrail deploy/hf-space/build . --repo-type space
set -euo pipefail
cd "$(dirname "$0")/../.."
B=deploy/hf-space/build; rm -rf "$B"; mkdir -p "$B/intel/results" "$B/peft-run2"
rsync -a --exclude .venv --exclude '__pycache__' --exclude '*.db' --exclude tests --exclude 'data/raw/' --exclude .DS_Store --exclude .pytest_cache --exclude .env --exclude 'trained_models/fraud_model.joblib' --exclude 'trained_models/metrics.json' --exclude 'trained_models/evaluation_report.json' backend "$B/"
cp intel/results/summary.json intel/results/selection.json intel/results/autoscientist_run1.json intel/results/autoscientist_run2.json "$B/intel/results/"
cp intel/models/peft-run2/adapter_config.json intel/models/peft-run2/adapter_model.safetensors "$B/peft-run2/"
(cd frontend && VITE_API_URL=/ npx vite build --outDir "../$B/ui" --emptyOutDir >/dev/null)
cp deploy/hf-space/Dockerfile deploy/hf-space/start.sh "$B/" && cp deploy/hf-space/SPACE_README.md "$B/README.md"
du -sh "$B"; find "$B" -maxdepth 2 | head -30
grep -rIlE "(API_KEY|TOKEN|SECRET)\s*=\s*[A-Za-z0-9_\-]{8,}|sk-[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}" "$B" && { echo "SECRET FOUND - aborting"; exit 1; } || echo "secret scan: clean"

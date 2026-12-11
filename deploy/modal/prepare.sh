#!/usr/bin/env bash
# Build context for Modal = the verified HF Space package + this Dockerfile/start.sh.
set -euo pipefail
cd "$(dirname "$0")/../.."
deploy/hf-space/prepare.sh >/dev/null
rm -rf deploy/modal/build && cp -R deploy/hf-space/build deploy/modal/build
cp deploy/modal/Dockerfile deploy/modal/start.sh deploy/modal/build/
du -sh deploy/modal/build

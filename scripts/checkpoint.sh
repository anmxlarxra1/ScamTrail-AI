#!/usr/bin/env bash
# Safe checkpoint: commit + push ONLY project source/results paths; skips if nothing changed; verifies the push.
#   scripts/checkpoint.sh "message"                 one checkpoint
#   scripts/checkpoint.sh --loop 900 150            every 900 s, stop after 150 min (or: touch .checkpoint-stop)
# A lock directory prevents concurrent git operations; the pre-commit hook still blocks secrets.
set -uo pipefail
cd "$(dirname "$0")/.."
LOCK=.git/checkpoint.lock
PATHS=(intel/eval intel/scripts intel/results intel/data/dev intel/data/train intel/data/invent_prompts intel/schema.py
       backend/app backend/tests frontend/src frontend/index.html frontend/public docs scripts
       frontend/tailwind.config.js frontend/vite.config.js frontend/package.json frontend/package-lock.json .gitignore
       deploy/hf-space/Dockerfile deploy/hf-space/start.sh deploy/hf-space/prepare.sh deploy/hf-space/SPACE_README.md THIRD_PARTY_NOTICES.md
       README.md SUBMISSION.md CHECKPOINT.md start_demo.sh)

one() {
  mkdir "$LOCK" 2>/dev/null || { echo "checkpoint: busy, skipped"; return 0; }
  trap 'rmdir "$LOCK" 2>/dev/null' RETURN
  git add -- "${PATHS[@]}" 2>/dev/null
  git reset -q -- intel/results/.gpu.lock 2>/dev/null
  if git diff --cached --quiet; then echo "checkpoint: nothing to commit"; return 0; fi
  git commit -q -m "checkpoint: ${1:-auto} ($(date '+%Y-%m-%d %H:%M'))

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" || { echo "checkpoint: commit refused (hook?)"; return 1; }
  local br; br=$(git rev-parse --abbrev-ref HEAD)
  git push -q origin "$br" && git fetch -q origin "$br" && [ "$(git rev-parse HEAD)" = "$(git rev-parse "origin/$br")" ] \
    && echo "checkpoint: pushed $(git rev-parse --short HEAD) to $br" || echo "checkpoint: PUSH NOT VERIFIED"
  echo "$(date '+%F %T') $(git rev-parse --short HEAD) ${1:-auto}" >> .git/checkpoint.log
}

if [ "${1:-}" = "--loop" ]; then
  every=${2:-900}; maxmin=${3:-150}; end=$(( $(date +%s) + maxmin * 60 ))
  while [ "$(date +%s)" -lt "$end" ] && [ ! -f .checkpoint-stop ]; do sleep "$every"; one "auto"; done
  rm -f .checkpoint-stop; echo "checkpoint loop finished"
else
  one "${1:-manual}"
fi

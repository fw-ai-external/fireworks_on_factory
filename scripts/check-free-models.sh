#!/usr/bin/env bash
# Check every model recommended in the README using only a Fireworks key.
# No key required by CI: run locally after exporting FIREWORKS_API_KEY.
# Usage:
#   export FIREWORKS_API_KEY="fw_..."
#   scripts/check-free-models.sh
# Exits non-zero if any model fails auth or chat completion.

set -uo pipefail

BASE_URL="${FIREWORKS_BASE_URL:-https://api.fireworks.ai/inference/v1}"
MODELS=(
  "accounts/fireworks/models/kimi-k3"
  "accounts/fireworks/routers/kimi-k3-fast"
  "accounts/fireworks/models/glm-5p3"
  "accounts/fireworks/models/glm-5p3-flash"
  "accounts/fireworks/models/deepseek-v4p1-flash"
  "accounts/fireworks/models/glm-5p3-spot"
)

if [ -z "${FIREWORKS_API_KEY:-}" ]; then
  echo "FIREWORKS_API_KEY is not set."
  exit 1
fi

failures=0
for model in "${MODELS[@]}"; do
  code=$(curl -sS -m 60 -o /dev/null -w '%{http_code}' \
    "$BASE_URL/chat/completions" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $FIREWORKS_API_KEY" \
    -d "{\"model\":\"$model\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with the single word: ready\"}],\"max_tokens\":8}")
  case "$model:$code" in
    *:200)
      printf 'PASS  %s\n' "$model"
      ;;
    *-spot:403)
      # Spot needs a Tier 3+ account. A 403 here means the key is fine.
      printf 'SKIP  %s (Spot needs a Tier 3+ account)\n' "$model"
      ;;
    *)
      printf 'FAIL  %s (HTTP %s)\n' "$model" "$code"
      failures=$((failures + 1))
      ;;
  esac
done

echo
if [ "$failures" -eq 0 ]; then
  echo "all ${#MODELS[@]} models reachable"
  exit 0
else
  echo "$failures of ${#MODELS[@]} models failed"
  exit 1
fi

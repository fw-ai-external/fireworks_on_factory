#!/usr/bin/env bash
# Verify that a Fireworks API key, endpoint, and tool calling work together.
# Usage:
#   export FIREWORKS_API_KEY="fw_..."
#   scripts/verify_fireworks.sh
# Optional overrides:
#   MODEL=accounts/fireworks/models/kimi-k3 scripts/verify_fireworks.sh
#   FIREWORKS_BASE_URL=https://api.fireworks.ai/inference/v1 scripts/verify_fireworks.sh

set -uo pipefail

BASE_URL="${FIREWORKS_BASE_URL:-https://api.fireworks.ai/inference/v1}"
MODEL="${MODEL:-accounts/fireworks/models/glm-5p3-flash}"

failures=0
pass() { printf 'PASS  %s\n' "$1"; }
fail() { printf 'FAIL  %s\n' "$1"; failures=$((failures + 1)); }

if [ -z "${FIREWORKS_API_KEY:-}" ]; then
  echo "FIREWORKS_API_KEY is not set."
  echo 'Create one at https://app.fireworks.ai/settings/users/api-keys'
  echo 'Then run: export FIREWORKS_API_KEY="fw_your_key_here"'
  exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
  echo "curl is required."
  exit 1
fi

echo "Endpoint: $BASE_URL"
echo "Model:    $MODEL"
echo

post() {
  # post <json> -> prints body to stdout, HTTP code to the last line prefixed with __CODE__
  curl -sS -m 120 -w '\n__CODE__%{http_code}' \
    "$BASE_URL/chat/completions" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $FIREWORKS_API_KEY" \
    -d "$1"
}

split_response() {
  # split_response <raw> -> sets CODE and BODY
  CODE="${1##*__CODE__}"
  BODY="${1%$'\n'__CODE__*}"
}

# ---------------------------------------------------------------- check 1
echo "1. Chat completion (auth + endpoint)"
start=$(date +%s)
raw=$(post "{\"model\":\"$MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with the single word: ready\"}],\"max_tokens\":16}")
end=$(date +%s)
split_response "$raw"

if [ "$CODE" = "200" ]; then
  pass "HTTP 200 in $((end - start))s"
  if command -v jq >/dev/null 2>&1; then
    reply=$(printf '%s' "$BODY" | jq -r '.choices[0].message.content // empty' 2>/dev/null)
    usage=$(printf '%s' "$BODY" | jq -r 'if .usage then "prompt=\(.usage.prompt_tokens) completion=\(.usage.completion_tokens)" else "no usage block" end' 2>/dev/null)
    [ -n "$reply" ] && echo "      reply: $reply"
    [ -n "$usage" ] && echo "      usage: $usage"
  fi
else
  fail "HTTP $CODE (expected 200)"
  echo "      $(printf '%s' "$BODY" | head -c 400)"
  echo
  echo "Stopping: fix connectivity or the API key first."
  exit 1
fi
echo

# ---------------------------------------------------------------- check 2
echo "2. Tool calling (what agentic coding depends on)"
raw=$(post "{\"model\":\"$MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"What is the weather in Paris? Use the provided tool.\"}],\"tools\":[{\"type\":\"function\",\"function\":{\"name\":\"get_weather\",\"description\":\"Get current weather for a city\",\"parameters\":{\"type\":\"object\",\"properties\":{\"city\":{\"type\":\"string\",\"description\":\"City name\"}},\"required\":[\"city\"]}}}],\"tool_choice\":\"auto\",\"max_tokens\":256}")
split_response "$raw"

if [ "$CODE" != "200" ]; then
  fail "HTTP $CODE (expected 200)"
  echo "      $(printf '%s' "$BODY" | head -c 400)"
elif printf '%s' "$BODY" | grep -q '"tool_calls"'; then
  pass "model returned a tool call"
  if command -v jq >/dev/null 2>&1; then
    call=$(printf '%s' "$BODY" | jq -r '.choices[0].message.tool_calls[0].function | "\(.name) \(.arguments)"' 2>/dev/null)
    [ -n "$call" ] && echo "      $call"
  fi
else
  fail "response contained no tool_calls"
  echo "      The model answered in plain text instead of calling the tool."
  echo "      Try a flagship model: MODEL=accounts/fireworks/models/kimi-k3 $0"
fi
echo

# ---------------------------------------------------------------- summary
if [ "$failures" -eq 0 ]; then
  echo "all checks passed"
  exit 0
else
  echo "$failures check(s) failed"
  exit 1
fi

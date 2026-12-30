#!/usr/bin/env bash
# Wait until the web app is healthy and (optionally) serving the expected commit.
# Usage: scripts/verify.sh <base-url> [expected-commit-prefix] [timeout-seconds]
# Exit 0 when /health returns 200 and /version's commit starts with the expected value.
set -uo pipefail

URL="${1:?usage: verify.sh <base-url> [expected-commit] [timeout]}"
EXPECTED="${2:-}"
TIMEOUT="${3:-420}"
deadline=$((SECONDS + TIMEOUT))

while ((SECONDS < deadline)); do
  version="$(curl -fsS --max-time 15 "$URL/version" 2>/dev/null || true)"
  commit="$(printf '%s' "$version" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("commit",""))' 2>/dev/null || true)"
  health="$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$URL/health" 2>/dev/null || true)"
  echo "$(date -u +%H:%M:%S) /health=$health commit=${commit:-unknown}${EXPECTED:+ (want $EXPECTED)}"

  if [[ "$health" == "200" && ( -z "$EXPECTED" || "$commit" == "$EXPECTED"* ) ]]; then
    echo "Verified: $version"
    exit 0
  fi
  sleep 15
done

echo "Verification FAILED after ${TIMEOUT}s: /health=$health commit=${commit:-unknown}"
exit 1

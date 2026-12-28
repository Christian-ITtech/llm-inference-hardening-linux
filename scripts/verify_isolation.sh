#!/usr/bin/env bash
set -euo pipefail

failures=0

if command -v ufw >/dev/null 2>&1; then
  ufw status verbose | grep -q "Status: active" || {
    echo "FAIL: UFW is not active" >&2
    failures=$((failures + 1))
  }
  ufw status verbose | grep -q "default deny (incoming)" || {
    echo "FAIL: UFW does not deny incoming traffic by default" >&2
    failures=$((failures + 1))
  }
else
  echo "FAIL: UFW is not installed" >&2
  failures=$((failures + 1))
fi

if [[ -n "${FAIL_ON_DOCKER:-}" ]] || command -v docker >/dev/null 2>&1; then
  JWT_SECRET="${JWT_SECRET:-}" docker compose config >/tmp/llm-compose-config.yml 2>/dev/null || {
    echo "FAIL: docker-compose.yml could not be validated" >&2
    failures=$((failures + 1))
  }

  if command -v docker >/dev/null 2>&1 && [[ -f /tmp/llm-compose-config.yml ]]; then
    grep -q "inference_isolated:" /tmp/llm-compose-config.yml || {
      echo "FAIL: inference_isolated network is missing" >&2
      failures=$((failures + 1))
    }
    grep -q "frontend_net:" /tmp/llm-compose-config.yml || {
      echo "FAIL: frontend_net network is missing" >&2
      failures=$((failures + 1))
    }
    rm -f /tmp/llm-compose-config.yml
  fi
fi

if (( failures > 0)); then
  echo "${failures} isolation check(s) failed." >&2
  exit 1
fi

echo "Isolation checks passed."

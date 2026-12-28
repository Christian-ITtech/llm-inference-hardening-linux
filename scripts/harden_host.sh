#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run this script with sudo or as root." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
MODEL_DIR="${PROJECT_DIR}/models"

if [[ -d "${MODEL_DIR}" ]]; then
  chown -R 65532:65532 "${MODEL_DIR}"
  find "${MODEL_DIR}" -type f -exec chmod 400 {} +
else
  mkdir -p "${MODEL_DIR}"
  chown 65532:65532 "${MODEL_DIR}"
  chmod 750 "${MODEL_DIR}"
fi

if command -v ufw >/dev/null 2>&1; then
  DOCKER_SUBNET="${DOCKER_SUBNET:-172.28.0.0/16}"
  HOST_INTERFACE="${HOST_INTERFACE:-eth0}"

  ufw route deny out on "${HOST_INTERFACE}" from "${DOCKER_SUBNET}" to any
  ufw reload
else
  echo "UFW is not installed; unable to apply the outbound firewall policy." >&2
  exit 1
fi

echo "Host hardening applied."

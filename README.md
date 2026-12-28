# Hardened LLM Inference on Linux

This repository contains a reference deployment for reducing network and prompt
exposure around a locally hosted LLM inference engine.

## Architecture

The deployment separates traffic into two Docker networks:

- `frontend_net` exposes the audit proxy only on `127.0.0.1:8000`.
- `inference_isolated` is an internal network shared by the proxy and inference
  container. The inference container has no direct route to the internet.

The proxy authenticates requests with signed HS256 JWTs. Tokens must contain an
expiration (`exp`) and the `inference` scope. Prompts are screened for
biological-sequence patterns and weight or system-prompt extraction attempts
before forwarding.

The inference container runs with a minimal UID, no Linux capabilities, a
read-only filesystem, and no privilege escalation. Model files are mounted
read-only and protected with restrictive host permissions.

## Requirements

- Linux with Docker Engine and Docker Compose
- UFW when using the host-hardening script
- A model file at `./models/model.gguf`
- A strong JWT signing secret

## Configuration

Set a secret and generate JWTs on a trusted issuer:

```bash
export JWT_SECRET="$(openssl rand -hex 32)"
```

Example payload:

```json
{
  "exp": 1798761600,
  "scope": "inference"
}
```

The payload shown here is illustrative and must use a future `exp` value.

## Quick start

```bash
mkdir -p models
sudo ./scripts/harden_host.sh
JWT_SECRET="$JWT_SECRET" docker compose up --build
./scripts/verify_isolation.sh
python -m pytest -q
```

## Current limitations and threat model

- The biosafety screen is a lightweight heuristic, not a validated biological
  safety classifier.
- Sequence detection is designed to catch obvious FASTA-style payloads and
  cannot establish biological intent or provenance.
- HS256 requires a securely distributed secret; this project does not include
  key rotation or an issuer identity service.
- Docker's internal network is the primary egress control, but host firewall
  rules and container runtime behavior must be validated on the target host.
- The model image may use a different runtime UID than 65532. The image and
  mounted model permissions must be checked together.
- UFW rules do not replace monitoring, image provenance checks, secret
  management, or host-level audit logging.

## Validation

Run Python unit tests:

```bash
python -m pytest -q
```

On a Linux host with Docker:

```bash
docker compose config
docker compose up --build
bash scripts/verify_isolation.sh
```

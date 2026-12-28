import logging
import os
import time

import httpx
import jwt
from fastapi import FastAPI, Header, HTTPException, Request

try:
    from .bio_screen_hook import screen_text
except ImportError:
    from bio_screen_hook import screen_text


logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
LOGGER = logging.getLogger("audit_proxy")

INFERENCE_URL = os.getenv("INFERENCE_URL", "http://inference:8080")
JWT_SECRET = os.getenv("JWT_SECRET")
RATE_LIMIT = int(os.getenv("RATE_LIMIT", "60"))

app = FastAPI()
request_times: dict[str, list[float]] = {}


@app.middleware("http")
async def record_requests(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    LOGGER.info(
        "method=%s path=%s status=%s duration_ms=%.2f",
        request.method,
        request.url.path,
        response.status_code,
        (time.monotonic() - start) * 1000,
    )
    return response


def check_rate_limit(client_id: str) -> None:
    now = time.monotonic()
    timestamps = [stamp for stamp in request_times.get(client_id, []) if now - stamp < 60]
    if len(timestamps) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    timestamps.append(now)
    request_times[client_id] = timestamps


def validate_jwt(authorization: str | None) -> dict:
    if not JWT_SECRET:
        raise HTTPException(status_code=500, detail="JWT configuration missing")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")

    token = authorization.removeprefix("Bearer ").strip()
    try:
        claims = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"],
            options={"require": ["exp", "scope"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired bearer token")

    if claims.get("scope") != "inference":
        raise HTTPException(status_code=403, detail="Insufficient scope")
    return claims


@app.post("/v1/chat/completions")
async def chat_completions(request: Request, authorization: str | None = Header(default=None)):
    validate_jwt(authorization)

    client_id = request.client.host if request.client else "unknown"
    check_rate_limit(client_id)

    body = await request.json()
    messages = body.get("messages", [])
    prompt = "\n".join(
        str(message.get("content", ""))
        for message in messages
        if isinstance(message, dict)
    )
    screen = screen_text(prompt)
    if not screen.allowed:
        LOGGER.warning("Prompt blocked: %s", ", ".join(screen.matches))
        raise HTTPException(
            status_code=403,
            detail="Prompt blocked by the biosafety or weight-extraction screen",
        )

    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            f"{INFERENCE_URL}/v1/chat/completions",
            json=body,
        )
    return response.json()

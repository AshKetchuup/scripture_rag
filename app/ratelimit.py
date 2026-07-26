"""Fixed-window rate limiting for the endpoints that cost money.

Every /ask and /chat/stream call spends the deployment's own Gemini quota, so a
public URL without a cap is an open invitation to drain it. Read-only endpoints
(/health) are never limited — the platform polls them.

DELIBERATE LIMITATION: the counter is in-process, so with N container replicas the
real ceiling is N x RATE_LIMIT_REQUESTS. A shared counter means Redis, which is a
lot of moving parts for a portfolio deployment. Cloud Run with max-instances=2 and
a modest per-window limit keeps the worst case bounded, which is the actual goal.
Swap in a shared store if this ever guards real spend.

Config:
    RATE_LIMIT_REQUESTS        per window, per client IP (default 20; 0 disables)
    RATE_LIMIT_WINDOW_SECONDS  window length (default 60)
"""

from __future__ import annotations

import os
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse

REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", "20"))
WINDOW_SECONDS = float(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))

# Only the endpoints that call the LLM. /health must stay free for probes.
LIMITED_PATHS = ("/ask", "/chat/stream")

_hits: dict[str, deque[float]] = defaultdict(deque)


def client_key(request: Request) -> str:
    """Caller identity. Behind Cloud Run the peer is a Google proxy, so the real
    client is the FIRST entry of X-Forwarded-For; later entries are appended by
    intermediaries and the header is spoofable, so this is abuse-mitigation only,
    never authentication."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def is_limited(path: str) -> bool:
    return any(path.endswith(suffix) for suffix in LIMITED_PATHS)


def check(key: str, now: float | None = None) -> float | None:
    """Record a hit. Returns None if allowed, else seconds until a slot frees."""
    if REQUESTS <= 0:
        return None
    now = time.monotonic() if now is None else now
    window = _hits[key]

    while window and now - window[0] >= WINDOW_SECONDS:
        window.popleft()
    if len(window) >= REQUESTS:
        return WINDOW_SECONDS - (now - window[0])

    window.append(now)
    # Drop idle callers so a long-lived process does not accumulate one deque per
    # IP that ever visited.
    if len(_hits) > 4096:
        for stale in [k for k, v in _hits.items() if not v or now - v[-1] > WINDOW_SECONDS]:
            del _hits[stale]
    return None


async def middleware(request: Request, call_next):
    if not is_limited(request.url.path):
        return await call_next(request)

    retry_after = check(client_key(request))
    if retry_after is not None:
        return JSONResponse(
            status_code=429,
            content={"detail": f"Rate limit: {REQUESTS} requests per {WINDOW_SECONDS:.0f}s. Try again shortly."},
            headers={"Retry-After": str(max(1, int(retry_after)))},
        )
    return await call_next(request)

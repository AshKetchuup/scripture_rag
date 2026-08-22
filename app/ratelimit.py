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

LIMITED_PATHS = ("/ask", "/chat/stream")

MAX_TRACKED_CLIENTS = 4096

_hits: dict[str, deque[float]] = defaultdict(deque)


def client_key(request: Request) -> str:
    """Identify the caller a window is counted against.

    Behind Cloud Run the peer address is a Google proxy, so the real client is the FIRST
    entry of X-Forwarded-For; later entries are appended by intermediaries. The header is
    spoofable, so this is abuse mitigation only, never authentication.
    """
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def is_limited(path: str) -> bool:
    return any(path.endswith(suffix) for suffix in LIMITED_PATHS)


def _evict_idle_clients(now: float) -> None:
    """Forget callers with nothing left in their window.

    Without this a long-lived process accumulates one deque per IP that ever visited.
    """
    idle = [key for key, window in _hits.items() if not window or now - window[-1] > WINDOW_SECONDS]
    for key in idle:
        del _hits[key]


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
    if len(_hits) > MAX_TRACKED_CLIENTS:
        _evict_idle_clients(now)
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

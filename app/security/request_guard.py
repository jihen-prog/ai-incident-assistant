"""Bound request size, optionally authenticate, and limit paid-call frequency."""

import secrets
import time
from collections import deque
from threading import Lock

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyHeader
from starlette.responses import JSONResponse

MAX_BODY_BYTES = 512 * 1024
_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class BodyLimit:
    """Reject oversized bodies before JSON parsing, including streamed requests."""

    def __init__(self, app, max_bytes: int = MAX_BODY_BYTES):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT", "PATCH"):
            await self.app(scope, receive, send)
            return
        chunks = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunks.extend(message.get("body", b""))
            if len(chunks) > self.max_bytes:
                await JSONResponse({"detail": "Request body too large"}, status_code=413)(scope, receive, send)
                return
            if not message.get("more_body", False):
                break
        sent = False

        async def replay():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": bytes(chunks), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


class RateLimiter:
    """Thread-safe rolling limit, per process, across investigation requests."""

    def __init__(self, limit: int):
        self.limit = limit
        self.times: deque[float] = deque()
        self.lock = Lock()

    def allow(self) -> bool:
        with self.lock:
            now = time.monotonic()
            while self.times and now - self.times[0] >= 60:
                self.times.popleft()
            if len(self.times) >= self.limit:
                return False
            self.times.append(now)
            return True


def authorize_investigation(request: Request, key: str | None = Security(_header)) -> None:
    """Check the configured application key and optional global rate limit."""
    settings = request.app.state.settings
    if settings.api_key:
        if not key or not secrets.compare_digest(key.encode(), settings.api_key.get_secret_value().encode()):
            raise HTTPException(status_code=401, detail="Valid X-API-Key required")
    if not request.app.state.limiter.allow():
        raise HTTPException(status_code=429, detail="Investigation rate limit reached", headers={"Retry-After": "60"})

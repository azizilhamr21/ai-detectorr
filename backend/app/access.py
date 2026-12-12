"""Single-process loopback access controls, before multipart parsing."""
import base64
import re
import secrets
from collections import deque
from threading import Lock
from time import monotonic

from starlette.datastructures import Headers
from starlette.responses import JSONResponse


class Access:
    def __init__(self, accounts):
        self.accounts = accounts
        self.lock = Lock()
        self.windows = {}
        self.active = 0

    def allow(self, key, limit):
        with self.lock:
            now = monotonic()
            times = self.windows.setdefault(key, deque())
            while times and times[0] <= now - 60:
                times.popleft()
            if len(times) >= limit:
                return False
            times.append(now)
            return True

    def authenticate(self, headers):
        try:
            scheme, token = headers.get("authorization", "").split()
            name, password = base64.b64decode(token, validate=True).decode("ascii").split(":", 1)
        except ValueError:
            return None
        if scheme.lower() == "basic" and name in self.accounts:
            if secrets.compare_digest(password, self.accounts[name]):
                return name
        return None


class LocalAccess:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def reject(status, code, **extra):
            response = JSONResponse({"error": {"code": code, "message": code.replace("_", " ")}},
                                    status, headers={"Cache-Control": "no-store", **extra})
            await response(scope, receive, send)

        headers = Headers(scope=scope)
        host = headers.get("host", "")
        if (not re.fullmatch(r"(127\.0\.0\.1|localhost)(:[0-9]+)?", host)
                or headers.get("origin", "http://" + host) != "http://" + host
                or headers.get("sec-fetch-site", "none") not in ("none", "same-origin")):
            return await reject(403, "external_request")
        access = scope["app"].state.access
        if not access.accounts:
            return await reject(503, "accounts_unconfigured")
        owner = access.authenticate(headers)
        if owner is None:
            if not access.allow("anonymous", 20):
                return await reject(429, "rate_limited", **{"Retry-After": "60"})
            return await reject(401, "authentication_required",
                                **{"WWW-Authenticate": 'Basic realm="AI Detector"'})
        scope.setdefault("state", {})["owner"] = owner
        upload = scope["method"] == "POST"
        if not access.allow((owner, upload), 30 if upload else 120):
            return await reject(429, "rate_limited", **{"Retry-After": "60"})

        async def no_cache(message):
            if message["type"] == "http.response.start":
                from starlette.datastructures import MutableHeaders
                MutableHeaders(scope=message)["Cache-Control"] = "no-store"
            await send(message)

        if not upload:
            return await self.app(scope, receive, no_cache)
        with access.lock:
            busy = access.active >= 2
            if not busy:
                access.active += 1
        if busy:
            return await reject(429, "server_busy", **{"Retry-After": "1"})
        try:
            await self.app(scope, receive, no_cache)
        finally:
            with access.lock:
                access.active -= 1

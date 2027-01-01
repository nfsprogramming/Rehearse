import base64
import hashlib
import hmac
import json
import logging
import os
import time
from collections import defaultdict, deque
from typing import Iterable, Optional

from fastapi import Depends, HTTPException, Request, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

logger = logging.getLogger("app.security")

_ENV_JWT_SECRET = os.getenv("JWT_SECRET", "").strip()
if not _ENV_JWT_SECRET:
    raise RuntimeError("JWT_SECRET is not set. Add a long random value to .env (see .env.example).")
if os.getenv("ENV", "").lower() == "production" and len(_ENV_JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters in production.")
_JWT_SECRET = _ENV_JWT_SECRET.encode("utf-8")

JWT_TTL_SECONDS = int(os.getenv("JWT_TTL_SECONDS", "3600"))
AUTH_REQUIRED = os.getenv("AUTH_REQUIRED", "true").lower() in ("1", "true", "yes")
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))

_bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"pbkdf2_sha256$200000${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification of a PBKDF2-HMAC-SHA256 password hash."""
    try:
        algo, iters_s, salt_b64, dk_b64 = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected_dk = base64.b64decode(dk_b64)
        actual_dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iters_s))
        return hmac.compare_digest(actual_dk, expected_dk)
    except Exception:
        return False


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + pad).encode("ascii"))


def create_access_token(subject: str, role: str = "applicant") -> str:
    """Create an HMAC-SHA256 signed JWT token."""
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    now = int(time.time())
    payload = _b64url_encode(
        json.dumps({"sub": subject, "role": role, "iat": now, "exp": now + JWT_TTL_SECONDS}, separators=(",", ":")).encode()
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = _b64url_encode(hmac.new(_JWT_SECRET, signing_input, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def verify_token(token: str) -> dict:
    """Verify an HMAC-SHA256 signed JWT token and return its payload."""
    try:
        header_b64, payload_b64, sig_b64 = token.split(".", 2)
        header = json.loads(_b64url_decode(header_b64))
        if header.get("alg") != "HS256":
            raise ValueError("Unsupported JWT algorithm")
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = _b64url_encode(hmac.new(_JWT_SECRET, signing_input, hashlib.sha256).digest())
        if not hmac.compare_digest(sig_b64, expected_sig):
            raise ValueError("Invalid signature")
        payload = json.loads(_b64url_decode(payload_b64))
        if not isinstance(payload.get("sub"), str) or not payload["sub"].strip():
            raise ValueError("Invalid subject")
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("Token expired")
        return payload
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> dict:
    """Require a valid Bearer token and refresh role from the database."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = verify_token(credentials.credentials)
    from database.db_service import db
    db_user = db.get_user_by_email(user["sub"])
    if not db_user:
        raise HTTPException(status_code=401, detail="Account no longer exists")
    return {**user, "role": db_user["role"]}


async def validate_upload(
    file: UploadFile,
    allowed_extensions: Iterable[str],
    max_bytes: int,
    allowed_mime_prefixes: Optional[Iterable[str]] = None,
) -> bytes:
    """Validate uploaded file extension, MIME prefix, and max byte size."""
    filename = os.path.basename(file.filename or "")
    ext = os.path.splitext(filename)[1].lower()
    allowed_exts = {e.lower() for e in allowed_extensions}
    if not ext or ext not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(allowed_exts))}",
        )

    if allowed_mime_prefixes and file.content_type:
        if not any(file.content_type.lower().startswith(p) for p in allowed_mime_prefixes):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid file content type",
            )

    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB",
        )
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty")
    return content


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach standard defensive HTTP security headers to all responses."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(self), microphone=(self)"
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory sliding-window rate limiter per client IP."""

    def __init__(self, app, limit_per_minute: int = RATE_LIMIT_PER_MINUTE):
        super().__init__(app)
        self.limit_per_minute = max(1, limit_per_minute)
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/health", "/"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        if os.getenv("TRUST_PROXY", "").lower() == "true":
            client_ip = request.headers.get("x-real-ip", client_ip)
        now = time.monotonic()
        window_start = now - 60.0

        # Stricter limit on auth and expensive training endpoints
        limit = 15 if request.url.path.startswith("/auth") or request.url.path.endswith("/gd/train") else self.limit_per_minute
        bucket_key = f"{client_ip}:{ 'strict' if limit == 15 else 'std' }"
        if len(self._hits) > 1000:
            stale = [k for k, dq in self._hits.items() if not dq or dq[-1] < window_start]
            for k in stale:
                self._hits.pop(k, None)
        if len(self._hits) >= 10000 and bucket_key not in self._hits:
            return JSONResponse(status_code=429, content={"detail": "Too many requests. Please try again later."})

        q = self._hits[bucket_key]

        while q and q[0] < window_start:
            q.popleft()

        if len(q) >= limit:
            return JSONResponse(status_code=429, content={"detail": "Too many requests. Please try again later."})

        q.append(now)
        return await call_next(request)

"""Authentication, password hashing, and signed session tokens."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from .config import SESSION_SECRET, SESSION_TTL_SECONDS


def hash_password(password: str, salt: str | None = None) -> dict[str, str]:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt."""
    used_salt = salt or secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        used_salt.encode("utf-8"),
        120_000,
    )
    return {
        "salt": used_salt,
        "hash": base64.b64encode(derived).decode("ascii"),
    }


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    """Verify a plaintext password against stored PBKDF2 hash."""
    candidate = hash_password(password, salt)["hash"]
    return hmac.compare_digest(candidate, expected_hash)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def create_session_token(user_id: str, email: str) -> str:
    """Create an HMAC-SHA256 signed session token."""
    payload = {
        "uid": user_id,
        "email": email,
        "exp": int(time.time()) + SESSION_TTL_SECONDS,
        "jti": secrets.token_hex(8),
    }
    body = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(SESSION_SECRET.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest()
    return f"{body}.{_b64url_encode(sig)}"


def verify_session_token(token: str) -> dict[str, Any] | None:
    """Verify signature and expiration of a session token."""
    if not token or "." not in token:
        return None
    try:
        body, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            SESSION_SECRET.encode("utf-8"),
            body.encode("ascii"),
            hashlib.sha256,
        ).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = json.loads(_b64url_decode(body).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None

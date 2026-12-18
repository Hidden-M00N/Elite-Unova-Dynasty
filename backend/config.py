"""Backend configuration loaded from environment variables."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("PLACEMENT_PULSE_DATA_DIR", str(BASE_DIR / "data")))
FRONTEND_DIR = BASE_DIR / "frontend"
PORT = int(os.environ.get("PLACEMENT_PULSE_PORT", "8765"))
HOST = os.environ.get("PLACEMENT_PULSE_HOST", "127.0.0.1")

# Optional OAuth credentials (stored strictly in backend env, never sent to frontend)
GITHUB_CLIENT_ID = os.environ.get("GITHUB_CLIENT_ID", "")
GITHUB_CLIENT_SECRET = os.environ.get("GITHUB_CLIENT_SECRET", "")
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")


def load_or_create_secret() -> str:
    """Return signing secret from env or persisted local secret file."""
    env_secret = os.environ.get("PLACEMENT_PULSE_SECRET")
    if env_secret:
        return env_secret
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    secret_file = DATA_DIR / ".session_secret"
    if secret_file.exists():
        stored = secret_file.read_text(encoding="utf-8").strip()
        if stored:
            return stored
    generated = secrets.token_hex(32)
    secret_file.write_text(generated, encoding="utf-8")
    return generated


SESSION_SECRET = load_or_create_secret()
SESSION_TTL_SECONDS = int(os.environ.get("PLACEMENT_PULSE_SESSION_TTL", str(7 * 24 * 3600)))

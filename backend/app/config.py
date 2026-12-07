"""Loads secrets (the openrouteservice API key) without extra dependencies.

The key is never logged, printed or written to os.environ.
"""

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULT_SECRETS_FILE = "~/.config/rental-dashboard/secrets.env"


def load_ors_api_key() -> str | None:
    """Return the ORS key from the environment, else from the secrets file."""
    from_env = os.environ.get("ORS_API_KEY", "").strip()
    if from_env:
        return _usable(from_env, "the ORS_API_KEY environment variable")

    path = Path(os.environ.get("RENTAL_SECRETS_FILE") or DEFAULT_SECRETS_FILE).expanduser()
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None

    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        name, _, value = line.partition("=")
        if name.strip() != "ORS_API_KEY":
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        return _usable(value, "the secrets file") if value else None
    return None


def _usable(key: str, source: str) -> str | None:
    """The key, or None if it can't be sent as an HTTP header.

    httpx raises on a non-ASCII header value and that error quotes the value,
    so a bad key is rejected here instead. The warning names the source, never the key.
    """
    if key.isascii() and key.isprintable():
        return key
    logger.warning(
        "Ignoring the ORS key from %s: it contains non-ASCII or control characters "
        "(check for a pasted smart quote or stray character)",
        source,
    )
    return None

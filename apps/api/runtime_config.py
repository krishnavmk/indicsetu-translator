"""Validate security configuration without loading models or database clients."""

from __future__ import annotations

import warnings
from urllib.parse import unquote, urlsplit


DEVELOPMENT_SECRET = "super-secret-key-123"
EXAMPLE_SECRETS = {
    DEVELOPMENT_SECRET, "change-me", "change-me-in-production", "dev-only-change-me",
}


def resolve_jwt_secret(app_env: str, secret: str | None) -> str:
    if app_env.lower() == "production":
        if not secret or secret.strip() in EXAMPLE_SECRETS or len(secret.strip()) < 32:
            raise RuntimeError(
                "JWT_SECRET must be a unique random value of at least 32 characters "
                "in production; example secrets are forbidden."
            )
        return secret
    if not secret:
        warnings.warn("Using a development JWT secret; do not expose this service publicly.",
                      RuntimeWarning, stacklevel=2)
    return secret or DEVELOPMENT_SECRET


def validate_database_url(app_env: str, database_url: str | None) -> None:
    """Refuse missing/example database credentials in production without logging them."""
    if app_env.lower() != "production":
        return
    try:
        parsed = urlsplit(database_url or "")
        password = unquote(parsed.password or "")
        valid = (
            parsed.scheme in {"postgresql", "postgres"}
            and parsed.hostname and parsed.username and parsed.path not in {"", "/"}
            and len(password) >= 20
            and not any(marker in password.lower() for marker in
                        ("changeme", "change-me", "change_me", "change-this", "example", "postgrespassword"))
        )
    except ValueError:
        valid = False
    if not valid:
        raise RuntimeError(
            "Production DATABASE_URL requires a PostgreSQL host, user, database "
            "and a unique password of at least 20 characters; example passwords are forbidden."
        )

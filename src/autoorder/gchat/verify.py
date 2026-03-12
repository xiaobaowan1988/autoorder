"""Google Chat request verification.

Google Chat sends a bearer token in the Authorization header.
This module verifies the token to ensure requests originate from Google Chat.

Two audience types are supported:
  - APP_URL:        The token audience is the HTTP endpoint URL of your app.
  - PROJECT_NUMBER: The token audience is your GCP project number.

See: https://developers.google.com/workspace/chat/verify-requests
"""

from __future__ import annotations

import logging
from typing import Any

from autoorder.config import settings

logger = logging.getLogger(__name__)

# Google Chat issuer
_CHAT_ISSUER = "chat@system.gserviceaccount.com"


async def verify_google_chat_request(authorization: str | None) -> bool:
    """Verify that an incoming request is from Google Chat.

    Args:
        authorization: The value of the Authorization header (e.g. "Bearer <token>").

    Returns:
        True if the request is valid, False otherwise.
        If verification is disabled (no project_number configured), always returns True.
    """
    if not settings.google_chat_project_number:
        # Verification disabled — useful for local development
        logger.debug("Google Chat verification skipped (no project number configured)")
        return True

    if not authorization or not authorization.startswith("Bearer "):
        logger.warning("Missing or malformed Authorization header")
        return False

    token = authorization[len("Bearer "):]

    try:
        from google.oauth2 import id_token as google_id_token
        from google.auth.transport import requests as google_requests

        # Determine the expected audience
        if settings.google_chat_audience_type == "APP_URL":
            audience = settings.google_chat_app_url
        else:
            audience = settings.google_chat_project_number

        decoded = google_id_token.verify_token(
            token,
            request=google_requests.Request(),
            audience=audience,
            certs_url="https://www.googleapis.com/service_accounts/v1/metadata/x509/"
            + _CHAT_ISSUER,
        )

        # Verify issuer
        if decoded.get("iss") != _CHAT_ISSUER:
            logger.warning("Token issuer mismatch: %s", decoded.get("iss"))
            return False

        return True

    except ImportError:
        logger.warning(
            "google-auth library not installed — skipping token verification. "
            "Install with: pip install google-auth"
        )
        return True
    except Exception:
        logger.exception("Google Chat token verification failed")
        return False

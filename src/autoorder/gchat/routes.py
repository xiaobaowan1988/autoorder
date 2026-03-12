"""FastAPI routes for Google Chat integration.

Google Chat sends all interaction events as POST requests to a single
HTTP endpoint. This module defines that endpoint and handles request
verification.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from autoorder.gchat.handler import handle_gchat_event
from autoorder.gchat.verify import verify_google_chat_request

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Google Chat"])


@router.post("/gchat")
async def gchat_endpoint(
    request: Request,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    """HTTP endpoint that receives events from Google Chat.

    Google Chat sends all events (MESSAGE, ADDED_TO_SPACE, etc.) as POST
    requests to this endpoint. The response is sent back synchronously
    as the Chat message reply.

    See: https://developers.google.com/workspace/chat/receive-respond-interactions
    """
    # Verify the request is from Google Chat
    is_valid = await verify_google_chat_request(authorization)
    if not is_valid:
        raise HTTPException(status_code=401, detail="Unauthorized: invalid Google Chat token")

    try:
        event = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    logger.info("Google Chat event: type=%s", event.get("type", "unknown"))

    response = await handle_gchat_event(event)
    return JSONResponse(content=response)

"""FastAPI routes for the food ordering agent."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from autoorder.agent.core import FoodOrderingAgent
from autoorder.agent.registry import build_default_registry

router = APIRouter()

# In-memory session storage — production would use Redis or DB
_sessions: dict[str, list[dict[str, Any]]] = {}


class ChatRequest(BaseModel):
    session_id: str = Field(default="default", description="Conversation session ID")
    user_id: str = Field(default="user_default", description="User identifier")
    message: str = Field(..., min_length=1, description="User message text")


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """Send a message to the food ordering agent and get a response."""
    registry = build_default_registry()
    agent = FoodOrderingAgent(registry=registry, user_id=request.user_id)

    history = _sessions.get(request.session_id, [])

    try:
        result = await agent.process_message(
            user_message=request.message,
            conversation_history=history,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}") from exc

    _sessions[request.session_id] = result["conversation"]

    return ChatResponse(
        session_id=request.session_id,
        reply=result["reply"],
        tool_calls=result["tool_calls"],
    )


@router.delete("/chat/{session_id}")
async def clear_session(session_id: str) -> dict[str, str]:
    """Clear conversation history for a session."""
    _sessions.pop(session_id, None)
    return {"status": "ok", "message": f"Session '{session_id}' cleared."}


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}

"""Google Chat event handler.

Receives events from Google Chat via HTTP POST, processes them through the
AI Agent, and returns responses in Google Chat's expected format.

Event types handled:
  - MESSAGE:           User sent a text message → run through the Agent
  - ADDED_TO_SPACE:    App was added to a space or DM → send welcome message
  - REMOVED_FROM_SPACE: App was removed → cleanup session
  - CARD_CLICKED:      User clicked a card button → handle action
"""

from __future__ import annotations

import logging
from typing import Any

from autoorder.agent.core import FoodOrderingAgent
from autoorder.agent.registry import build_default_registry
from autoorder.gchat.cards import card_response, format_agent_reply, make_text_section, text_response

logger = logging.getLogger(__name__)

# In-memory session store keyed by Google Chat space name
# Production should use Redis or a database
_gchat_sessions: dict[str, list[dict[str, Any]]] = {}


async def handle_gchat_event(event: dict[str, Any]) -> dict[str, Any]:
    """Process an incoming Google Chat event and return a response.

    Args:
        event: The JSON event payload from Google Chat.

    Returns:
        A JSON-serializable response dict in Google Chat message format.
    """
    event_type = event.get("type", "")

    if event_type == "ADDED_TO_SPACE":
        return _handle_added_to_space(event)

    if event_type == "REMOVED_FROM_SPACE":
        return _handle_removed_from_space(event)

    if event_type == "MESSAGE":
        return await _handle_message(event)

    if event_type == "CARD_CLICKED":
        return _handle_card_clicked(event)

    logger.warning("Unhandled event type: %s", event_type)
    return text_response("")


def _handle_added_to_space(event: dict[str, Any]) -> dict[str, Any]:
    """Welcome message when the app is added to a space or DM."""
    space = event.get("space", {})
    space_type = space.get("type", "")
    user_name = event.get("user", {}).get("displayName", "")

    if space_type == "DM":
        greeting = f"你好 {user_name}！我是你的智能订餐助手 🍕\n\n"
    else:
        greeting = "大家好！我是智能订餐助手 🍕\n\n"

    greeting += (
        "你可以直接告诉我想吃什么，比如：\n"
        "• 「帮我点一份必胜客的披萨」\n"
        "• 「我想吃点辣的」\n"
        "• 「和上次一样再来一单」\n"
        "• 「查一下我的订单状态」\n\n"
        "有什么想吃的，随时告诉我！"
    )

    return card_response(
        title="智能订餐助手",
        subtitle="AutoOrder — AI Agent",
        sections=[make_text_section(greeting)],
    )


def _handle_removed_from_space(event: dict[str, Any]) -> dict[str, Any]:
    """Cleanup when the app is removed from a space."""
    space_name = event.get("space", {}).get("name", "")
    _gchat_sessions.pop(space_name, None)
    logger.info("Removed from space: %s, session cleared", space_name)
    return {}


async def _handle_message(event: dict[str, Any]) -> dict[str, Any]:
    """Process a user message through the AI Agent."""
    message = event.get("message", {})
    user_text = message.get("argumentText", "") or message.get("text", "")
    user_text = user_text.strip()

    if not user_text:
        return text_response("请发送一条消息，我来帮你订餐！")

    # Session key: use space name for group chats, or sender for DMs
    space_name = event.get("space", {}).get("name", "unknown")
    sender = event.get("user", {}).get("name", "unknown")
    session_key = f"{space_name}:{sender}"

    # Map Google Chat user to our internal user ID
    # In production, this would look up or create a user in the DB
    user_display_name = event.get("user", {}).get("displayName", "")
    user_id = "user_default"  # demo: always use mock user

    logger.info(
        "Message from %s (%s) in %s: %s",
        user_display_name,
        sender,
        space_name,
        user_text[:100],
    )

    # Run through the AI Agent
    registry = build_default_registry()
    agent = FoodOrderingAgent(registry=registry, user_id=user_id)
    history = _gchat_sessions.get(session_key, [])

    try:
        result = await agent.process_message(
            user_message=user_text,
            conversation_history=history,
        )
    except Exception:
        logger.exception("Agent failed for message: %s", user_text[:100])
        return text_response("抱歉，处理您的请求时出了点问题，请稍后再试。")

    # Save conversation history
    _gchat_sessions[session_key] = result["conversation"]

    # Format the reply as a rich Google Chat message
    return format_agent_reply(result["reply"], result["tool_calls"])


def _handle_card_clicked(event: dict[str, Any]) -> dict[str, Any]:
    """Handle card button click actions."""
    action = event.get("action", {})
    action_name = action.get("actionMethodName", "")
    parameters = {p["key"]: p["value"] for p in action.get("parameters", [])}

    logger.info("Card action: %s, params: %s", action_name, parameters)

    # Placeholder for card action handling (e.g. confirm order, cancel order)
    return text_response("收到您的操作，正在处理...")

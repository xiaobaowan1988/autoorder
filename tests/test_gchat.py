"""Tests for Google Chat integration (non-LLM paths)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from autoorder.api.app import create_app
from autoorder.gchat.cards import (
    card_response,
    format_agent_reply,
    make_key_value_section,
    make_link_button,
    make_text_section,
    text_response,
)
from autoorder.gchat.handler import handle_gchat_event

app = create_app()
client = TestClient(app)


# ---------------------------------------------------------------------------
# Card formatting tests
# ---------------------------------------------------------------------------


def test_text_response():
    resp = text_response("hello")
    assert resp == {"text": "hello"}


def test_card_response_basic():
    resp = card_response(title="Test", subtitle="Sub")
    assert "cardsV2" in resp
    card = resp["cardsV2"][0]["card"]
    assert card["header"]["title"] == "Test"
    assert card["header"]["subtitle"] == "Sub"


def test_card_response_with_button():
    resp = card_response(
        title="Pay",
        buttons=[make_link_button("Pay Now", "https://example.com/pay")],
    )
    card = resp["cardsV2"][0]["card"]
    sections = card["sections"]
    # Last section should contain the button
    last_section = sections[-1]
    button = last_section["widgets"][0]["buttonList"]["buttons"][0]
    assert button["text"] == "Pay Now"
    assert button["onClick"]["openLink"]["url"] == "https://example.com/pay"


def test_make_text_section():
    section = make_text_section("hello world")
    assert section["widgets"][0]["textParagraph"]["text"] == "hello world"


def test_make_key_value_section():
    section = make_key_value_section(
        [("Label", "Value")], header="Header"
    )
    assert section["header"] == "Header"
    widget = section["widgets"][0]
    assert widget["decoratedText"]["topLabel"] == "Label"
    assert widget["decoratedText"]["text"] == "Value"


def test_format_agent_reply_plain_text():
    resp = format_agent_reply("你好，想吃什么？", [])
    assert resp == {"text": "你好，想吃什么？"}


def test_format_agent_reply_with_order():
    tool_calls = [
        {
            "tool": "create_order",
            "input": {},
            "output": {
                "order_id": "abc123",
                "restaurant_name": "必胜客",
                "items": [
                    {"name": "披萨", "quantity": 1, "unit_price": 89.0}
                ],
                "items_total": 89.0,
                "delivery_fee": 5.0,
                "total": 94.0,
                "status": "pending_confirmation",
            },
        }
    ]
    resp = format_agent_reply("订单已创建", tool_calls)
    assert "cardsV2" in resp
    card = resp["cardsV2"][0]["card"]
    assert "必胜客" in card["header"]["title"]


def test_format_agent_reply_with_payment_link():
    tool_calls = [
        {
            "tool": "confirm_order",
            "input": {},
            "output": {
                "order_id": "abc123",
                "restaurant_name": "必胜客",
                "items": [],
                "total": 94.0,
                "status": "confirmed",
                "payment_link": "https://pay.example.com/order/abc123",
            },
        }
    ]
    reply = "请点击链接支付 https://pay.example.com/order/abc123"
    resp = format_agent_reply(reply, tool_calls)
    assert "cardsV2" in resp


# ---------------------------------------------------------------------------
# Handler tests (event processing, no LLM calls)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_handle_added_to_space_dm():
    event = {
        "type": "ADDED_TO_SPACE",
        "space": {"type": "DM", "name": "spaces/test"},
        "user": {"displayName": "小明"},
    }
    resp = await handle_gchat_event(event)
    assert "cardsV2" in resp


@pytest.mark.asyncio
async def test_handle_added_to_space_room():
    event = {
        "type": "ADDED_TO_SPACE",
        "space": {"type": "ROOM", "name": "spaces/room1"},
        "user": {"displayName": "小明"},
    }
    resp = await handle_gchat_event(event)
    assert "cardsV2" in resp


@pytest.mark.asyncio
async def test_handle_removed_from_space():
    event = {
        "type": "REMOVED_FROM_SPACE",
        "space": {"name": "spaces/test"},
    }
    resp = await handle_gchat_event(event)
    assert resp == {}


@pytest.mark.asyncio
async def test_handle_unknown_event():
    event = {"type": "UNKNOWN_TYPE"}
    resp = await handle_gchat_event(event)
    assert resp == {"text": ""}


@pytest.mark.asyncio
async def test_handle_message_empty():
    event = {
        "type": "MESSAGE",
        "space": {"name": "spaces/test"},
        "user": {"name": "users/123", "displayName": "Test"},
        "message": {"text": ""},
    }
    resp = await handle_gchat_event(event)
    assert resp["text"] == "请发送一条消息，我来帮你订餐！"


# ---------------------------------------------------------------------------
# Route-level tests
# ---------------------------------------------------------------------------


def test_gchat_endpoint_invalid_json():
    resp = client.post(
        "/api/v1/gchat",
        content=b"not json",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 400


def test_gchat_endpoint_added_to_space():
    event = {
        "type": "ADDED_TO_SPACE",
        "space": {"type": "DM", "name": "spaces/test"},
        "user": {"displayName": "Tester"},
    }
    resp = client.post("/api/v1/gchat", json=event)
    assert resp.status_code == 200
    data = resp.json()
    assert "cardsV2" in data


def test_gchat_endpoint_removed():
    event = {
        "type": "REMOVED_FROM_SPACE",
        "space": {"name": "spaces/test"},
    }
    resp = client.post("/api/v1/gchat", json=event)
    assert resp.status_code == 200

"""Google Chat Cards v2 formatting utilities.

Converts plain-text agent replies into rich Google Chat card messages
with structured sections for order details, menus, and payment links.
"""

from __future__ import annotations

import re
from typing import Any


def text_response(text: str) -> dict[str, Any]:
    """Simple text-only response."""
    return {"text": text}


def card_response(
    title: str,
    subtitle: str = "",
    sections: list[dict[str, Any]] | None = None,
    buttons: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a Google Chat cardsV2 response.

    See: https://developers.google.com/workspace/chat/format-messages#cards
    """
    header: dict[str, Any] = {"title": title}
    if subtitle:
        header["subtitle"] = subtitle

    card_sections = sections or []
    if buttons:
        card_sections.append(
            {
                "widgets": [
                    {"buttonList": {"buttons": buttons}}
                ]
            }
        )

    return {
        "cardsV2": [
            {
                "cardId": "agent_response",
                "card": {
                    "header": header,
                    "sections": card_sections,
                },
            }
        ]
    }


def make_link_button(text: str, url: str) -> dict[str, Any]:
    """Create a button widget that opens a URL."""
    return {
        "text": text,
        "onClick": {"openLink": {"url": url}},
    }


def make_text_section(text: str) -> dict[str, Any]:
    """Create a section with a single text paragraph widget."""
    return {
        "widgets": [{"textParagraph": {"text": text}}]
    }


def make_key_value_section(
    items: list[tuple[str, str]], header: str = ""
) -> dict[str, Any]:
    """Create a section with key-value pairs using decoratedText widgets."""
    widgets = []
    for label, value in items:
        widgets.append(
            {
                "decoratedText": {
                    "topLabel": label,
                    "text": value,
                }
            }
        )
    section: dict[str, Any] = {"widgets": widgets}
    if header:
        section["header"] = header
    return section


def format_agent_reply(reply: str, tool_calls: list[dict[str, Any]]) -> dict[str, Any]:
    """Convert an agent reply into a rich Google Chat response.

    - If the reply contains a payment link, render it as a card with a button.
    - If tool_calls created an order, show order details as a card.
    - Otherwise, return plain text.
    """
    # Check for payment links in the reply
    payment_url = _extract_url(reply)
    order_info = _extract_order_from_tools(tool_calls)

    if order_info:
        sections = []

        # Order items section
        if order_info.get("items"):
            item_lines = []
            for item in order_info["items"]:
                qty = item.get("quantity", 1)
                name = item.get("name", "")
                price = item.get("unit_price", 0)
                notes = item.get("notes", "")
                line = f"{name} x{qty}  ¥{price * qty:.0f}"
                if notes:
                    line += f"  ({notes})"
                item_lines.append(line)
            sections.append(make_text_section("\n".join(item_lines)))

        # Price summary
        price_items = []
        if "items_total" in order_info:
            price_items.append(("菜品小计", f"¥{order_info['items_total']:.0f}"))
        if order_info.get("delivery_fee"):
            price_items.append(("配送费", f"¥{order_info['delivery_fee']:.0f}"))
        if "total" in order_info:
            price_items.append(("总计", f"¥{order_info['total']:.0f}"))
        if price_items:
            sections.append(make_key_value_section(price_items, header="价格明细"))

        # Agent's text reply
        sections.append(make_text_section(reply))

        buttons = []
        if payment_url:
            buttons.append(make_link_button("去支付", payment_url))

        return card_response(
            title=f"订单 — {order_info.get('restaurant_name', '餐厅')}",
            subtitle=order_info.get("status", ""),
            sections=sections,
            buttons=buttons or None,
        )

    # No order — just text, possibly with a link button
    if payment_url:
        return card_response(
            title="订单确认",
            sections=[make_text_section(reply)],
            buttons=[make_link_button("去支付", payment_url)],
        )

    return text_response(reply)


def _extract_url(text: str) -> str | None:
    """Extract the first URL from text."""
    match = re.search(r"https?://\S+", text)
    return match.group(0) if match else None


def _extract_order_from_tools(tool_calls: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Find the most recent create_order or confirm_order result."""
    for tc in reversed(tool_calls):
        if tc.get("tool") in ("create_order", "confirm_order"):
            output = tc.get("output", {})
            if isinstance(output, dict) and "order_id" in output:
                return output
    return None

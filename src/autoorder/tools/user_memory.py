"""Tools for accessing user profile, preferences, and order history (long-term memory)."""

from __future__ import annotations

from typing import Any

from autoorder.models.domain import Address, UserPreferences, UserProfile
from autoorder.tools.base import Tool

# Mock user store — in production this queries the DB
_MOCK_USERS: dict[str, dict[str, Any]] = {
    "user_default": {
        "user_id": "user_default",
        "name": "小明",
        "phone": "138****1234",
        "addresses": [
            {"label": "home", "street": "朝阳区望京SOHO T1 1801", "city": "北京"},
            {"label": "office", "street": "海淀区中关村软件园二期B座", "city": "北京"},
        ],
        "preferences": {
            "dietary_restrictions": [],
            "favorite_cuisines": ["sichuan", "healthy"],
            "spice_level": "medium",
            "default_address_label": "home",
        },
        "order_history": [
            {
                "restaurant_name": "沙拉轻食坊",
                "items": ["凯撒沙拉", "鲜榨橙汁"],
                "date": "2026-03-10",
            },
            {
                "restaurant_name": "必胜客 (Pizza Hut)",
                "items": ["超级至尊披萨", "可口可乐"],
                "date": "2026-03-05",
            },
        ],
    }
}


class GetUserProfile(Tool):
    @property
    def name(self) -> str:
        return "get_user_profile"

    @property
    def description(self) -> str:
        return (
            "Retrieve user profile including name, saved addresses, dietary "
            "preferences, and favorite cuisines. Use this to personalize the "
            "ordering experience."
        )

    def parameters_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
            },
            "required": ["user_id"],
        }

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        user_id = kwargs["user_id"]
        user = _MOCK_USERS.get(user_id)
        if user is None:
            return {"error": f"User '{user_id}' not found.", "user_id": user_id}
        return {
            "user_id": user["user_id"],
            "name": user["name"],
            "addresses": user["addresses"],
            "preferences": user["preferences"],
        }


class GetOrderHistory(Tool):
    @property
    def name(self) -> str:
        return "get_order_history"

    @property
    def description(self) -> str:
        return (
            "Get a user's recent order history to understand their preferences "
            "and fulfill requests like 'order the same as last time'."
        )

    def parameters_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "description": "Max number of recent orders to return.",
                    "default": 5,
                },
            },
            "required": ["user_id"],
        }

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        user_id = kwargs["user_id"]
        user = _MOCK_USERS.get(user_id)
        if user is None:
            return {"error": f"User '{user_id}' not found."}
        limit = kwargs.get("limit", 5)
        return {"user_id": user_id, "orders": user["order_history"][:limit]}

"""Tools for restaurant search, menu browsing, and availability checks.

In production these would call real external APIs (Meituan, Eleme, etc.).
Here we provide a mock implementation that returns realistic data so the
Agent workflow can be developed and tested end-to-end.
"""

from __future__ import annotations

from typing import Any

from autoorder.models.domain import Address, MenuItem, Restaurant
from autoorder.tools.base import Tool

# ---------------------------------------------------------------------------
# Mock data — replace with real API calls in production
# ---------------------------------------------------------------------------

_MOCK_RESTAURANTS: list[Restaurant] = [
    Restaurant(
        restaurant_id="rest_001",
        name="必胜客 (Pizza Hut)",
        cuisine="western",
        rating=4.5,
        is_open=True,
        delivery_fee=5.0,
        min_order=30.0,
        estimated_delivery_minutes=35,
        menu=[
            MenuItem(
                item_id="ph_001",
                name="超级至尊披萨",
                description="经典超级至尊，满载丰富配料",
                price=89.0,
                category="pizza",
                tags=["bestseller"],
                customizations=["加芝士", "薄底", "厚底"],
            ),
            MenuItem(
                item_id="ph_002",
                name="薯条",
                description="金黄酥脆薯条",
                price=19.0,
                category="sides",
                tags=[],
            ),
            MenuItem(
                item_id="ph_003",
                name="烤鸡翅",
                description="香烤鸡翅6块装",
                price=29.0,
                category="sides",
                tags=["spicy"],
            ),
            MenuItem(
                item_id="ph_004",
                name="可口可乐",
                description="冰镇可乐 500ml",
                price=9.0,
                category="drinks",
                tags=[],
            ),
        ],
    ),
    Restaurant(
        restaurant_id="rest_002",
        name="沙拉轻食坊",
        cuisine="healthy",
        rating=4.7,
        is_open=True,
        delivery_fee=3.0,
        min_order=20.0,
        estimated_delivery_minutes=25,
        menu=[
            MenuItem(
                item_id="sl_001",
                name="凯撒沙拉",
                description="新鲜罗马生菜配凯撒酱",
                price=32.0,
                category="salad",
                tags=["vegetarian"],
                customizations=["不加沙拉酱", "少酱", "加鸡胸肉"],
            ),
            MenuItem(
                item_id="sl_002",
                name="牛油果鸡肉碗",
                description="低卡高蛋白轻食碗",
                price=38.0,
                category="bowl",
                tags=["high-protein"],
            ),
            MenuItem(
                item_id="sl_003",
                name="鲜榨橙汁",
                description="现榨橙汁 350ml",
                price=15.0,
                category="drinks",
                tags=["fresh"],
            ),
        ],
    ),
    Restaurant(
        restaurant_id="rest_003",
        name="川味坊",
        cuisine="sichuan",
        rating=4.6,
        is_open=True,
        delivery_fee=4.0,
        min_order=25.0,
        estimated_delivery_minutes=30,
        menu=[
            MenuItem(
                item_id="sc_001",
                name="麻婆豆腐",
                description="正宗川味麻婆豆腐",
                price=28.0,
                category="main",
                tags=["spicy", "numbing"],
            ),
            MenuItem(
                item_id="sc_002",
                name="水煮鱼",
                description="鲜嫩鱼片配麻辣汤底",
                price=58.0,
                category="main",
                tags=["spicy", "bestseller"],
            ),
            MenuItem(
                item_id="sc_003",
                name="担担面",
                description="经典担担面",
                price=22.0,
                category="noodles",
                tags=["spicy"],
            ),
        ],
    ),
]

_RESTAURANT_MAP = {r.restaurant_id: r for r in _MOCK_RESTAURANTS}


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------


class SearchRestaurants(Tool):
    @property
    def name(self) -> str:
        return "search_restaurants"

    @property
    def description(self) -> str:
        return (
            "Search for nearby restaurants. Can filter by cuisine type, "
            "keyword, or tag (e.g. 'spicy', 'vegetarian'). "
            "Returns a list of restaurants with basic info."
        )

    def parameters_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Free-text search query (cuisine, restaurant name, dish keyword).",
                },
                "cuisine": {
                    "type": "string",
                    "description": "Filter by cuisine type, e.g. 'sichuan', 'western', 'healthy'.",
                },
            },
            "required": [],
        }

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        query = kwargs.get("query", "").lower()
        cuisine = kwargs.get("cuisine", "").lower()

        results = []
        for r in _MOCK_RESTAURANTS:
            if cuisine and cuisine not in r.cuisine.lower():
                continue
            if query and query not in r.name.lower() and not any(
                query in item.name.lower() or query in " ".join(item.tags)
                for item in r.menu
            ):
                continue
            results.append(
                {
                    "restaurant_id": r.restaurant_id,
                    "name": r.name,
                    "cuisine": r.cuisine,
                    "rating": r.rating,
                    "is_open": r.is_open,
                    "delivery_fee": r.delivery_fee,
                    "estimated_delivery_minutes": r.estimated_delivery_minutes,
                }
            )
        if not results:
            results = [
                {
                    "restaurant_id": r.restaurant_id,
                    "name": r.name,
                    "cuisine": r.cuisine,
                    "rating": r.rating,
                    "is_open": r.is_open,
                    "delivery_fee": r.delivery_fee,
                    "estimated_delivery_minutes": r.estimated_delivery_minutes,
                }
                for r in _MOCK_RESTAURANTS
            ]
        return {"restaurants": results}


class GetMenu(Tool):
    @property
    def name(self) -> str:
        return "get_menu"

    @property
    def description(self) -> str:
        return (
            "Get the full menu for a specific restaurant including prices, "
            "availability, and customization options."
        )

    def parameters_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "restaurant_id": {
                    "type": "string",
                    "description": "The restaurant's unique identifier.",
                },
            },
            "required": ["restaurant_id"],
        }

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        restaurant_id = kwargs["restaurant_id"]
        restaurant = _RESTAURANT_MAP.get(restaurant_id)
        if restaurant is None:
            return {"error": f"Restaurant '{restaurant_id}' not found."}
        return {
            "restaurant_id": restaurant.restaurant_id,
            "name": restaurant.name,
            "is_open": restaurant.is_open,
            "delivery_fee": restaurant.delivery_fee,
            "min_order": restaurant.min_order,
            "menu": [item.model_dump() for item in restaurant.menu],
        }


class CheckItemAvailability(Tool):
    @property
    def name(self) -> str:
        return "check_item_availability"

    @property
    def description(self) -> str:
        return "Check whether specific menu items are currently available."

    def parameters_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "restaurant_id": {"type": "string"},
                "item_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of item IDs to check.",
                },
            },
            "required": ["restaurant_id", "item_ids"],
        }

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        restaurant = _RESTAURANT_MAP.get(kwargs["restaurant_id"])
        if restaurant is None:
            return {"error": "Restaurant not found."}
        item_map = {item.item_id: item for item in restaurant.menu}
        results = {}
        for item_id in kwargs["item_ids"]:
            item = item_map.get(item_id)
            if item is None:
                results[item_id] = {"available": False, "reason": "Item not found on menu."}
            else:
                results[item_id] = {"available": item.available, "name": item.name}
        return {"availability": results}

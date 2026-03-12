"""Tests for tool implementations."""

import pytest

from autoorder.tools.base import ToolRegistry
from autoorder.tools.delivery import TrackDelivery
from autoorder.tools.ordering import CancelOrder, ConfirmOrder, CreateOrder
from autoorder.tools.restaurant import CheckItemAvailability, GetMenu, SearchRestaurants
from autoorder.tools.user_memory import GetOrderHistory, GetUserProfile


@pytest.mark.asyncio
async def test_search_restaurants_all():
    tool = SearchRestaurants()
    result = await tool.run()
    assert "restaurants" in result
    assert len(result["restaurants"]) > 0


@pytest.mark.asyncio
async def test_search_restaurants_by_cuisine():
    tool = SearchRestaurants()
    result = await tool.run(cuisine="sichuan")
    assert all(r["cuisine"] == "sichuan" for r in result["restaurants"])


@pytest.mark.asyncio
async def test_get_menu():
    tool = GetMenu()
    result = await tool.run(restaurant_id="rest_001")
    assert result["name"] == "必胜客 (Pizza Hut)"
    assert len(result["menu"]) > 0


@pytest.mark.asyncio
async def test_get_menu_not_found():
    tool = GetMenu()
    result = await tool.run(restaurant_id="nonexistent")
    assert "error" in result


@pytest.mark.asyncio
async def test_check_item_availability():
    tool = CheckItemAvailability()
    result = await tool.run(restaurant_id="rest_001", item_ids=["ph_001", "ph_999"])
    avail = result["availability"]
    assert avail["ph_001"]["available"] is True
    assert avail["ph_999"]["available"] is False


@pytest.mark.asyncio
async def test_create_and_confirm_order():
    create = CreateOrder()
    order = await create.run(
        user_id="u1",
        restaurant_id="rest_001",
        restaurant_name="Pizza Hut",
        items=[{"item_id": "ph_001", "name": "Pizza", "quantity": 1, "unit_price": 89.0}],
        delivery_fee=5.0,
    )
    assert order["status"] == "pending_confirmation"
    assert order["total"] == 94.0

    confirm = ConfirmOrder()
    result = await confirm.run(order_id=order["order_id"])
    assert result["status"] == "confirmed"
    assert "payment_link" in result


@pytest.mark.asyncio
async def test_cancel_order():
    create = CreateOrder()
    order = await create.run(
        user_id="u1",
        restaurant_id="rest_001",
        restaurant_name="Pizza Hut",
        items=[{"item_id": "ph_001", "name": "Pizza", "quantity": 1, "unit_price": 89.0}],
    )
    cancel = CancelOrder()
    result = await cancel.run(order_id=order["order_id"])
    assert result["status"] == "cancelled"


@pytest.mark.asyncio
async def test_track_delivery():
    tool = TrackDelivery()
    result = await tool.run(order_id="test_order")
    assert "rider_name" in result
    assert "eta_minutes" in result


@pytest.mark.asyncio
async def test_get_user_profile():
    tool = GetUserProfile()
    result = await tool.run(user_id="user_default")
    assert result["name"] == "小明"
    assert len(result["addresses"]) == 2


@pytest.mark.asyncio
async def test_get_order_history():
    tool = GetOrderHistory()
    result = await tool.run(user_id="user_default")
    assert len(result["orders"]) > 0


def test_tool_registry():
    registry = ToolRegistry()
    tool = SearchRestaurants()
    registry.register(tool)
    assert registry.get("search_restaurants") is tool
    assert len(registry.all_tools()) == 1
    anthropic_tools = registry.to_anthropic_tools()
    assert anthropic_tools[0]["name"] == "search_restaurants"
    assert "input_schema" in anthropic_tools[0]

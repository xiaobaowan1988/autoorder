"""Tests for domain models."""

from autoorder.models.domain import (
    Address,
    ConversationSession,
    Order,
    OrderItem,
    OrderStatus,
    UserPreferences,
    UserProfile,
)


def test_order_item_subtotal():
    item = OrderItem(item_id="x", name="Pizza", quantity=2, unit_price=50.0)
    assert item.subtotal == 100.0


def test_order_total():
    order = Order(
        user_id="u1",
        restaurant_id="r1",
        items=[
            OrderItem(item_id="a", name="A", quantity=1, unit_price=30.0),
            OrderItem(item_id="b", name="B", quantity=2, unit_price=10.0),
        ],
        delivery_fee=5.0,
    )
    assert order.items_total == 50.0
    assert order.total == 55.0


def test_order_default_status():
    order = Order(user_id="u1", restaurant_id="r1")
    assert order.status == OrderStatus.DRAFT


def test_user_profile_defaults():
    profile = UserProfile(name="Test")
    assert profile.user_id  # auto-generated
    assert profile.addresses == []
    assert profile.preferences.spice_level == "medium"


def test_conversation_session():
    session = ConversationSession(user_id="u1")
    assert session.session_id
    assert session.messages == []
    assert session.current_order is None

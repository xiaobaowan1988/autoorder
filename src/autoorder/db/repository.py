"""Data access layer — CRUD operations for users, orders, and conversations."""

from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from autoorder.db.tables import ConversationRow, OrderRow, UserRow
from autoorder.models.domain import (
    Address,
    ConversationMessage,
    ConversationSession,
    Order,
    OrderItem,
    OrderStatus,
    PaymentStatus,
    UserPreferences,
    UserProfile,
)


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------


async def get_user(session: AsyncSession, user_id: str) -> UserProfile | None:
    row = await session.get(UserRow, user_id)
    if row is None:
        return None
    return UserProfile(
        user_id=row.user_id,
        name=row.name,
        phone=row.phone,
        addresses=[Address(**a) for a in json.loads(row.addresses_json)],
        preferences=UserPreferences(**json.loads(row.preferences_json)),
        created_at=row.created_at,
    )


async def upsert_user(session: AsyncSession, user: UserProfile) -> None:
    row = await session.get(UserRow, user.user_id)
    if row is None:
        row = UserRow(user_id=user.user_id)
        session.add(row)
    row.name = user.name
    row.phone = user.phone
    row.addresses_json = json.dumps([a.model_dump() for a in user.addresses])
    row.preferences_json = json.dumps(user.preferences.model_dump())
    await session.commit()


# ---------------------------------------------------------------------------
# Order
# ---------------------------------------------------------------------------


async def save_order(session: AsyncSession, order: Order) -> None:
    row = await session.get(OrderRow, order.order_id)
    if row is None:
        row = OrderRow(order_id=order.order_id)
        session.add(row)
    row.user_id = order.user_id
    row.restaurant_id = order.restaurant_id
    row.restaurant_name = order.restaurant_name
    row.items_json = json.dumps([i.model_dump() for i in order.items])
    row.delivery_address_json = json.dumps(order.delivery_address.model_dump())
    row.delivery_fee = order.delivery_fee
    row.status = order.status.value
    row.payment_status = order.payment_status.value
    row.scheduled_time = order.scheduled_time
    row.special_instructions = order.special_instructions
    row.updated_at = datetime.utcnow()
    await session.commit()


async def get_order(session: AsyncSession, order_id: str) -> Order | None:
    row = await session.get(OrderRow, order_id)
    if row is None:
        return None
    return _row_to_order(row)


async def list_user_orders(
    session: AsyncSession, user_id: str, limit: int = 10
) -> list[Order]:
    stmt = (
        select(OrderRow)
        .where(OrderRow.user_id == user_id)
        .order_by(OrderRow.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return [_row_to_order(r) for r in result.scalars().all()]


def _row_to_order(row: OrderRow) -> Order:
    return Order(
        order_id=row.order_id,
        user_id=row.user_id,
        restaurant_id=row.restaurant_id,
        restaurant_name=row.restaurant_name,
        items=[OrderItem(**i) for i in json.loads(row.items_json)],
        delivery_address=Address(**json.loads(row.delivery_address_json)),
        delivery_fee=row.delivery_fee,
        status=OrderStatus(row.status),
        payment_status=PaymentStatus(row.payment_status),
        scheduled_time=row.scheduled_time,
        special_instructions=row.special_instructions,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


# ---------------------------------------------------------------------------
# Conversation
# ---------------------------------------------------------------------------


async def save_conversation(session: AsyncSession, conv: ConversationSession) -> None:
    row = await session.get(ConversationRow, conv.session_id)
    if row is None:
        row = ConversationRow(session_id=conv.session_id)
        session.add(row)
    row.user_id = conv.user_id
    row.messages_json = json.dumps([m.model_dump(mode="json") for m in conv.messages])
    row.current_order_json = (
        json.dumps(conv.current_order.model_dump(mode="json"))
        if conv.current_order
        else None
    )
    await session.commit()


async def get_conversation(
    session: AsyncSession, session_id: str
) -> ConversationSession | None:
    row = await session.get(ConversationRow, session_id)
    if row is None:
        return None
    current_order = None
    if row.current_order_json:
        current_order = Order(**json.loads(row.current_order_json))
    return ConversationSession(
        session_id=row.session_id,
        user_id=row.user_id,
        messages=[ConversationMessage(**m) for m in json.loads(row.messages_json)],
        current_order=current_order,
        created_at=row.created_at,
    )

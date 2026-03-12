"""SQLAlchemy table definitions for persistent storage."""

from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, String, Text
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class UserRow(Base):
    __tablename__ = "users"

    user_id = Column(String, primary_key=True)
    name = Column(String, nullable=False, default="")
    phone = Column(String, default="")
    addresses_json = Column(Text, default="[]")
    preferences_json = Column(Text, default="{}")
    created_at = Column(DateTime, default=datetime.utcnow)


class OrderRow(Base):
    __tablename__ = "orders"

    order_id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False, index=True)
    restaurant_id = Column(String, default="")
    restaurant_name = Column(String, default="")
    items_json = Column(Text, default="[]")
    delivery_address_json = Column(Text, default="{}")
    delivery_fee = Column(Float, default=0.0)
    status = Column(String, default="draft")
    payment_status = Column(String, default="pending")
    scheduled_time = Column(DateTime, nullable=True)
    special_instructions = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ConversationRow(Base):
    __tablename__ = "conversations"

    session_id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False, index=True)
    messages_json = Column(Text, default="[]")
    current_order_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

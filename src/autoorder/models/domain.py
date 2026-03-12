"""Domain models for the food ordering system."""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# --- Enums ---


class OrderStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_CONFIRMATION = "pending_confirmation"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    FAILED = "failed"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    AUTHORIZED = "authorized"
    COMPLETED = "completed"
    REFUNDED = "refunded"
    FAILED = "failed"


# --- User & Address ---


class Address(BaseModel):
    label: str = ""  # e.g. "home", "office"
    street: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""
    country: str = "CN"
    lat: float | None = None
    lng: float | None = None


class UserPreferences(BaseModel):
    dietary_restrictions: list[str] = Field(default_factory=list)
    favorite_cuisines: list[str] = Field(default_factory=list)
    spice_level: str = "medium"
    default_address_label: str = "home"
    default_payment_method: str = ""


class UserProfile(BaseModel):
    user_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    phone: str = ""
    addresses: list[Address] = Field(default_factory=list)
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    created_at: datetime = Field(default_factory=datetime.utcnow)


# --- Restaurant & Menu ---


class MenuItem(BaseModel):
    item_id: str = ""
    name: str = ""
    description: str = ""
    price: float = 0.0
    category: str = ""
    available: bool = True
    tags: list[str] = Field(default_factory=list)  # e.g. ["spicy", "vegetarian"]
    customizations: list[str] = Field(default_factory=list)


class Restaurant(BaseModel):
    restaurant_id: str = ""
    name: str = ""
    cuisine: str = ""
    rating: float = 0.0
    address: Address = Field(default_factory=Address)
    is_open: bool = True
    delivery_fee: float = 0.0
    min_order: float = 0.0
    estimated_delivery_minutes: int = 30
    menu: list[MenuItem] = Field(default_factory=list)


# --- Order ---


class OrderItem(BaseModel):
    item_id: str = ""
    restaurant_id: str = ""
    name: str = ""
    quantity: int = 1
    unit_price: float = 0.0
    notes: str = ""  # e.g. "no salad dressing"

    @property
    def subtotal(self) -> float:
        return self.unit_price * self.quantity


class Order(BaseModel):
    order_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    restaurant_id: str = ""
    restaurant_name: str = ""
    items: list[OrderItem] = Field(default_factory=list)
    delivery_address: Address = Field(default_factory=Address)
    delivery_fee: float = 0.0
    status: OrderStatus = OrderStatus.DRAFT
    payment_status: PaymentStatus = PaymentStatus.PENDING
    scheduled_time: datetime | None = None
    special_instructions: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def items_total(self) -> float:
        return sum(item.subtotal for item in self.items)

    @property
    def total(self) -> float:
        return self.items_total + self.delivery_fee


# --- Delivery Tracking ---


class DeliveryStatus(BaseModel):
    order_id: str = ""
    rider_name: str = ""
    rider_phone: str = ""
    current_lat: float | None = None
    current_lng: float | None = None
    eta_minutes: int = 0
    status: str = ""


# --- Agent conversation ---


class ConversationMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ConversationSession(BaseModel):
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    messages: list[ConversationMessage] = Field(default_factory=list)
    current_order: Order | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

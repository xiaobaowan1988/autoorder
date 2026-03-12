"""Tools for order creation, pricing, and payment link generation."""

from __future__ import annotations

import uuid
from typing import Any

from autoorder.models.domain import Order, OrderItem, OrderStatus, PaymentStatus
from autoorder.tools.base import Tool

# In-memory store for demo — production uses the DB via repository
_ORDERS: dict[str, dict[str, Any]] = {}


class CreateOrder(Tool):
    @property
    def name(self) -> str:
        return "create_order"

    @property
    def description(self) -> str:
        return (
            "Create a new food order. Takes the restaurant, items with quantities, "
            "delivery address, and optional notes. Returns the draft order with "
            "computed totals for user confirmation."
        )

    def parameters_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "user_id": {"type": "string"},
                "restaurant_id": {"type": "string"},
                "restaurant_name": {"type": "string"},
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "item_id": {"type": "string"},
                            "name": {"type": "string"},
                            "quantity": {"type": "integer", "minimum": 1},
                            "unit_price": {"type": "number"},
                            "notes": {"type": "string"},
                        },
                        "required": ["item_id", "name", "quantity", "unit_price"],
                    },
                },
                "delivery_address": {"type": "string", "description": "Delivery address text"},
                "delivery_fee": {"type": "number"},
                "scheduled_time": {
                    "type": "string",
                    "description": "ISO-8601 datetime for scheduled delivery, or empty for ASAP.",
                },
                "special_instructions": {"type": "string"},
            },
            "required": ["user_id", "restaurant_id", "restaurant_name", "items"],
        }

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        order_id = str(uuid.uuid4())
        items = kwargs["items"]
        delivery_fee = kwargs.get("delivery_fee", 0.0)
        items_total = sum(i["unit_price"] * i["quantity"] for i in items)

        order_data = {
            "order_id": order_id,
            "user_id": kwargs["user_id"],
            "restaurant_id": kwargs["restaurant_id"],
            "restaurant_name": kwargs["restaurant_name"],
            "items": items,
            "delivery_address": kwargs.get("delivery_address", ""),
            "delivery_fee": delivery_fee,
            "items_total": items_total,
            "total": items_total + delivery_fee,
            "status": OrderStatus.PENDING_CONFIRMATION.value,
            "payment_status": PaymentStatus.PENDING.value,
            "special_instructions": kwargs.get("special_instructions", ""),
        }
        _ORDERS[order_id] = order_data
        return order_data


class ConfirmOrder(Tool):
    @property
    def name(self) -> str:
        return "confirm_order"

    @property
    def description(self) -> str:
        return (
            "Confirm a pending order after the user has reviewed it. "
            "This generates a payment link for the user to complete payment. "
            "The Agent should NOT auto-pay — the user must authorize payment."
        )

    def parameters_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
            },
            "required": ["order_id"],
        }

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        order_id = kwargs["order_id"]
        order = _ORDERS.get(order_id)
        if order is None:
            return {"error": f"Order '{order_id}' not found."}

        order["status"] = OrderStatus.CONFIRMED.value
        order["payment_status"] = PaymentStatus.AUTHORIZED.value
        payment_link = f"https://pay.example.com/order/{order_id}"

        return {
            "order_id": order_id,
            "status": order["status"],
            "total": order["total"],
            "payment_link": payment_link,
            "message": "Order confirmed. Please complete payment using the link provided.",
        }


class CancelOrder(Tool):
    @property
    def name(self) -> str:
        return "cancel_order"

    @property
    def description(self) -> str:
        return "Cancel an order that has not yet been picked up by a delivery rider."

    def parameters_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "reason": {"type": "string"},
            },
            "required": ["order_id"],
        }

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        order_id = kwargs["order_id"]
        order = _ORDERS.get(order_id)
        if order is None:
            return {"error": f"Order '{order_id}' not found."}
        cancellable = order["status"] in (
            OrderStatus.DRAFT.value,
            OrderStatus.PENDING_CONFIRMATION.value,
            OrderStatus.CONFIRMED.value,
        )
        if not cancellable:
            return {
                "error": "Order cannot be cancelled — it is already being prepared or delivered."
            }
        order["status"] = OrderStatus.CANCELLED.value
        return {
            "order_id": order_id,
            "status": order["status"],
            "message": "Order has been cancelled.",
        }

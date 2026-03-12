"""Tools for delivery tracking."""

from __future__ import annotations

import random
from typing import Any

from autoorder.tools.base import Tool


class TrackDelivery(Tool):
    @property
    def name(self) -> str:
        return "track_delivery"

    @property
    def description(self) -> str:
        return (
            "Get real-time delivery tracking information for an order, "
            "including rider location and estimated arrival time."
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
        # Mock tracking data
        return {
            "order_id": kwargs["order_id"],
            "rider_name": "李师傅",
            "rider_phone": "138****5678",
            "eta_minutes": random.randint(10, 35),
            "status": "on_the_way",
            "current_location": "距您约1.2公里",
        }

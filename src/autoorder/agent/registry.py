"""Build and return the default tool registry with all available tools."""

from autoorder.tools.base import ToolRegistry
from autoorder.tools.delivery import TrackDelivery
from autoorder.tools.ordering import CancelOrder, ConfirmOrder, CreateOrder
from autoorder.tools.restaurant import CheckItemAvailability, GetMenu, SearchRestaurants
from autoorder.tools.user_memory import GetOrderHistory, GetUserProfile


def build_default_registry() -> ToolRegistry:
    """Create a ToolRegistry populated with all food-ordering tools."""
    registry = ToolRegistry()
    registry.register(SearchRestaurants())
    registry.register(GetMenu())
    registry.register(CheckItemAvailability())
    registry.register(CreateOrder())
    registry.register(ConfirmOrder())
    registry.register(CancelOrder())
    registry.register(TrackDelivery())
    registry.register(GetUserProfile())
    registry.register(GetOrderHistory())
    return registry

"""Base class for Agent tools and the tool registry."""

from __future__ import annotations

import abc
from typing import Any


class Tool(abc.ABC):
    """A callable capability that the Agent can invoke."""

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Unique identifier used by the LLM to call this tool."""

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """Human-readable description shown to the LLM."""

    @abc.abstractmethod
    def parameters_schema(self) -> dict[str, Any]:
        """JSON Schema describing the tool's input parameters."""

    @abc.abstractmethod
    async def run(self, **kwargs: Any) -> dict[str, Any]:
        """Execute the tool and return a JSON-serializable result."""

    def to_anthropic_tool(self) -> dict[str, Any]:
        """Format this tool for the Anthropic tool-use API."""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.parameters_schema(),
        }


class ToolRegistry:
    """Central registry that holds all available tools."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def all_tools(self) -> list[Tool]:
        return list(self._tools.values())

    def to_anthropic_tools(self) -> list[dict[str, Any]]:
        return [t.to_anthropic_tool() for t in self._tools.values()]

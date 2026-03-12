"""The AI Agent core — an agentic loop using Anthropic's tool-use API.

Implements a ReAct-style loop:
  1. Send conversation + tools to the LLM
  2. If the LLM returns tool_use blocks, execute them and feed results back
  3. Repeat until the LLM produces a final text response or max iterations hit
"""

from __future__ import annotations

import json
import logging
from typing import Any

import anthropic

from autoorder.agent.prompts import SYSTEM_PROMPT
from autoorder.config import settings
from autoorder.tools.base import ToolRegistry

logger = logging.getLogger(__name__)

# Safety: maximum number of agent iterations to prevent infinite loops
MAX_ITERATIONS = settings.agent_max_iterations


class FoodOrderingAgent:
    """Stateful agent that processes a user conversation turn."""

    def __init__(self, registry: ToolRegistry, user_id: str = "user_default") -> None:
        self.registry = registry
        self.user_id = user_id
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    async def process_message(
        self,
        user_message: str,
        conversation_history: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Run the agentic loop for a single user turn.

        Returns:
            {
                "reply": str,              # final text response to the user
                "tool_calls": list[dict],  # log of tools invoked during this turn
                "conversation": list[dict] # updated conversation history
            }
        """
        messages = list(conversation_history or [])
        messages.append({"role": "user", "content": user_message})

        tools = self.registry.to_anthropic_tools()
        tool_call_log: list[dict[str, Any]] = []

        for iteration in range(MAX_ITERATIONS):
            logger.info("Agent iteration %d", iteration + 1)

            response = self.client.messages.create(
                model=settings.agent_model,
                max_tokens=settings.agent_max_tokens,
                system=SYSTEM_PROMPT,
                tools=tools,
                messages=messages,
            )

            # Determine if we need to execute tools or if we're done
            if response.stop_reason == "end_turn":
                # Final text response
                reply_text = _extract_text(response)
                messages.append({"role": "assistant", "content": response.content})
                return {
                    "reply": reply_text,
                    "tool_calls": tool_call_log,
                    "conversation": messages,
                }

            if response.stop_reason == "tool_use":
                # Execute each tool_use block
                assistant_content = response.content
                messages.append({"role": "assistant", "content": assistant_content})

                tool_results = []
                for block in assistant_content:
                    if block.type != "tool_use":
                        continue

                    tool = self.registry.get(block.name)
                    if tool is None:
                        result = {"error": f"Unknown tool: {block.name}"}
                    else:
                        try:
                            result = await tool.run(**block.input)
                        except Exception as exc:
                            logger.exception("Tool %s failed", block.name)
                            result = {"error": f"Tool execution failed: {exc}"}

                    tool_call_log.append(
                        {
                            "tool": block.name,
                            "input": block.input,
                            "output": result,
                        }
                    )
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, ensure_ascii=False),
                        }
                    )

                messages.append({"role": "user", "content": tool_results})
            else:
                # Unexpected stop reason — return whatever text we have
                reply_text = _extract_text(response)
                messages.append({"role": "assistant", "content": response.content})
                return {
                    "reply": reply_text or "抱歉，我遇到了一些问题，请稍后再试。",
                    "tool_calls": tool_call_log,
                    "conversation": messages,
                }

        # Max iterations reached — safety guard against infinite loops
        logger.warning("Agent hit max iterations (%d)", MAX_ITERATIONS)
        return {
            "reply": (
                "抱歉，我处理您的请求时步骤过多，请尝试简化您的需求，"
                "或者我可以为您转接人工客服。"
            ),
            "tool_calls": tool_call_log,
            "conversation": messages,
        }


def _extract_text(response: Any) -> str:
    """Extract text content from an Anthropic response."""
    parts = []
    for block in response.content:
        if hasattr(block, "text"):
            parts.append(block.text)
    return "\n".join(parts)

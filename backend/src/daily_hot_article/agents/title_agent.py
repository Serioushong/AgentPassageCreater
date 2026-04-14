"""Agent 1: Title generation agent"""
from typing import Any

import asyncio

from daily_hot_article.agents.base import BaseAgent


class TitleAgent(BaseAgent):
    """Agent 1: Generates title options for the article topic.

    Generates at least 3 different style title options.
    """

    name = "TitleAgent"

    async def run(
        self,
        context: dict[str, Any],
        event_queue: asyncio.Queue | None = None,
    ) -> dict[str, Any]:
        """Generate title options based on topic.

        Args:
            context: Must contain 'topic' key
            event_queue: Optional SSE queue

        Returns:
            context with 'titles' key containing list of title options
        """
        topic = context.get("topic", "")

        # Emit progress
        await self.emit_event(event_queue, "progress", {
            "stage": "title_generation",
            "message": "Generating title options...",
            "percent": 10,
        })

        # Placeholder implementation - call LLM in production
        # For now, return mock titles
        titles = [
            f"深度解析：{topic}的未来趋势",
            f"{topic}：你需要知道的五大关键点",
            f"从入门到精通：{topic}完全指南",
        ]

        # Emit delta events with streaming (placeholder)
        for i, title in enumerate(titles):
            await self.emit_event(event_queue, "delta", {
                "content": f"Title option {i+1}: {title}\n",
                "agent": self.name,
            })
            await asyncio.sleep(0.1)  # Simulate streaming

        # Emit done event with final result
        await self.emit_event(event_queue, "done", {
            "result": {"titles": titles},
            "agent": self.name,
        })

        return {**context, "titles": titles}
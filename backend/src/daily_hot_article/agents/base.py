"""Base agent class and protocols"""
from abc import ABC, abstractmethod
from typing import Any

import asyncio


class BaseAgent(ABC):
    """Base class for all agents in the pipeline.

    Each agent implements a specific step in the article generation process.
    """

    name: str = "BaseAgent"

    @abstractmethod
    async def run(
        self,
        context: dict[str, Any],
        event_queue: asyncio.Queue | None = None,
    ) -> dict[str, Any]:
        """Run the agent with given context.

        Args:
            context: Shared context containing input data
            event_queue: Optional queue for SSE events

        Returns:
            Updated context with agent output
        """
        pass

    async def emit_event(
        self,
        event_queue: asyncio.Queue | None,
        event_type: str,
        data: dict[str, Any],
    ) -> None:
        """Emit an event to the SSE queue.

        Args:
            event_queue: Queue to emit to
            event_type: Type of event
            data: Event data
        """
        if event_queue is not None:
            from daily_hot_article.sse_events import SSEEvent, SSEEventType
            event = SSEEvent(
                event=SSEEventType(event_type),  # type: ignore[arg-type]
                data=data,
            )
            await event_queue.put(event)
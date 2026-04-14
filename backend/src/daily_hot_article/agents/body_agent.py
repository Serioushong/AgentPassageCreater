"""Agent 3: Body generation agent"""
from typing import Any

import asyncio

from daily_hot_article.agents.base import BaseAgent


class BodyAgent(BaseAgent):
    """Agent 3: Generates article body content in Markdown.

    Streams Markdown content as it's generated.
    """

    name = "BodyAgent"

    async def run(
        self,
        context: dict[str, Any],
        event_queue: asyncio.Queue | None = None,
    ) -> dict[str, Any]:
        """Generate article body based on outline.

        Args:
            context: Must contain 'outline' key
            event_queue: Optional SSE queue

        Returns:
            context with 'body_markdown' key containing full article
        """
        outline = context.get("outline", {})
        title = outline.get("title", "")
        sections = outline.get("sections", [])

        await self.emit_event(event_queue, "progress", {
            "stage": "body_generation",
            "message": "Generating article body...",
            "percent": 50,
        })

        # Build markdown content
        lines = [f"# {title}\n"]

        for section in sections:
            section_title = section.get("title", "")
            description = section.get("description", "")

            lines.append(f"\n## {section_title}\n")
            lines.append(f"*{description}*\n")

            # Placeholder content - in production, call LLM for each section
            lines.append(f"这里是关于「{section_title}」的详细内容。")
            lines.append("")

        body_markdown = "\n".join(lines)

        # Stream the content in chunks
        chunk_size = 50
        for i in range(0, len(body_markdown), chunk_size):
            chunk = body_markdown[i:i+chunk_size]
            await self.emit_event(event_queue, "delta", {
                "content": chunk,
                "agent": self.name,
            })
            await asyncio.sleep(0.05)  # Simulate streaming

        await self.emit_event(event_queue, "done", {
            "result": {"body_markdown": body_markdown},
            "agent": self.name,
        })

        return {**context, "body_markdown": body_markdown}
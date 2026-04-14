"""Agent 5: Image execution agent"""
from typing import Any

import asyncio

from daily_hot_article.agents.base import BaseAgent
from daily_hot_article.agents.image_plan_agent import ImagePlan, ImageSlot


class ImageExecutionAgent(BaseAgent):
    """Agent 5: Executes image plan with parallel generation.

    Uses asyncio.Semaphore for concurrency control.
    """

    name = "ImageExecutionAgent"

    def __init__(self, max_concurrent: int = 3):
        """Initialize agent with concurrency limit.

        Args:
            max_concurrent: Maximum number of concurrent image generations
        """
        self.max_concurrent = max_concurrent

    async def run(
        self,
        context: dict[str, Any],
        event_queue: asyncio.Queue | None = None,
    ) -> dict[str, Any]:
        """Execute image plan with parallel image generation.

        Args:
            context: Must contain 'image_plan' key
            event_queue: Optional SSE queue

        Returns:
            context with 'images' key containing list of {position, url}
        """
        plan_data = context.get("image_plan")
        if isinstance(plan_data, ImagePlan):
            image_plan = plan_data
        elif isinstance(plan_data, dict):
            image_plan = ImagePlan(**plan_data)
        else:
            image_plan = ImagePlan(slots=[], total_images=0)

        await self.emit_event(event_queue, "progress", {
            "stage": "image_generation",
            "message": "Generating images...",
            "percent": 90,
        })

        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def generate_image(slot: ImageSlot) -> dict[str, Any]:
            """Generate image for a single slot."""
            async with semaphore:
                # Placeholder - call actual image service based on slot.strategy
                # For now, return placeholder URL
                await asyncio.sleep(0.1)  # Simulate generation
                return {
                    "position": slot.position,
                    "query": slot.query,
                    "strategy": slot.strategy,
                    "url": f"https://placeholder.com/image_{slot.position}.jpg",
                }

        # Generate all images in parallel with semaphore limiting
        tasks = [generate_image(slot) for slot in image_plan.slots]
        images = await asyncio.gather(*tasks)

        # Replace placeholders in markdown
        body_markdown = context.get("body_markdown", "")
        for img in images:
            placeholder = f"{{{{image_{img['position']}}}}}"
            if placeholder in body_markdown:
                body_markdown = body_markdown.replace(placeholder, f"![{img['query']}]({img['url']})")

        await self.emit_event(event_queue, "done", {
            "result": {"images": images},
            "agent": self.name,
        })

        return {**context, "images": images, "body_markdown": body_markdown}
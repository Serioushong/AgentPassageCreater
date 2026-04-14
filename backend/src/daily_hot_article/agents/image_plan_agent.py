"""Agent 4: Image plan agent"""
from typing import Any

import asyncio

from daily_hot_article.agents.base import BaseAgent
from pydantic import BaseModel


class ImageSlot(BaseModel):
    """Image slot in the article."""

    position: int  # Position in article (0 = after title, 1 = after section 1, etc.)
    query: str  # Search query for image
    strategy: str  # Image strategy (pexels, iconify, mermaid, etc.)


class ImagePlan(BaseModel):
    """Image plan for the article."""

    slots: list[ImageSlot]
    total_images: int


class ImagePlanAgent(BaseAgent):
    """Agent 4: Analyzes article and creates image placement plan.

    Outputs structured ImagePlan with positions and search queries.
    """

    name = "ImagePlanAgent"

    async def run(
        self,
        context: dict[str, Any],
        event_queue: asyncio.Queue | None = None,
    ) -> dict[str, Any]:
        """Generate image plan based on article content.

        Args:
            context: Must contain 'body_markdown' or 'outline' key
            event_queue: Optional SSE queue

        Returns:
            context with 'image_plan' key containing ImagePlan
        """
        body_markdown = context.get("body_markdown", "")
        outline = context.get("outline", {})
        sections = outline.get("sections", [])

        await self.emit_event(event_queue, "progress", {
            "stage": "image_plan",
            "message": "Analyzing content and planning images...",
            "percent": 80,
        })

        # Create image slots for each section
        slots = []
        for i, section in enumerate(sections):
            section_title = section.get("title", "")
            if section_title in ["引言", "结论"]:
                continue  # Skip intro/conclusion for images

            slots.append(ImageSlot(
                position=i,
                query=f"{section_title} related image",
                strategy="pexels",  # Default strategy
            ))

        # Ensure at least 2 images
        if len(slots) < 2:
            slots.append(ImageSlot(
                position=len(sections),
                query="cover image",
                strategy="pexels",
            ))

        plan = ImagePlan(slots=slots, total_images=len(slots))

        await self.emit_event(event_queue, "done", {
            "result": {"image_plan": plan.model_dump()},
            "agent": self.name,
        })

        return {**context, "image_plan": plan}
"""Agent 2: Outline generation agent"""
from typing import Any

import asyncio

from daily_hot_article.agents.base import BaseAgent


class OutlineAgent(BaseAgent):
    """Agent 2: Generates article outline based on selected title.

    Generates 3-5 main sections.
    """

    name = "OutlineAgent"

    async def run(
        self,
        context: dict[str, Any],
        event_queue: asyncio.Queue | None = None,
    ) -> dict[str, Any]:
        """Generate outline based on selected title.

        Args:
            context: Must contain 'selected_title' key
            event_queue: Optional SSE queue

        Returns:
            context with 'outline' key containing outline structure
        """
        title = context.get("selected_title", "")
        topic = context.get("topic", "")

        await self.emit_event(event_queue, "progress", {
            "stage": "outline_generation",
            "message": "Generating article outline...",
            "percent": 30,
        })

        # Placeholder implementation
        outline = {
            "title": title,
            "sections": [
                {"title": "引言", "description": f"介绍{topic}的背景和重要性"},
                {"title": "核心概念", "description": "解析关键术语和基础理论"},
                {"title": "发展历程", "description": "回顾相关领域的发展轨迹"},
                {"title": "当前趋势", "description": "分析现状和最新动态"},
                {"title": "未来展望", "description": "预测发展方向和机遇"},
                {"title": "结论", "description": "总结要点和建议"},
            ],
        }

        # Validate section count (3-5)
        section_count = len(outline["sections"])
        if section_count < 3 or section_count > 5:
            # Trim or pad to fit
            outline["sections"] = outline["sections"][:5] if section_count > 5 else outline["sections"] + [
                {"title": "补充", "description": "额外内容"}
            ] * (3 - section_count)

        await self.emit_event(event_queue, "done", {
            "result": {"outline": outline},
            "agent": self.name,
        })

        return {**context, "outline": outline}
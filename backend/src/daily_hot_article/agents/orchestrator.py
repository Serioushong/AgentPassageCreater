"""Agent orchestrator"""
import asyncio
from typing import Any

from daily_hot_article.agents.base import BaseAgent
from daily_hot_article.agents.title_agent import TitleAgent
from daily_hot_article.agents.outline_agent import OutlineAgent
from daily_hot_article.agents.body_agent import BodyAgent
from daily_hot_article.agents.image_plan_agent import ImagePlanAgent
from daily_hot_article.agents.image_execution_agent import ImageExecutionAgent
from daily_hot_article.models import ArticleTask, TaskStatus
from daily_hot_article.task_service import transition_task


class Orchestrator:
    """Orchestrates the five agents in sequence.

    Can inject SSE event queue for streaming updates.
    """

    def __init__(
        self,
        max_concurrent_images: int = 3,
    ):
        """Initialize orchestrator.

        Args:
            max_concurrent_images: Max concurrent image generations
        """
        self.agents: list[BaseAgent] = [
            TitleAgent(),
            OutlineAgent(),
            BodyAgent(),
            ImagePlanAgent(),
            ImageExecutionAgent(max_concurrent=max_concurrent_images),
        ]

    async def run_pipeline(
        self,
        task: ArticleTask,
        event_queue: asyncio.Queue | None = None,
    ) -> dict[str, Any]:
        """Run the full agent pipeline.

        Args:
            task: ArticleTask instance
            event_queue: Optional SSE queue for events

        Returns:
            Final context with all outputs
        """
        context = {
            "task_id": task.id,
            "topic": task.topic,
            "selected_title": task.selected_title,
            "outline": None,
            "body_markdown": None,
            "image_plan": None,
            "images": [],
        }

        # Run each agent in sequence
        for agent in self.agents:
            context = await agent.run(context, event_queue)

            # Handle human-in-the-loop for title selection
            if isinstance(agent, TitleAgent):
                # Transition to TITLES state
                await transition_task(task, TaskStatus.TITLES)

            elif isinstance(agent, OutlineAgent):
                # Transition to OUTLINE state
                await transition_task(task, TaskStatus.OUTLINE)

            elif isinstance(agent, BodyAgent):
                # Transition to IMAGE_PLAN
                await transition_task(task, TaskStatus.IMAGE_PLAN)

            elif isinstance(agent, ImagePlanAgent):
                # Transition to IMAGES
                await transition_task(task, TaskStatus.IMAGES)

            elif isinstance(agent, ImageExecutionAgent):
                # Transition to COMPLETED
                await transition_task(task, TaskStatus.COMPLETED)

        return context


async def run_single_agent(
    agent: BaseAgent,
    context: dict[str, Any],
    event_queue: asyncio.Queue | None = None,
) -> dict[str, Any]:
    """Run a single agent.

    Helper function to run one agent independently.

    Args:
        agent: Agent instance
        context: Context dict
        event_queue: Optional SSE queue

    Returns:
        Updated context
    """
    return await agent.run(context, event_queue)
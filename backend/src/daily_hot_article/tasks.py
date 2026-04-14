"""Task management routes"""
import asyncio
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from daily_hot_article.agents import Orchestrator
from daily_hot_article.api_response import ErrorResponse, ResponseCode
from daily_hot_article.auth import get_current_user_from_request
from daily_hot_article.database import get_db_session
from daily_hot_article.models import ArticleTask, TaskStatus, User
from daily_hot_article.sse_events import SSEEvent, create_error_event

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class CreateTaskRequest(BaseModel):
    """Create task request."""

    topic: str = Field(..., min_length=1, max_length=500, description="Article topic")


class CreateTaskResponse(BaseModel):
    """Create task response."""

    task_id: int
    topic: str
    status: str


@router.post("", response_model=CreateTaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    request: CreateTaskRequest,
    user: User = Depends(get_current_user_from_request),
    session: AsyncSession = Depends(get_db_session),
) -> CreateTaskResponse:
    """Create a new article generation task.

    Creates a task and returns task_id. The pipeline runs asynchronously.
    """
    # Create task
    task = ArticleTask(
        user_id=user.id,
        topic=request.topic,
        status=TaskStatus.PENDING.value,
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)

    return CreateTaskResponse(
        task_id=int(task.id),
        topic=str(task.topic),
        status=str(task.status),
    )


@router.get("/{task_id}/events")
async def task_events(
    task_id: int,
    user: User = Depends(get_current_user_from_request),
    session: AsyncSession = Depends(get_db_session),
) -> StreamingResponse:
    """Subscribe to task events via SSE.

    Streams events from the task pipeline until done or error.
    """
    # Get task
    result = await session.execute(
        select(ArticleTask).where(
            ArticleTask.id == task_id,
            ArticleTask.user_id == user.id,
        )
    )
    task = result.scalar_one_or_none()

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    # Create event queue
    event_queue: asyncio.Queue[SSEEvent | None] = asyncio.Queue()

    # Start pipeline in background
    async def run_pipeline():
        try:
            orchestrator = Orchestrator()
            await orchestrator.run_pipeline(task, event_queue)
        except Exception as e:
            # Emit error event
            error_event = create_error_event(
                code=ResponseCode.INTERNAL_UNKNOWN_ERROR,
                message=str(e),
            )
            await event_queue.put(error_event)
        finally:
            # Signal completion
            await event_queue.put(None)

    # Start the pipeline (fire and forget for SSE)
    asyncio.create_task(run_pipeline())

    # Stream SSE events
    async def event_stream():
        while True:
            event = await event_queue.get()
            if event is None:
                break
            yield event.to_sse_line().encode("utf-8")

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.get("/{task_id}")
async def get_task(
    task_id: int,
    user: User = Depends(get_current_user_from_request),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, Any]:
    """Get task details."""
    result = await session.execute(
        select(ArticleTask).where(
            ArticleTask.id == task_id,
            ArticleTask.user_id == user.id,
        )
    )
    task = result.scalar_one_or_none()

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    return {
        "task_id": int(task.id),
        "topic": str(task.topic),
        "status": str(task.status),
        "selected_title": task.selected_title,
        "outline_json": task.outline_json,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }
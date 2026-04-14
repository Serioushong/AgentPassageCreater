"""Human-in-the-loop title confirmation API"""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from daily_hot_article.auth import get_current_user_from_request
from daily_hot_article.database import get_db_session
from daily_hot_article.models import ArticleTask, TaskStatus, User
from daily_hot_article.task_service import transition_task

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class SelectTitleRequest(BaseModel):
    """Select title request."""

    selected_title: str = Field(..., min_length=1, max_length=255)


class CustomTitleRequest(BaseModel):
    """Custom title request."""

    custom_title: str = Field(..., min_length=1, max_length=255)


@router.post("/{task_id}/title")
async def confirm_title(
    task_id: int,
    user: User = Depends(get_current_user_from_request),
    session: AsyncSession = Depends(get_db_session),
    # Accept either request type
    request: SelectTitleRequest | CustomTitleRequest | None = None,
) -> dict[str, Any]:
    """Confirm or submit title for task.

    Accepts either selected_title (from options) or custom_title.
    Transitions task to outline generation state.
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

    # Check task is in correct state
    if task.status != TaskStatus.TITLES.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task must be in 'titles' state to confirm title, current: {task.status}",
        )

    # Get the title from request
    selected_title = None
    if request is not None:
        if hasattr(request, "selected_title"):
            selected_title = request.selected_title
        elif hasattr(request, "custom_title"):
            selected_title = request.custom_title

    if not selected_title:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either selected_title or custom_title is required",
        )

    # Update task
    task.selected_title = selected_title  # type: ignore[assignment]

    # Transition to TITLE_SELECTED
    await transition_task(task, TaskStatus.TITLE_SELECTED)

    await session.commit()

    return {
        "task_id": int(task.id),
        "selected_title": str(task.selected_title),
        "status": str(task.status),
    }
"""Outline confirmation API"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from daily_hot_article.auth import get_current_user_from_request
from daily_hot_article.database import get_db_session
from daily_hot_article.models import ArticleTask, TaskStatus, User
from daily_hot_article.task_service import transition_task

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("/{task_id}/outline/confirm")
async def confirm_outline(
    task_id: int,
    user: User = Depends(get_current_user_from_request),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    """Confirm outline and proceed to body generation.

    Transitions task from outline_editing or outline to body state.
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
    if task.status not in [TaskStatus.OUTLINE.value, TaskStatus.OUTLINE_EDITING.value]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task must be in 'outline' or 'outline_editing' state, current: {task.status}",
        )

    # Transition to BODY
    await transition_task(task, TaskStatus.BODY)
    await session.commit()

    return {
        "task_id": int(task.id),
        "status": str(task.status),
    }
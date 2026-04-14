"""Outline editing and AI-assisted modification API"""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from daily_hot_article.auth import get_current_user_from_request
from daily_hot_article.database import get_db_session
from daily_hot_article.models import ArticleTask, TaskStatus, User

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


class UpdateOutlineRequest(BaseModel):
    """Update outline request."""

    outline_json: str = Field(..., description="Complete outline JSON")


class AIEditOutlineResponse(BaseModel):
    """AI edit outline response."""

    original_outline: dict[str, Any]
    edited_outline: dict[str, Any]


@router.put("/{task_id}/outline")
async def update_outline(
    task_id: int,
    request: UpdateOutlineRequest,
    user: User = Depends(get_current_user_from_request),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, Any]:
    """Update task outline.

    Accepts complete outline_json and updates the task.
    Task must be in outline or outline_editing state.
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

    # Update outline
    task.outline_json = request.outline_json  # type: ignore[assignment]
    task.status = TaskStatus.OUTLINE_EDITING.value  # type: ignore[assignment]

    await session.commit()

    return {
        "task_id": int(task.id),
        "outline_json": str(task.outline_json),
        "status": str(task.status),
    }


@router.post("/{task_id}/outline/ai-edit")
async def ai_edit_outline(
    task_id: int,
    user: User = Depends(get_current_user_from_request),
    session: AsyncSession = Depends(get_db_session),
) -> AIEditOutlineResponse:
    """AI-assisted outline editing.

    Triggers AI modification based on current outline and returns edited version.
    Task must be in outline_editing state.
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
    if task.status != TaskStatus.OUTLINE_EDITING.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Task must be in 'outline_editing' state, current: {task.status}",
        )

    # Parse current outline
    import json
    outline_str = str(task.outline_json) if task.outline_json else None
    if outline_str:
        original_outline = json.loads(outline_str)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No outline to edit",
        )

    # Placeholder: call AI to edit outline
    # In production, this would call the LLM
    edited_outline = original_outline.copy()
    if "sections" in edited_outline:
        # Add some AI-suggested modifications
        for section in edited_outline["sections"]:
            if "description" in section:
                section["description"] += " (AI优化建议)"

    return AIEditOutlineResponse(
        original_outline=original_outline,
        edited_outline=edited_outline,
    )
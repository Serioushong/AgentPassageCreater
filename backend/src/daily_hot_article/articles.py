"""Article listing and search API"""
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from daily_hot_article.auth import get_current_user_from_request
from daily_hot_article.database import get_db_session
from daily_hot_article.models import ArticleTask, Article, User

router = APIRouter(prefix="/api/articles", tags=["articles"])


class ArticleListItem(BaseModel):
    """Article list item."""

    task_id: int
    title: str
    status: str
    created_at: str


class ArticleListResponse(BaseModel):
    """Article list response."""

    items: list[ArticleListItem]
    total: int
    page: int
    page_size: int


@router.get("")
async def list_articles(
    q: str | None = Query(None, description="Search query"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Page size"),
    user: User = Depends(get_current_user_from_request),
    session: AsyncSession = Depends(get_db_session),
) -> ArticleListResponse:
    """List articles for current user with search and pagination.

    Returns only articles belonging to the current user.
    """
    # Base query - filter by user_id through tasks
    query = (
        select(Article)
        .join(ArticleTask, Article.task_id == ArticleTask.id)
        .where(ArticleTask.user_id == user.id)
    )

    # Apply search filter
    if q:
        search_filter = or_(
            Article.title.ilike(f"%{q}%"),
            ArticleTask.topic.ilike(f"%{q}%"),
        )
        query = query.where(search_filter)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Execute
    result = await session.execute(query)
    articles = result.scalars().all()

    # Build response
    items = [
        ArticleListItem(
            task_id=int(article.task_id),
            title=str(article.title),
            status=str(article.task.status) if article.task else "unknown",
            created_at=article.created_at.isoformat() if article.created_at else "",
        )
        for article in articles
    ]

    return ArticleListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )
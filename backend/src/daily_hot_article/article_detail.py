"""Article detail and export API"""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from daily_hot_article.auth import get_current_user_from_request
from daily_hot_article.database import get_db_session
from daily_hot_article.models import Article, ArticleTask, User

router = APIRouter(prefix="/api/articles", tags=["articles"])


class ArticleDetailResponse(BaseModel):
    """Article detail response."""

    task_id: int
    title: str
    body_markdown: str | None
    cover_image_url: str | None
    topic: str
    status: str
    created_at: str


@router.get("/by-task/{task_id}")
async def get_article_by_task(
    task_id: int,
    user: User = Depends(get_current_user_from_request),
    db: AsyncSession = Depends(get_db_session),
) -> ArticleDetailResponse:
    """Get article details by task_id.

    Returns full article content including markdown and images.
    """
    # Get task first to verify ownership
    task_result = await db.execute(
        select(ArticleTask).where(
            ArticleTask.id == task_id,
            ArticleTask.user_id == user.id,
        )
    )
    task_obj: Any = task_result.scalar_one_or_none()

    if task_obj is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    task_topic = str(task_obj.topic)
    task_status = str(task_obj.status)

    # Get article
    article_result = await db.execute(
        select(Article).where(Article.task_id == task_id)
    )
    article_obj: Any = article_result.scalar_one_or_none()

    if article_obj is None:
        raise HTTPException(
            status_code=404,
            detail="Article not found",
        )

    return ArticleDetailResponse(
        task_id=int(article_obj.task_id),
        title=str(article_obj.title),
        body_markdown=str(article_obj.body_markdown) if article_obj.body_markdown else None,
        cover_image_url=str(article_obj.cover_image_url) if article_obj.cover_image_url else None,
        topic=task_topic,
        status=task_status,
        created_at=article_obj.created_at.isoformat() if article_obj.created_at else "",
    )


@router.get("/by-task/{task_id}/export")
async def export_article(
    task_id: int,
    format: str = Query("md", regex="^(md|html)$"),
    user: User = Depends(get_current_user_from_request),
    db: AsyncSession = Depends(get_db_session),
) -> StreamingResponse:
    """Export article in specified format.

    Supports md (Markdown) and html formats.
    """
    # Get task to verify ownership
    task_result = await db.execute(
        select(ArticleTask).where(
            ArticleTask.id == task_id,
            ArticleTask.user_id == user.id,
        )
    )
    task_obj: Any = task_result.scalar_one_or_none()

    if task_obj is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    # Get article
    article_result = await db.execute(
        select(Article).where(Article.task_id == task_id)
    )
    article_obj: Any = article_result.scalar_one_or_none()

    if article_obj is None:
        raise HTTPException(
            status_code=404,
            detail="Article not found",
        )

    title = str(article_obj.title)
    body = str(article_obj.body_markdown) or ""

    if format == "md":
        content = f"# {title}\n\n{body}"
        media_type = "text/markdown"
        filename = f"article_{task_id}.md"
    else:  # html
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        body {{ max-width: 800px; margin: 0 auto; padding: 20px; font-family: sans-serif; }}
        h1 {{ color: #333; }}
    </style>
</head>
<body>
    <h1>{title}</h1>
    <div>{body.replace(chr(10), '<br>')}</div>
</body>
</html>"""
        content = html_content
        media_type = "text/html"
        filename = f"article_{task_id}.html"

    return StreamingResponse(
        iter([content]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
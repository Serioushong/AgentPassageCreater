"""FastAPI application entry point"""
import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from daily_hot_article import exceptions
from daily_hot_article.auth import router as auth_router
from daily_hot_article.tasks import router as tasks_router
from daily_hot_article.title_confirm import router as title_confirm_router
from daily_hot_article.outline_edit import router as outline_edit_router
from daily_hot_article.outline_confirm import router as outline_confirm_router
from daily_hot_article.articles import router as articles_router
from daily_hot_article.article_detail import router as article_detail_router
from daily_hot_article.billing import router as billing_router
from daily_hot_article.webhook import router as webhook_router
from daily_hot_article.database import close_db_connection
from daily_hot_article.redis_client import close_redis

# Configure logging
logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    yield
    # Cleanup on shutdown
    await close_redis()
    await close_db_connection()


app = FastAPI(
    title="DailyHotArticle",
    lifespan=lifespan,
)


# Register exception handlers
# Type annotations have known mismatch with Starlette base, but handlers work correctly
app.add_exception_handler(RequestValidationError, exceptions.validation_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(StarletteHTTPException, exceptions.http_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(Exception, exceptions.general_exception_handler)


# Include routers
app.include_router(auth_router)
app.include_router(tasks_router)
app.include_router(title_confirm_router)
app.include_router(outline_edit_router)
app.include_router(outline_confirm_router)
app.include_router(articles_router)
app.include_router(article_detail_router)
app.include_router(billing_router)
app.include_router(webhook_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint"""
    return {"status": "ok"}
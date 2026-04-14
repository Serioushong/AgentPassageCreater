"""FastAPI application entry point"""
import logging
from typing import Any

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from daily_hot_article import exceptions

# Configure logging
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="DailyHotArticle")


# Register exception handlers
# Type annotations have known mismatch with Starlette base, but handlers work correctly
app.add_exception_handler(RequestValidationError, exceptions.validation_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(StarletteHTTPException, exceptions.http_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(Exception, exceptions.general_exception_handler)


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint"""
    return {"status": "ok"}
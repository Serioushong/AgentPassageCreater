"""Exception handling utilities"""
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from daily_hot_article.api_response import ErrorResponse, ResponseCode


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic validation errors (422).

    Maps validation errors to unified error response structure.
    """
    errors = exc.errors()
    error_details = []
    for error in errors:
        loc = ".".join(str(loc) for loc in error["loc"])
        error_details.append({"field": loc, "message": error["msg"]})

    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            code=ResponseCode.VALIDATION_MISSING_REQUIRED_FIELD,
            message="Validation error",
            details={"errors": error_details},
        ).model_dump(),
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Handle HTTP exceptions.

    Maps HTTP exceptions to unified error response structure.
    """
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            code=exc.status_code,
            message=exc.detail,
        ).model_dump(),
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unhandled exceptions (500).

    Returns generic error message without exposing internal details.
    Internal error details are logged for debugging.
    """
    import logging
    logging.error(
        f"Unhandled exception: {type(exc).__name__}: {exc}",
        exc_info=True
    )

    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            code=ResponseCode.INTERNAL_UNKNOWN_ERROR,
            message="Internal server error",
        ).model_dump(),
    )
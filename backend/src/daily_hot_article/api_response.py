"""Unified API response models"""
from enum import Enum
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ResponseCode(int, Enum):
    """Business error code enumeration.

    Codes:
        0: Success
        1000-1999: Authentication errors
        2000-2999: Validation errors
        3000-3999: Resource errors
        4000-4999: Business logic errors
        5000-5999: External service errors
        9000-9999: Internal server errors
    """

    SUCCESS = 0

    # Authentication errors (1000-1999)
    AUTH_INVALID_CREDENTIALS = 1001
    AUTH_USER_NOT_FOUND = 1002
    AUTH_USER_ALREADY_EXISTS = 1003
    AUTH_SESSION_EXPIRED = 1004
    AUTH_SESSION_INVALID = 1005

    # Validation errors (2000-2999)
    VALIDATION_INVALID_EMAIL = 2001
    VALIDATION_INVALID_PASSWORD = 2002
    VALIDATION_INVALID_TOPIC = 2003
    VALIDATION_INVALID_TITLE = 2004
    VALIDATION_INVALID_OUTLINE = 2005
    VALIDATION_MISSING_REQUIRED_FIELD = 2006

    # Resource errors (3000-3999)
    RESOURCE_NOT_FOUND = 3001
    RESOURCE_ALREADY_EXISTS = 3002

    # Business logic errors (4000-4999)
    BUSINESS_TASK_NOT_IN_CORRECT_STATE = 4001
    BUSINESS_TITLE_ALREADY_SELECTED = 4002
    BUSINESS_OUTLINE_ALREADY_CONFIRMED = 4003
    BUSINESS_INSUFFICIENT_QUOTA = 4004
    BUSINESS_VIP_REQUIRED = 4005

    # External service errors (5000-5999)
    EXTERNAL_LLM_ERROR = 5001
    EXTERNAL_COS_ERROR = 5002
    EXTERNAL_REDIS_ERROR = 5003
    EXTERNAL_DATABASE_ERROR = 5004
    EXTERNAL_IMAGE_SEARCH_ERROR = 5005

    # Internal server errors (9000-9999)
    INTERNAL_UNKNOWN_ERROR = 9001
    INTERNAL_UNEXPECTED_ERROR = 9002


class ResponseModel(BaseModel, Generic[T]):
    """Unified API response model.

    Attributes:
        code: Response code (0 for success, non-zero for errors)
        message: Human-readable message
        data: Response data (optional, for success responses)
    """

    code: int = 0
    message: str = "Success"
    data: T | None = None


class SuccessResponse(ResponseModel[T]):
    """Success response model"""

    code: int = 0
    message: str = "Success"


class ErrorResponse(BaseModel):
    """Error response model (non-generic for clear error responses)"""

    code: int
    message: str
    details: dict[str, Any] | None = None

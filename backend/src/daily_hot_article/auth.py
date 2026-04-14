import re
import secrets
from datetime import datetime, timedelta
from typing import Any

import bcrypt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from daily_hot_article.api_response import ErrorResponse, ResponseCode
from daily_hot_article.database import get_db_session
from daily_hot_article.models import User
from daily_hot_article.redis_client import get_redis_client, RedisClient

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Password requirements (documented in acceptance criteria)
MIN_PASSWORD_LENGTH = 8
PASSWORD_REGEX = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).*$")


class RegisterRequest(BaseModel):
    """User registration request."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=MIN_PASSWORD_LENGTH, description="Password")


class RegisterResponse(BaseModel):
    """User registration response."""

    user_id: int
    email: str


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    session: AsyncSession = Depends(get_db_session),
) -> RegisterResponse:
    """Register a new user.

    Validates:
    - Email format (via EmailStr)
    - Password strength: min 8 chars, at least one uppercase, one lowercase, one digit

    Stores password securely using bcrypt hashing.
    Returns user_id on success.
    """
    # Validate password strength
    if len(request.password) < MIN_PASSWORD_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters",
        )

    if not PASSWORD_REGEX.match(request.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one uppercase letter, one lowercase letter, and one digit",
        )

    # Check if user already exists
    result = await session.execute(
        select(User).where(User.email == request.email)
    )
    existing_user = result.scalar_one_or_none()

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    # Hash password with bcrypt
    password_hash = _hash_password(request.password)

    # Create user
    user = User(
        email=request.email,
        password_hash=password_hash,
        vip_tier=0,
        quota_json='{"daily_limit": 5, "remaining": 5}',
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    return RegisterResponse(user_id=int(user.id), email=str(user.email))


def _hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against bcrypt hash."""
    return bcrypt.checkpw(password.encode(), password_hash.encode())


class LoginRequest(BaseModel):
    """User login request."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., description="Password")


class LoginResponse(BaseModel):
    """User login response."""

    user_id: int
    email: str
    session_id: str


SESSION_COOKIE_NAME = "session_id"
SESSION_EXPIRY_SECONDS = 7 * 24 * 60 * 60  # 7 days


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    response: Response,
    session: AsyncSession = Depends(get_db_session),
) -> LoginResponse:
    """Login with email and password.

    Creates a random session_id, stores it in Redis with user_id and expiry,
    and sets an HttpOnly cookie for subsequent requests.
    """
    # Find user
    result = await session.execute(
        select(User).where(User.email == request.email)
    )
    user = result.scalar_one_or_none()

    if user is None or not verify_password(request.password, str(user.password_hash)):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Create session
    session_id = secrets.token_urlsafe(32)

    # Store in Redis
    redis = await get_redis_client()
    session_data = f"{user.id}:{user.email}"
    await redis.set(f"session:{session_id}", session_data, ex=SESSION_EXPIRY_SECONDS)

    # Set cookie
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_id,
        httponly=True,
        max_age=SESSION_EXPIRY_SECONDS,
        samesite="lax",
    )

    return LoginResponse(user_id=int(user.id), email=str(user.email), session_id=session_id)


@router.post("/logout")
async def logout(response: Response) -> dict[str, str]:
    """Logout and clear session cookie."""
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return {"message": "Logged out"}


async def get_current_user(
    session: AsyncSession = Depends(get_db_session),
) -> User:
    """Dependency to get current authenticated user from session cookie.

    Raises HTTPException 401 if not authenticated.
    """
    # This is a placeholder - will be called with request
    # Implementation depends on FastAPI's dependency injection
    raise NotImplementedError("Use get_current_user_from_request instead")


async def get_current_user_from_request(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
) -> User:
    """Get current user from request cookies.

    Args:
        request: FastAPI request object
        session: Database session

    Returns:
        User object

    Raises:
        HTTPException: 401 if not authenticated
    """
    session_id = request.cookies.get(SESSION_COOKIE_NAME)
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    # Get from Redis
    redis = await get_redis_client()
    session_data = await redis.get(f"session:{session_id}")

    if not session_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired",
        )

    # Parse user_id
    user_id = int(session_data.split(":")[0])

    # Get user from database
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    return user
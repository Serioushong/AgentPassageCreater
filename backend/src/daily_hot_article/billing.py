"""Stripe billing API"""
import os
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from daily_hot_article.auth import get_current_user_from_request
from daily_hot_article.database import get_db_session
from daily_hot_article.models import User

router = APIRouter(prefix="/api/billing", tags=["billing"])


class CreateCheckoutRequest(BaseModel):
    """Create checkout session request."""

    price_id: str = Field(..., description="Stripe price ID")


class CheckoutResponse(BaseModel):
    """Checkout session response."""

    session_id: str
    url: str


@router.post("/checkout")
async def create_checkout_session(
    request: CreateCheckoutRequest,
    user: User = Depends(get_current_user_from_request),
    session: AsyncSession = Depends(get_db_session),
) -> CheckoutResponse:
    """Create Stripe Checkout Session.

    Creates a checkout session and returns URL for redirect.
    STRIPE_SECRET_KEY must be configured.
    """
    stripe_key = os.environ.get("STRIPE_SECRET_KEY")
    if not stripe_key:
        raise HTTPException(
            status_code=500,
            detail="Stripe not configured",
        )

    # Create checkout session via Stripe API
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.stripe.com/v1/checkout/sessions",
            auth=(stripe_key, ""),
            data={
                "mode": "subscription",
                "line_items[0][price]": request.price_id,
                "line_items[0][quantity]": "1",
                "success_url": f"{os.environ.get('APP_URL', 'http://localhost:3000')}/?success=true",
                "cancel_url": f"{os.environ.get('APP_URL', 'http://localhost:3000')}/?canceled=true",
                "client_reference_id": str(user.id),
            },
        )
        response.raise_for_status()
        data = response.json()

    return CheckoutResponse(
        session_id=data["id"],
        url=data["url"],
    )


@router.get("/plans")
async def get_plans() -> list[dict[str, Any]]:
    """Get available subscription plans.

    Returns list of available plans with prices.
    """
    # Placeholder - in production, fetch from Stripe or database
    return [
        {"id": "price_basic", "name": "Basic", "price": 9900, "currency": "cny", "features": ["5 articles/day"]},
        {"id": "price_pro", "name": "Pro", "price": 19900, "currency": "cny", "features": ["20 articles/day", "Priority support"]},
    ]
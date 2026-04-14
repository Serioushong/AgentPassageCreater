"""Stripe webhook handler"""
import os
import hmac
import hashlib
import json
from typing import Any

from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from daily_hot_article.auth import get_current_user_from_request
from daily_hot_article.database import get_db_session
from daily_hot_article.models import User

router = APIRouter(prefix="/api/billing", tags=["billing"])


def verify_stripe_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify Stripe webhook signature.

    Args:
        payload: Raw request body
        signature: Stripe-Signature header
        secret: Webhook secret

    Returns:
        True if signature is valid
    """
    # Parse signature header
    # Format: t=timestamp,v1=signature
    try:
        parts = dict(p.split("=", 1) for p in signature.split(","))
        timestamp = parts.get("t", "")
        sig = parts.get("v1", "")

        # Compute expected signature
        signed_payload = f"{timestamp}.{payload.decode()}"
        expected_sig = hmac.new(
            secret.encode(),
            signed_payload.encode(),
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(sig, expected_sig)
    except Exception:
        return False


@router.post("/webhook")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db_session),
) -> dict[str, str]:
    """Handle Stripe webhook events.

    Verifies signature, processes events in transaction.
    """
    # Get webhook secret
    webhook_secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "")
    if not webhook_secret:
        raise HTTPException(
            status_code=500,
            detail="Webhook secret not configured",
        )

    # Get signature header
    signature = request.headers.get("Stripe-Signature", "")
    if not signature:
        raise HTTPException(
            status_code=400,
            detail="Missing Stripe-Signature header",
        )

    # Get raw body
    body = await request.body()
    payload_str = body.decode()

    # Verify signature
    if not verify_stripe_signature(body, signature, webhook_secret):
        raise HTTPException(
            status_code=400,
            detail="Invalid signature",
        )

    # Parse event
    event = json.loads(payload_str)
    event_type = event.get("type")
    event_id = event.get("id")

    # In production: check if event_id already processed (idempotency)
    # Insert into stripe_events table with unique constraint

    # Handle event
    if event_type == "checkout.session.completed":
        session = event.get("data", {}).get("object", {})
        user_id = session.get("client_reference_id")

        if user_id:
            # Update user VIP tier
            result = await db.execute(
                select(User).where(User.id == int(user_id))
            )
            user = result.scalar_one_or_none()
            if user:
                # Set VIP tier (placeholder - actual tier depends on product)
                user.vip_tier = 1  # type: ignore[assignment]
                await db.commit()

    # Return 200 for successful processing
    return {"status": "ok"}
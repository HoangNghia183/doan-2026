"""Webhook API Endpoints for n8n + external channels (Facebook)."""
import asyncio
import json
import logging
import uuid
from typing import Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.core.auth import require_auth
from app.models import User
from app.models.channel_connection import ChannelConnection, ChannelType
from app.schemas.webhook import WebhookRegister, WebhookEvent
from app.services.facebook_channel_service import decrypt_app_secret, verify_x_hub_signature_256
from app.services.facebook_inbound_service import process_facebook_entry


router = APIRouter(prefix="/webhooks", tags=["Webhooks"])
logger = logging.getLogger(__name__)


# In-memory webhook storage (in production, use Redis or database)
webhooks: Dict[str, Dict] = {}


@router.post("/n8n", status_code=status.HTTP_201_CREATED)
async def register_webhook(
    data: WebhookRegister,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Register n8n webhook"""
    webhook_id = str(uuid.uuid4())
    
    webhooks[webhook_id] = {
        "id": webhook_id,
        "organization_id": str(current_user.organization_id),
        "url": data.url,
        "events": data.events,
        "secret": data.secret,
        "active": True,
    }
    
    return {
        "webhook_id": webhook_id,
        "message": "Webhook registered successfully",
    }


@router.delete("/n8n")
async def delete_webhook(
    data: WebhookRegister,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Delete n8n webhook"""
    # Find and delete webhook by URL
    webhook_id = None
    for wid, webhook in webhooks.items():
        if webhook["url"] == data.url and webhook["organization_id"] == str(current_user.organization_id):
            webhook_id = wid
            break
    
    if webhook_id:
        del webhooks[webhook_id]
        return {"message": "Webhook deleted successfully"}
    
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Webhook not found",
    )


@router.get("/n8n")
async def list_webhooks(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """List all webhooks for organization"""
    org_webhooks = [
        webhook for webhook in webhooks.values()
        if webhook["organization_id"] == str(current_user.organization_id)
    ]
    return org_webhooks


async def trigger_webhooks(organization_id: uuid.UUID, event: WebhookEvent):
    """
    Trigger webhooks for an event
    
    This should be called from wherever events occur (e.g., chatbot_service, conversation_service)
    """
    import httpx
    
    org_id_str = str(organization_id)
    
    # Find matching webhooks
    matching_webhooks = [
        webhook for webhook in webhooks.values()
        if webhook["organization_id"] == org_id_str
        and webhook["active"]
        and event.event in webhook["events"]
    ]
    
    # Send webhook requests asynchronously
    async def send_webhook(webhook: Dict):
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                headers = {}
                if webhook.get("secret"):
                    headers["X-Webhook-Secret"] = webhook["secret"]
                
                await client.post(
                    webhook["url"],
                    json=event.dict(),
                    headers=headers,
                )
        except Exception as e:
            print(f"Webhook delivery failed for {webhook['url']}: {str(e)}")
    
    # Send all webhooks concurrently
    if matching_webhooks:
        await asyncio.gather(*[send_webhook(wh) for wh in matching_webhooks], return_exceptions=True)


# --------------------------------------------------------------------------- #
# Facebook Messenger (Fanpage) webhook
# --------------------------------------------------------------------------- #

@router.get("/facebook")
async def facebook_verify(
    request: Request,
    hub_mode: Optional[str] = None,
    hub_verify_token: Optional[str] = None,
    hub_challenge: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """
    Facebook webhook verification endpoint.

    Facebook sends query params:
    - hub.mode
    - hub.verify_token
    - hub.challenge
    """
    # Facebook uses exact query keys with dots; FastAPI won't map them by default
    qp = request.query_params
    mode = hub_mode or qp.get("hub.mode")
    verify_token = hub_verify_token or qp.get("hub.verify_token")
    challenge = hub_challenge or qp.get("hub.challenge")

    if mode != "subscribe" or not verify_token or not challenge:
        raise HTTPException(status_code=400, detail="Invalid verification request")

    # Phase 1: verify_token must match the configured channel connection
    result = await db.execute(
        select(ChannelConnection).where(
            ChannelConnection.channel == ChannelType.FACEBOOK,
            ChannelConnection.verify_token == verify_token,
        )
    )
    conn = result.scalar_one_or_none()
    if conn is None:
        raise HTTPException(status_code=403, detail="Invalid verify token")

    return int(challenge)


@router.post("/facebook")
async def facebook_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Receive Facebook Messenger webhook events (messages, delivery, read).

    Verifies ``X-Hub-Signature-256`` when ``app_secret_encrypted`` is set on the
    matching ``ChannelConnection``.
    """
    raw_body = await request.body()
    sig = request.headers.get("X-Hub-Signature-256")
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    entries = payload.get("entry") or []
    if not entries:
        return {"received": True}

    first_page = entries[0].get("id")
    if not first_page:
        raise HTTPException(status_code=400, detail="Missing page_id")

    result = await db.execute(
        select(ChannelConnection).where(
            ChannelConnection.channel == ChannelType.FACEBOOK,
            ChannelConnection.channel_external_id == str(first_page),
        )
    )
    first_conn = result.scalar_one_or_none()
    if first_conn is None:
        raise HTTPException(status_code=404, detail="Facebook page not connected")

    secret = decrypt_app_secret(first_conn)
    if secret:
        if not verify_x_hub_signature_256(raw_body, sig, secret):
            raise HTTPException(status_code=403, detail="Invalid X-Hub-Signature-256")
    elif sig:
        raise HTTPException(
            status_code=403,
            detail="App secret not configured — set via PUT /api/v1/channel-connections/facebook",
        )

    for entry in entries:
        page_id = entry.get("id")
        if not page_id:
            continue
        r2 = await db.execute(
            select(ChannelConnection).where(
                ChannelConnection.channel == ChannelType.FACEBOOK,
                ChannelConnection.channel_external_id == str(page_id),
            )
        )
        conn = r2.scalar_one_or_none()
        if conn is None:
            raise HTTPException(status_code=404, detail=f"Facebook page {page_id} not connected")
        await process_facebook_entry(db, conn, entry)

    return {"received": True}

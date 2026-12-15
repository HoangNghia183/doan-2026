"""Per-organization channel credentials (Facebook Fanpage)."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_tenant_admin
from app.core.org_context import get_current_org
from app.core.security import api_key_encryption
from app.db.database import get_db
from app.models import Organization
from app.models.channel_connection import (
    ChannelConnection,
    ChannelConnectionStatus,
    ChannelType,
)
from app.schemas.channel_connection import ChannelConnectionPublic, ChannelConnectionUpsert

router = APIRouter(prefix="/channel-connections", tags=["Channel connections"])


def _channel_from_path(name: str) -> ChannelType:
    n = name.lower().strip()
    if n == "facebook":
        return ChannelType.FACEBOOK
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="channel must be facebook",
    )


def _status_from_str(s: Optional[str]) -> ChannelConnectionStatus:
    if not s:
        return ChannelConnectionStatus.CONNECTED
    u = s.upper()
    if u == "CONNECTED":
        return ChannelConnectionStatus.CONNECTED
    if u == "DISCONNECTED":
        return ChannelConnectionStatus.DISCONNECTED
    if u == "ERROR":
        return ChannelConnectionStatus.ERROR
    raise HTTPException(status_code=400, detail="status must be connected, disconnected, or error")


@router.get("", response_model=list[ChannelConnectionPublic], dependencies=[Depends(require_tenant_admin)])
async def list_channel_connections(
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    r = await db.execute(
        select(ChannelConnection).where(
            ChannelConnection.organization_id == org.id
        )
    )
    rows = list(r.scalars().all())
    return [_to_public(c) for c in rows]


@router.get("/{channel}", response_model=ChannelConnectionPublic, dependencies=[Depends(require_tenant_admin)])
async def get_channel_connection(
    channel: str,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    ct = _channel_from_path(channel)
    r = await db.execute(
        select(ChannelConnection).where(
            ChannelConnection.organization_id == org.id,
            ChannelConnection.channel == ct,
        )
    )
    conn = r.scalar_one_or_none()
    if not conn:
        raise HTTPException(status_code=404, detail="Channel connection not found")
    return _to_public(conn)


@router.put("/{channel}", response_model=ChannelConnectionPublic, dependencies=[Depends(require_tenant_admin)])
async def upsert_channel_connection(
    channel: str,
    body: ChannelConnectionUpsert,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
):
    ct = _channel_from_path(channel)
    r = await db.execute(
        select(ChannelConnection).where(
            ChannelConnection.organization_id == org.id,
            ChannelConnection.channel == ct,
        )
    )
    conn = r.scalar_one_or_none()
    if not conn:
        conn = ChannelConnection(
            organization_id=org.id,
            channel=ct,
        )
        db.add(conn)

    conn.channel_external_id = body.channel_external_id.strip()
    if body.verify_token is not None:
        conn.verify_token = body.verify_token.strip() or None
    if body.channel_app_id is not None:
        v = body.channel_app_id.strip()
        conn.channel_app_id = v or None
    if body.access_token is not None and body.access_token.strip():
        conn.access_token_encrypted = api_key_encryption.encrypt(body.access_token.strip())
    if body.app_secret is not None and body.app_secret.strip():
        conn.app_secret_encrypted = api_key_encryption.encrypt(body.app_secret.strip())
    if body.status is not None:
        conn.status = _status_from_str(body.status)
    else:
        conn.status = ChannelConnectionStatus.CONNECTED
    conn.last_error = None

    await db.commit()
    await db.refresh(conn)
    return _to_public(conn)


def _to_public(conn: ChannelConnection) -> ChannelConnectionPublic:
    return ChannelConnectionPublic(
        id=str(conn.id),
        organization_id=str(conn.organization_id),
        channel=conn.channel.value if hasattr(conn.channel, "value") else str(conn.channel),
        channel_external_id=conn.channel_external_id,
        channel_app_id=conn.channel_app_id,
        verify_token_set=bool(conn.verify_token),
        access_token_set=bool(conn.access_token_encrypted),
        app_secret_set=bool(conn.app_secret_encrypted),
        status=conn.status.value if hasattr(conn.status, "value") else str(conn.status),
        last_error=conn.last_error,
    )

"""
Global Config API Endpoints (Admin only)
=============================================
Author: Agent
Create date: 08/03/2026
Description: Manage system-level GlobalConfig defaults.
             Only users with role=ADMIN can write or read.
Code example:
  GET  /api/v1/admin/global-config
  PUT  /api/v1/admin/global-config/{key}
  GET  /api/v1/admin/global-config/resolve/{key}?org_id=...
=============================================
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Any, Optional
import uuid

from app.db.database import get_db
from app.core.auth import require_admin
from app.models import User, Organization
from app.models.global_config import GlobalConfig
from app.services.config_service import (
    ConfigService,
    HARDCODE_DEFAULTS,
    GLOBAL_CONFIG_ALLOWLIST,
    GLOBAL_CONFIG_DEPRECATED,
)

router = APIRouter()


# ─────────────────────────────────────────────────────────────────────────────
# Schemas
# ─────────────────────────────────────────────────────────────────────────────

class GlobalConfigEntry(BaseModel):
    key: str
    value: Any
    description: Optional[str] = None
    updated_by: Optional[str] = None
    updated_at: Optional[str] = None
    is_hardcode_default: bool = False

    class Config:
        from_attributes = True


class GlobalConfigUpdateRequest(BaseModel):
    value: Any
    description: Optional[str] = None


class ResolvedSettingResponse(BaseModel):
    key: str
    effective_value: Any
    source: str  # "org", "global", or "hardcode"


# ─────────────────────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.get(
    "",
    response_model=list[GlobalConfigEntry],
    summary="List all GlobalConfig entries (admin)",
)
async def list_global_config(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Return GlobalConfig entries for non-API keys only (allowlist)."""
    result = await db.execute(select(GlobalConfig).order_by(GlobalConfig.key))
    rows = result.scalars().all()
    stored_keys = {row.key for row in rows}

    entries: list[GlobalConfigEntry] = []
    for row in rows:
        if row.key not in GLOBAL_CONFIG_ALLOWLIST:
            continue
        entries.append(
            GlobalConfigEntry(
                key=row.key,
                value=row.value,
                description=row.description,
                updated_by=str(row.updated_by) if row.updated_by else None,
                updated_at=row.updated_at.isoformat() if row.updated_at else None,
                is_hardcode_default=False,
            )
        )

    for key in GLOBAL_CONFIG_ALLOWLIST:
        if key in stored_keys:
            continue
        default_val = HARDCODE_DEFAULTS.get(key)
        if default_val is None:
            continue
        entries.append(
            GlobalConfigEntry(
                key=key,
                value=default_val,
                description="(hardcode default — not yet persisted)",
                is_hardcode_default=True,
            )
        )

    return entries


@router.put(
    "/{key}",
    response_model=GlobalConfigEntry,
    summary="Update a GlobalConfig entry (admin only)",
)
async def update_global_config(
    key: str,
    body: GlobalConfigUpdateRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Upsert a GlobalConfig key. Invalidates Redis cache. Rejects deprecated (API/LLM) keys."""
    if key in GLOBAL_CONFIG_DEPRECATED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Key này đã được thay thế bởi cấu hình API Keys theo từng tổ chức.",
        )
    if key not in GLOBAL_CONFIG_ALLOWLIST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Key không được phép chỉnh sửa qua GlobalConfig.",
        )
    row = await ConfigService.set_global(
        key=key,
        value=body.value,
        description=body.description,
        updated_by_id=current_user.id,
        db=db,
    )
    return GlobalConfigEntry(
        key=row.key,
        value=row.value,
        description=row.description,
        updated_by=str(row.updated_by) if row.updated_by else None,
        updated_at=row.updated_at.isoformat() if row.updated_at else None,
        is_hardcode_default=False,
    )


@router.delete(
    "/{key}",
    summary="Reset a GlobalConfig key to hardcode default (admin)",
)
async def reset_global_config(
    key: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete the DB override for this key, reverting to HARDCODE_DEFAULTS."""
    if key not in GLOBAL_CONFIG_ALLOWLIST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Key không thuộc allowlist.",
        )
    result = await db.execute(select(GlobalConfig).where(GlobalConfig.key == key))
    row = result.scalar_one_or_none()
    if row:
        await db.delete(row)
        await db.commit()
    default_val = HARDCODE_DEFAULTS.get(key)
    return {
        "key": key,
        "value": default_val,
        "is_hardcode_default": True,
        "message": "Đã đặt lại về giá trị mặc định.",
    }


@router.get(
    "/resolve/{key}",
    response_model=ResolvedSettingResponse,
    summary="Resolve effective setting for an org (admin)",
)
async def resolve_setting(
    key: str,
    org_id: Optional[str] = Query(None, description="Organization UUID to resolve against"),
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Return the effective value of *key* for the given org, with source info."""
    org: Optional[Organization] = None
    if org_id:
        result = await db.execute(select(Organization).where(Organization.id == uuid.UUID(org_id)))
        org = result.scalar_one_or_none()
        if org is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy tổ chức")

    # Determine source
    source = "hardcode"
    effective_value = HARDCODE_DEFAULTS.get(key)

    if org is None:
        org_settings = {}
    else:
        org_settings = org.settings or {}

    if key in org_settings and org_settings[key] is not None:
        effective_value = org_settings[key]
        source = "org"
    else:
        # Check GlobalConfig
        result = await db.execute(select(GlobalConfig).where(GlobalConfig.key == key))
        row = result.scalar_one_or_none()
        if row is not None:
            effective_value = row.value
            source = "global"

    return ResolvedSettingResponse(key=key, effective_value=effective_value, source=source)

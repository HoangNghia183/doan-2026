"""Tax Calendar API - CRUD cho TaxEvent + reminder scheduling

Endpoints:
  GET    /admin/tax-calendar          — list events (optionally filter upcoming N days)
  POST   /admin/tax-calendar          — create event
  PATCH  /admin/tax-calendar/{id}     — update event
  DELETE /admin/tax-calendar/{id}     — delete event
  POST   /admin/tax-calendar/{id}/complete — mark as completed
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_auth
from app.core.org_context import get_current_org_id
from app.db.database import get_db
from app.models import User
from app.models.user import TENANT_ADMIN_ROLES
from app.models.tax_event import TaxEvent
from app.services.tax_calendar_dates import tax_calendar_today

router = APIRouter(prefix="/admin/tax-calendar", tags=["Tax Calendar"])


# ─────────────────────────────────────────────────────────────────────────────
# Schemas
# ─────────────────────────────────────────────────────────────────────────────


class TaxEventCreate(BaseModel):
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    due_date: date
    is_recurring: bool = False
    recurrence_rule: Optional[str] = None
    category: Optional[str] = None


class TaxEventUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    due_date: Optional[date] = None
    is_recurring: Optional[bool] = None
    recurrence_rule: Optional[str] = None
    is_completed: Optional[bool] = None
    category: Optional[str] = None


class TaxEventOut(BaseModel):
    id: str
    title: str
    description: Optional[str]
    due_date: str
    is_recurring: bool
    recurrence_rule: Optional[str]
    is_completed: bool
    category: Optional[str]
    days_until: int
    created_at: str

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────


def _require_admin(user: User) -> None:
    if user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Cần quyền quản trị viên")


def _serialize(event: TaxEvent) -> Dict[str, Any]:
    today = tax_calendar_today()
    days_until = (event.due_date - today).days if event.due_date else 0
    return {
        "id": str(event.id),
        "title": event.title,
        "description": event.description,
        "due_date": event.due_date.isoformat() if event.due_date else None,
        "is_recurring": event.is_recurring,
        "recurrence_rule": event.recurrence_rule,
        "is_completed": event.is_completed,
        "category": event.category,
        "days_until": days_until,
        "created_at": event.created_at.isoformat() if event.created_at else None,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────────────────────


@router.get("", summary="List tax calendar events")
async def list_tax_events(
    upcoming_days: Optional[int] = Query(None, ge=0, description="Filter events due within N days"),
    include_completed: bool = Query(False),
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    """Return tax events for this organization."""
    _require_admin(current_user)

    query = select(TaxEvent).where(TaxEvent.organization_id == org_id)

    if not include_completed:
        query = query.where(TaxEvent.is_completed == False)

    if upcoming_days is not None:
        today = tax_calendar_today()
        query = query.where(TaxEvent.due_date.between(today, today + timedelta(days=upcoming_days)))

    query = query.order_by(TaxEvent.due_date.asc())

    result = await db.execute(query)
    events = result.scalars().all()

    return {
        "events": [_serialize(e) for e in events],
        "total": len(events),
    }


@router.post("", summary="Create tax calendar event")
async def create_tax_event(
    body: TaxEventCreate,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    _require_admin(current_user)
    event = TaxEvent(
        organization_id=org_id,
        title=body.title,
        description=body.description,
        due_date=body.due_date,
        is_recurring=body.is_recurring,
        recurrence_rule=body.recurrence_rule,
        category=body.category,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return {"success": True, "event": _serialize(event)}


@router.patch("/{event_id}", summary="Update tax calendar event")
async def update_tax_event(
    event_id: UUID,
    body: TaxEventUpdate,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    _require_admin(current_user)
    result = await db.execute(
        select(TaxEvent).where(
            TaxEvent.id == event_id,
            TaxEvent.organization_id == org_id,
        )
    )
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện thuế")

    for field_name, value in body.model_dump(exclude_unset=True).items():
        setattr(event, field_name, value)

    await db.commit()
    await db.refresh(event)
    return {"success": True, "event": _serialize(event)}


@router.delete("/{event_id}", summary="Delete tax calendar event")
async def delete_tax_event(
    event_id: UUID,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    _require_admin(current_user)
    result = await db.execute(
        select(TaxEvent).where(
            TaxEvent.id == event_id,
            TaxEvent.organization_id == org_id,
        )
    )
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện thuế")

    await db.delete(event)
    await db.commit()
    return {"success": True}


@router.post("/{event_id}/complete", summary="Mark tax event as completed")
async def complete_tax_event(
    event_id: UUID,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
) -> Dict[str, Any]:
    _require_admin(current_user)
    result = await db.execute(
        select(TaxEvent).where(
            TaxEvent.id == event_id,
            TaxEvent.organization_id == org_id,
        )
    )
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện thuế")

    event.is_completed = True
    await db.commit()
    return {"success": True, "event": _serialize(event)}

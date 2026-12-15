"""Leave Request API — staff submits leave, admin reviews"""
from datetime import date, datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import require_tenant_admin, require_auth
from app.db.database import get_db
from app.models import User
from app.models.leave_request import LeaveRequest, LeaveStatus, LeaveType

router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────────────────


class LeaveRequestCreate(BaseModel):
    leave_type: str
    start_date: date
    end_date: date
    reason: Optional[str] = None

    @field_validator("leave_type")
    @classmethod
    def validate_leave_type(cls, v: str) -> str:
        valid = {t.value for t in LeaveType}
        if v not in valid:
            raise ValueError(f"leave_type must be one of: {valid}")
        return v

    @field_validator("end_date")
    @classmethod
    def end_after_start(cls, v: date, info) -> date:
        start = info.data.get("start_date")
        if start and v < start:
            raise ValueError("end_date must be >= start_date")
        return v


class LeaveReviewRequest(BaseModel):
    action: str  # "approve" | "reject"
    review_note: Optional[str] = None

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        if v not in ("approve", "reject"):
            raise ValueError("action must be 'approve' or 'reject'")
        return v


def _serialize(lr: LeaveRequest) -> dict:
    return {
        "id": str(lr.id),
        "user_id": str(lr.user_id),
        "user_name": lr.user.full_name if lr.user else None,
        "org_id": str(lr.org_id),
        "leave_type": lr.leave_type,
        "start_date": lr.start_date.isoformat(),
        "end_date": lr.end_date.isoformat(),
        "reason": lr.reason,
        "status": lr.status,
        "reviewed_by": str(lr.reviewed_by) if lr.reviewed_by else None,
        "reviewed_at": lr.reviewed_at.isoformat() if lr.reviewed_at else None,
        "review_note": lr.review_note,
        "created_at": lr.created_at.isoformat(),
    }


# ── Staff endpoints ──────────────────────────────────────────────────────────


@router.post("/staff/leave-requests", status_code=status.HTTP_201_CREATED)
async def create_leave_request(
    body: LeaveRequestCreate,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """Staff: submit a new leave request."""
    lr = LeaveRequest(
        user_id=current_user.id,
        org_id=current_user.organization_id,
        leave_type=body.leave_type,
        start_date=body.start_date,
        end_date=body.end_date,
        reason=body.reason,
        status=LeaveStatus.PENDING.value,
    )
    db.add(lr)
    await db.commit()
    await db.refresh(lr)
    # reload with user relationship
    result = await db.execute(
        select(LeaveRequest)
        .where(LeaveRequest.id == lr.id)
        .options(selectinload(LeaveRequest.user))
    )
    lr = result.scalar_one()
    return _serialize(lr)


@router.get("/staff/leave-requests")
async def get_my_leave_requests(
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """Staff: list my own leave requests."""
    result = await db.execute(
        select(LeaveRequest)
        .where(LeaveRequest.user_id == current_user.id)
        .options(selectinload(LeaveRequest.user))
        .order_by(LeaveRequest.created_at.desc())
    )
    items = result.scalars().all()
    return [_serialize(lr) for lr in items]


@router.delete("/staff/leave-requests/{leave_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_leave_request(
    leave_id: UUID,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """Staff: cancel a pending leave request."""
    result = await db.execute(
        select(LeaveRequest).where(
            LeaveRequest.id == leave_id,
            LeaveRequest.user_id == current_user.id,
        )
    )
    lr = result.scalar_one_or_none()
    if not lr:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn nghỉ phép")
    if lr.status != LeaveStatus.PENDING.value:
        raise HTTPException(
            status_code=400,
            detail="Only pending requests can be cancelled",
        )
    lr.status = LeaveStatus.CANCELLED.value
    await db.commit()


# ── Admin endpoints ──────────────────────────────────────────────────────────


@router.get("/admin/leave-requests")
async def admin_list_leave_requests(
    status_filter: Optional[str] = None,
    current_user: User = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: list all leave requests for this org."""
    q = (
        select(LeaveRequest)
        .where(LeaveRequest.org_id == current_user.organization_id)
        .options(selectinload(LeaveRequest.user))
        .order_by(LeaveRequest.created_at.desc())
    )
    if status_filter:
        q = q.where(LeaveRequest.status == status_filter)
    result = await db.execute(q)
    items = result.scalars().all()
    return [_serialize(lr) for lr in items]


@router.patch("/admin/leave-requests/{leave_id}")
async def review_leave_request(
    leave_id: UUID,
    body: LeaveReviewRequest,
    current_user: User = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: approve or reject a leave request."""
    result = await db.execute(
        select(LeaveRequest)
        .where(
            LeaveRequest.id == leave_id,
            LeaveRequest.org_id == current_user.organization_id,
        )
        .options(selectinload(LeaveRequest.user))
    )
    lr = result.scalar_one_or_none()
    if not lr:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn nghỉ phép")
    if lr.status != LeaveStatus.PENDING.value:
        raise HTTPException(
            status_code=400,
            detail="Only pending requests can be reviewed",
        )

    lr.status = (
        LeaveStatus.APPROVED.value if body.action == "approve" else LeaveStatus.REJECTED.value
    )
    lr.reviewed_by = current_user.id
    lr.reviewed_at = datetime.utcnow()
    lr.review_note = body.review_note
    await db.commit()
    await db.refresh(lr)

    result2 = await db.execute(
        select(LeaveRequest)
        .where(LeaveRequest.id == lr.id)
        .options(selectinload(LeaveRequest.user))
    )
    lr = result2.scalar_one()
    return _serialize(lr)

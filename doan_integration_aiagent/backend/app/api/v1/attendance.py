"""Attendance API — check-in / check-out tracking for staff"""
from datetime import datetime, date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import require_tenant_admin, require_auth
from app.db.database import get_db
from app.models import User
from app.models.attendance_log import AttendanceLog, AttendanceMethod
from app.models.work_shift import WorkShift

router = APIRouter()


# ── Helpers ──────────────────────────────────────────────────────────────────


def _serialize(log: AttendanceLog) -> dict:
    return {
        "id": str(log.id),
        "user_id": str(log.user_id),
        "user_name": log.user.full_name if log.user else None,
        "org_id": str(log.org_id),
        "shift_id": str(log.shift_id) if log.shift_id else None,
        "shift_name": log.shift.name if log.shift else None,
        "check_in_at": log.check_in_at.isoformat(),
        "check_out_at": log.check_out_at.isoformat() if log.check_out_at else None,
        "ip_address": log.ip_address,
        "method": log.method,
        "note": log.note,
        "created_at": log.created_at.isoformat(),
    }


async def _find_active_shift(db: AsyncSession, org_id: UUID, now: datetime) -> Optional[UUID]:
    """Find a shift currently active for the given org at this time."""
    from zoneinfo import ZoneInfo
    tz = ZoneInfo("Asia/Ho_Chi_Minh")
    local_now = now.astimezone(tz)
    current_time = local_now.time()
    # Python weekday: 0=Mon..6=Sun → our encoding: 0=Sun,1=Mon..6=Sat
    python_wd = local_now.weekday()
    our_dow = (python_wd + 1) % 7

    result = await db.execute(
        select(WorkShift).where(
            WorkShift.organization_id == org_id,
            WorkShift.is_active == True,
            WorkShift.day_of_week == our_dow,
            WorkShift.start_time <= current_time,
            WorkShift.end_time >= current_time,
        )
    )
    shift = result.scalars().first()
    return shift.id if shift else None


# ── Staff endpoints ──────────────────────────────────────────────────────────


class CheckInRequest(BaseModel):
    note: Optional[str] = None


class CheckOutRequest(BaseModel):
    note: Optional[str] = None


@router.post("/staff/attendance/check-in", status_code=status.HTTP_201_CREATED)
async def check_in(
    body: CheckInRequest,
    request: Request,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """Staff: record a check-in. Fails if already checked in without checking out."""
    now = datetime.utcnow().replace(tzinfo=__import__("zoneinfo").ZoneInfo("UTC"))

    # Check for open record (checked in but not out yet)
    result = await db.execute(
        select(AttendanceLog).where(
            AttendanceLog.user_id == current_user.id,
            AttendanceLog.check_out_at == None,
        )
    )
    open_log = result.scalars().first()
    if open_log:
        raise HTTPException(
            status_code=400,
            detail="Already checked in. Please check out first.",
        )

    # Auto-detect active shift
    shift_id = await _find_active_shift(db, current_user.organization_id, now)

    ip = request.headers.get("X-Forwarded-For", request.client.host if request.client else None)

    log = AttendanceLog(
        user_id=current_user.id,
        org_id=current_user.organization_id,
        shift_id=shift_id,
        check_in_at=now,
        ip_address=ip,
        method=AttendanceMethod.MANUAL.value,
        note=body.note,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)

    result2 = await db.execute(
        select(AttendanceLog)
        .where(AttendanceLog.id == log.id)
        .options(selectinload(AttendanceLog.user), selectinload(AttendanceLog.shift))
    )
    return _serialize(result2.scalar_one())


@router.post("/staff/attendance/check-out")
async def check_out(
    body: CheckOutRequest,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """Staff: record a check-out for the most recent open check-in."""
    result = await db.execute(
        select(AttendanceLog)
        .where(
            AttendanceLog.user_id == current_user.id,
            AttendanceLog.check_out_at == None,
        )
        .options(selectinload(AttendanceLog.user), selectinload(AttendanceLog.shift))
        .order_by(AttendanceLog.check_in_at.desc())
    )
    log = result.scalars().first()
    if not log:
        raise HTTPException(status_code=400, detail="Không tìm thấy lần chấm công đang hoạt động.")

    log.check_out_at = datetime.utcnow().replace(
        tzinfo=__import__("zoneinfo").ZoneInfo("UTC")
    )
    if body.note:
        log.note = body.note
    await db.commit()
    await db.refresh(log)
    result2 = await db.execute(
        select(AttendanceLog)
        .where(AttendanceLog.id == log.id)
        .options(selectinload(AttendanceLog.user), selectinload(AttendanceLog.shift))
    )
    return _serialize(result2.scalar_one())


@router.get("/staff/attendance")
async def get_my_attendance(
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """Staff: view my attendance history."""
    q = (
        select(AttendanceLog)
        .where(AttendanceLog.user_id == current_user.id)
        .options(selectinload(AttendanceLog.user), selectinload(AttendanceLog.shift))
        .order_by(AttendanceLog.check_in_at.desc())
    )
    if from_date:
        q = q.where(AttendanceLog.check_in_at >= datetime.combine(from_date, datetime.min.time()))
    if to_date:
        q = q.where(AttendanceLog.check_in_at <= datetime.combine(to_date, datetime.max.time()))
    result = await db.execute(q)
    logs = result.scalars().all()
    return [_serialize(log) for log in logs]


@router.get("/staff/attendance/status")
async def get_attendance_status(
    current_user: User = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """Staff: check current check-in status (are they currently checked in?)."""
    result = await db.execute(
        select(AttendanceLog)
        .where(
            AttendanceLog.user_id == current_user.id,
            AttendanceLog.check_out_at == None,
        )
        .options(selectinload(AttendanceLog.shift))
        .order_by(AttendanceLog.check_in_at.desc())
    )
    log = result.scalars().first()
    if log:
        return {
            "is_checked_in": True,
            "check_in_at": log.check_in_at.isoformat(),
            "shift_name": log.shift.name if log.shift else None,
            "log_id": str(log.id),
        }
    return {"is_checked_in": False}


# ── Admin endpoints ──────────────────────────────────────────────────────────


@router.get("/admin/attendance")
async def admin_get_attendance(
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    user_id: Optional[UUID] = None,
    current_user: User = Depends(require_tenant_admin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: view attendance report for the whole org."""
    q = (
        select(AttendanceLog)
        .where(AttendanceLog.org_id == current_user.organization_id)
        .options(selectinload(AttendanceLog.user), selectinload(AttendanceLog.shift))
        .order_by(AttendanceLog.check_in_at.desc())
    )
    if user_id:
        q = q.where(AttendanceLog.user_id == user_id)
    if from_date:
        q = q.where(AttendanceLog.check_in_at >= datetime.combine(from_date, datetime.min.time()))
    if to_date:
        q = q.where(AttendanceLog.check_in_at <= datetime.combine(to_date, datetime.max.time()))
    result = await db.execute(q)
    logs = result.scalars().all()
    return [_serialize(log) for log in logs]

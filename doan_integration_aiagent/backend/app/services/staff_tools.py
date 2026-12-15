"""Staff Tool Layer - Functions callable by the staff assistant agent

Each tool accepts a db session + user_id (and organization_id where needed)
and returns structured data (plain dicts) that the LLM can reason over.

Tool registry (for agent dispatch):
  - get_my_conversation_support_stats: counts of assigned conversations + staff messages
  - get_my_schedule           : list my registered shifts for a given week
  - get_deadline_status       : check registration deadline status
  - list_my_swap_requests     : list pending/recent swap requests for me
  - suggest_shift_registration: suggest available shifts to register for
  - get_my_leave_requests     : list my leave requests and their status
  - get_my_attendance         : list my recent attendance logs
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import func, select

from app.models.conversation import Conversation, ConversationStatus
from app.models.leave_request import LeaveRequest
from app.models.attendance_log import AttendanceLog
from app.services.staff_service import (
    DeadlineService,
    ShiftSwapService,
    StaffScheduleService,
    WorkShiftService,
    get_next_monday,
    get_current_monday,
)

logger = logging.getLogger(__name__)

# Day name mapping (our encoding: 0=Sun, 1=Mon, ..., 6=Sat)
_DAY_NAMES = {
    0: "Chủ nhật",
    1: "Thứ hai",
    2: "Thứ ba",
    3: "Thứ tư",
    4: "Thứ năm",
    5: "Thứ sáu",
    6: "Thứ bảy",
}


# ─────────────────────────────────────────────────────────────────────────────
# Serialisation helpers
# ─────────────────────────────────────────────────────────────────────────────

def _schedule_to_dict(s: Any) -> Dict[str, Any]:
    return {
        "id": str(s.id),
        "shift_name": s.work_shift.name if s.work_shift else None,
        "day_of_week": s.day_of_week,
        "day_name": _DAY_NAMES.get(s.day_of_week, ""),
        "start_time": s.start_time.strftime("%H:%M") if s.start_time else None,
        "end_time": s.end_time.strftime("%H:%M") if s.end_time else None,
        "status": s.status,
        "week_start_date": s.week_start_date.isoformat() if s.week_start_date else None,
        "auto_assigned": s.auto_assigned,
    }


def _swap_to_dict(sw: Any) -> Dict[str, Any]:
    return {
        "id": str(sw.id),
        "status": sw.status,
        "week_start_date": sw.week_start_date.isoformat() if sw.week_start_date else None,
        "requester_id": str(sw.requester_id),
        "target_user_id": str(sw.target_user_id) if sw.target_user_id else None,
        "my_shift": _schedule_to_dict(sw.requester_schedule) if sw.requester_schedule else None,
        "target_shift": _schedule_to_dict(sw.target_schedule) if sw.target_schedule else None,
    }


def _shift_to_dict(sh: Any) -> Dict[str, Any]:
    return {
        "id": str(sh.id),
        "name": sh.name,
        "day_of_week": sh.day_of_week,
        "day_name": _DAY_NAMES.get(sh.day_of_week, ""),
        "start_time": sh.start_time.strftime("%H:%M") if sh.start_time else None,
        "end_time": sh.end_time.strftime("%H:%M") if sh.end_time else None,
        "max_staff": sh.max_staff,
        "registered_count": len([r for r in sh.registrations if r.status in ("pending", "approved")]),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Tools
# ─────────────────────────────────────────────────────────────────────────────

async def get_my_schedule(
    db: AsyncSession,
    user_id: UUID,
    organization_id: UUID,
    week: str = "current",
) -> Dict[str, Any]:
    """
    Return all registered shifts for the current or next week.

    Args:
        week: "current" (default) or "next"

    Returns:
        {"schedules": [...], "total": N, "week_start": "YYYY-MM-DD"}
    """
    today = date.today()
    if week == "next":
        week_start = get_next_monday(today)
    else:
        week_start = get_current_monday(today)

    all_schedules = await StaffScheduleService.get_registrations_by_user(db, user_id)
    schedules = [s for s in all_schedules if s.week_start_date == week_start]
    return {
        "schedules": [_schedule_to_dict(s) for s in schedules],
        "total": len(schedules),
        "week_start": week_start.isoformat(),
        "week_label": "tuần này" if week == "current" else "tuần sau",
    }


async def get_deadline_status(
    db: AsyncSession,
    organization_id: UUID,
) -> Dict[str, Any]:
    """
    Check the registration deadline status for the organization.

    Returns:
        {"is_open": bool, "days_until_deadline": int, "notification": str, ...}
    """
    shifts = await WorkShiftService.get_shifts_by_org(db, organization_id, is_active=True)
    status = DeadlineService.get_deadline_status(shifts)
    return status


async def list_my_swap_requests(
    db: AsyncSession,
    user_id: UUID,
    organization_id: UUID,
) -> Dict[str, Any]:
    """
    List all pending and recent swap requests involving this user.

    Returns:
        {"pending": [...], "history": [...], "total_pending": N}
    """
    all_swaps = await ShiftSwapService.get_swaps_for_user(db, user_id)
    pending = [sw for sw in all_swaps if sw.status == "pending"]
    history = [sw for sw in all_swaps if sw.status != "pending"]
    return {
        "pending": [_swap_to_dict(sw) for sw in pending],
        "history": [_swap_to_dict(sw) for sw in history[:10]],
        "total_pending": len(pending),
    }


async def suggest_shift_registration(
    db: AsyncSession,
    user_id: UUID,
    organization_id: UUID,
) -> Dict[str, Any]:
    """
    Suggest available shifts for the user to register for next week.
    Shows shifts with remaining slots, not yet registered by this user.

    Returns:
        {"suggestions": [...], "deadline_info": {...}, "registration_open": bool}
    """
    shifts = await WorkShiftService.get_shifts_by_org(db, organization_id, is_active=True)
    deadline_info = DeadlineService.get_deadline_status(shifts)

    today = date.today()
    next_week = get_next_monday(today)

    # Get user's existing registrations for next week
    all_user_regs = await StaffScheduleService.get_registrations_by_user(db, user_id)
    user_regs = [r for r in all_user_regs if r.week_start_date == next_week]
    registered_shift_ids = {
        r.work_shift_id
        for r in user_regs
        if r.status in ("pending", "approved")
    }

    suggestions = []
    for shift in shifts:
        if shift.id in registered_shift_ids:
            continue
        registered_count = len([
            r for r in shift.registrations
            if r.status in ("pending", "approved")
            and r.week_start_date == next_week
        ])
        remaining = shift.max_staff - registered_count
        if remaining > 0:
            d = _shift_to_dict(shift)
            d["remaining_slots"] = remaining
            d["next_week_start"] = next_week.isoformat()
            suggestions.append(d)

    return {
        "suggestions": suggestions,
        "deadline_info": deadline_info,
        "registration_open": deadline_info.get("is_open", True),
        "next_week_start": next_week.isoformat(),
    }


async def get_my_leave_requests(
    db: AsyncSession,
    user_id: UUID,
    organization_id: UUID,
) -> Dict[str, Any]:
    """
    Return all leave requests submitted by this user, grouped by status.

    Returns:
        {"pending": [...], "approved": [...], "rejected": [...], "total": N}
    """
    result = await db.execute(
        select(LeaveRequest)
        .where(LeaveRequest.user_id == user_id)
        .order_by(LeaveRequest.created_at.desc())
    )
    items = result.scalars().all()

    def _fmt(lr: Any) -> Dict[str, Any]:
        return {
            "id": str(lr.id),
            "leave_type": lr.leave_type,
            "start_date": lr.start_date.isoformat(),
            "end_date": lr.end_date.isoformat(),
            "reason": lr.reason,
            "status": lr.status,
            "review_note": lr.review_note,
            "created_at": lr.created_at.isoformat(),
        }

    pending = [_fmt(lr) for lr in items if lr.status == "pending"]
    approved = [_fmt(lr) for lr in items if lr.status == "approved"]
    rejected = [_fmt(lr) for lr in items if lr.status == "rejected"]

    return {
        "pending": pending,
        "approved": approved,
        "rejected": rejected,
        "total": len(items),
    }


async def get_my_conversation_support_stats(
    db: AsyncSession,
    user_id: UUID,
    organization_id: UUID,
) -> Dict[str, Any]:
    """
    Aggregate conversations assigned to this staff user in the organization.

    Returns counts by status and total staff messages sent (denormalized field).
    """
    status_result = await db.execute(
        select(Conversation.status, func.count(Conversation.id))
        .where(
            Conversation.organization_id == organization_id,
            Conversation.assigned_staff_id == user_id,
        )
        .group_by(Conversation.status)
    )
    rows = status_result.all()
    by_status: Dict[str, int] = {}
    for st, cnt in rows:
        key = st.value if isinstance(st, ConversationStatus) else str(st)
        by_status[key] = int(cnt)

    total_assigned = sum(by_status.values())

    msg_sum = await db.execute(
        select(func.coalesce(func.sum(Conversation.staff_messages_count), 0))
        .where(
            Conversation.organization_id == organization_id,
            Conversation.assigned_staff_id == user_id,
        )
    )
    total_staff_messages = int(msg_sum.scalar() or 0)

    return {
        "total_conversations_assigned": total_assigned,
        "by_status": by_status,
        "total_staff_messages_sent": total_staff_messages,
        "status_labels_vi": {
            ConversationStatus.AI_HANDLING.value: "AI đang xử lý (đã gán bạn)",
            ConversationStatus.STAFF_HANDLING.value: "Bạn đang hỗ trợ",
            ConversationStatus.RESOLVED.value: "Đã hoàn tất",
            ConversationStatus.CLOSED.value: "Đã đóng",
        },
    }


async def get_my_attendance(
    db: AsyncSession,
    user_id: UUID,
    organization_id: UUID,
    limit: int = 10,
) -> Dict[str, Any]:
    """
    Return recent attendance logs for the user.

    Returns:
        {"is_checked_in": bool, "current_log": {...}|None, "history": [...]}
    """
    result = await db.execute(
        select(AttendanceLog)
        .where(AttendanceLog.user_id == user_id)
        .order_by(AttendanceLog.check_in_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()

    def _fmt(log: Any) -> Dict[str, Any]:
        return {
            "id": str(log.id),
            "check_in_at": log.check_in_at.isoformat(),
            "check_out_at": log.check_out_at.isoformat() if log.check_out_at else None,
            "shift_id": str(log.shift_id) if log.shift_id else None,
            "method": log.method,
            "note": log.note,
        }

    # Find open check-in
    open_log = next((log for log in logs if log.check_out_at is None), None)

    return {
        "is_checked_in": open_log is not None,
        "current_log": _fmt(open_log) if open_log else None,
        "history": [_fmt(log) for log in logs],
    }


# ─────────────────────────────────────────────────────────────────────────────
# Tool registry — for agent dispatch loop
# ─────────────────────────────────────────────────────────────────────────────

STAFF_TOOLS: Dict[str, Any] = {
    "get_my_schedule": {
        "fn": get_my_schedule,
        "description": (
            "Get the current user's registered work shifts for the current or next week. "
            "Use this when the user asks about their schedule, work hours, or shift times."
        ),
        "parameters": {
            "week": {
                "type": "string",
                "description": "Which week to query: 'current' (default) or 'next'",
                "enum": ["current", "next"],
            }
        },
        "required": [],
    },
    "get_deadline_status": {
        "fn": get_deadline_status,
        "description": (
            "Check whether the shift registration window for next week is still open, "
            "and how many days remain until the deadline."
        ),
        "parameters": {},
        "required": [],
    },
    "list_my_swap_requests": {
        "fn": list_my_swap_requests,
        "description": (
            "List all pending and recent shift swap requests where the current user "
            "is either the requester or the target."
        ),
        "parameters": {},
        "required": [],
    },
    "suggest_shift_registration": {
        "fn": suggest_shift_registration,
        "description": (
            "Suggest available shifts that the user has not yet registered for next week. "
            "Use this when the user asks which shifts are available or wants to register."
        ),
        "parameters": {},
        "required": [],
    },
    "get_my_leave_requests": {
        "fn": get_my_leave_requests,
        "description": (
            "List all leave requests submitted by the current user grouped by status "
            "(pending / approved / rejected). Use when the user asks about their leave status."
        ),
        "parameters": {},
        "required": [],
    },
    "get_my_attendance": {
        "fn": get_my_attendance,
        "description": (
            "Show recent check-in / check-out records for the current user, "
            "including whether they are currently checked in."
        ),
        "parameters": {
            "limit": {
                "type": "integer",
                "description": "Number of recent records to return (default 10)",
            }
        },
        "required": [],
    },
    "get_my_conversation_support_stats": {
        "fn": get_my_conversation_support_stats,
        "description": (
            "Get statistics for customer conversations assigned to the current staff user: "
            "how many by status (handling, resolved, closed, etc.) and total staff messages sent. "
            "Use when the user asks about their support workload, how many chats they handled, or conversation stats."
        ),
        "parameters": {},
        "required": [],
    },
}

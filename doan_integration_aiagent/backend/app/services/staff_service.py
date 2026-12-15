"""Staff Schedule, Work Shift, Swap, and Auto-Assignment Services"""
from typing import List, Optional
from datetime import datetime, time, date, timedelta
import uuid
from zoneinfo import ZoneInfo
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func as sa_func, or_
from sqlalchemy.orm import selectinload

from app.models.staff_schedule import StaffSchedule, RegistrationStatus
from app.models.work_shift import WorkShift
from app.models.shift_swap import ShiftSwapRequest, SwapStatus
from app.models.staff_online_session import StaffOnlineSession
from app.models.user import User


# ── Helpers ──────────────────────────────────────────

def get_next_monday(from_date: date) -> date:
    """Get the Monday of the next week"""
    days_ahead = 7 - from_date.weekday()  # weekday(): Mon=0..Sun=6
    return from_date + timedelta(days=days_ahead)


def get_current_monday(from_date: date) -> date:
    """Get the Monday of the current week"""
    return from_date - timedelta(days=from_date.weekday())


def day_of_week_to_python(dow: int) -> int:
    """Convert our day_of_week (0=Sun..6=Sat) to Python weekday (0=Mon..6=Sun)"""
    return (dow - 1) % 7


def python_weekday_to_dow(wd: int) -> int:
    """Convert Python weekday (0=Mon..6=Sun) to our day_of_week (0=Sun..6=Sat)"""
    return (wd + 1) % 7


class WorkShiftService:
    """Service for managing admin-created work shifts"""
    
    @staticmethod
    async def create_shift(
        db: AsyncSession,
        organization_id: uuid.UUID,
        created_by: uuid.UUID,
        name: str,
        day_of_week: int,
        start_time: time,
        end_time: time,
        max_staff: int = 1,
        registration_deadline_day: int = 5,
        registration_deadline_time: time = time(22, 0),
    ) -> WorkShift:
        """Create a new work shift (admin only)"""
        if not 0 <= day_of_week <= 6:
            raise ValueError("day_of_week must be between 0-6")
        if start_time == end_time:
            raise ValueError("start_time cannot be equal to end_time")
        if max_staff < 1:
            raise ValueError("max_staff must be at least 1")
        
        shift = WorkShift(
            organization_id=organization_id,
            created_by=created_by,
            name=name,
            day_of_week=day_of_week,
            start_time=start_time,
            end_time=end_time,
            max_staff=max_staff,
            registration_deadline_day=registration_deadline_day,
            registration_deadline_time=registration_deadline_time,
            is_active=True,
        )
        
        db.add(shift)
        await db.commit()
        await db.refresh(shift)
        return shift

    @staticmethod
    async def get_shifts_by_org(
        db: AsyncSession,
        organization_id: uuid.UUID,
        is_active: Optional[bool] = None,
    ) -> List[WorkShift]:
        """Get all work shifts for an organization"""
        query = (
            select(WorkShift)
            .options(selectinload(WorkShift.registrations).selectinload(StaffSchedule.user))
            .where(WorkShift.organization_id == organization_id)
        )
        
        if is_active is not None:
            query = query.where(WorkShift.is_active == is_active)
        
        query = query.order_by(WorkShift.day_of_week, WorkShift.start_time)
        result = await db.execute(query)
        return list(result.scalars().unique().all())

    @staticmethod
    async def get_shift_by_id(
        db: AsyncSession,
        shift_id: uuid.UUID,
    ) -> Optional[WorkShift]:
        """Get a single shift by ID"""
        query = (
            select(WorkShift)
            .options(selectinload(WorkShift.registrations).selectinload(StaffSchedule.user))
            .where(WorkShift.id == shift_id)
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def update_shift(
        db: AsyncSession,
        shift_id: uuid.UUID,
        organization_id: uuid.UUID,
        name: Optional[str] = None,
        day_of_week: Optional[int] = None,
        start_time: Optional[time] = None,
        end_time: Optional[time] = None,
        max_staff: Optional[int] = None,
        is_active: Optional[bool] = None,
        registration_deadline_day: Optional[int] = None,
        registration_deadline_time: Optional[time] = None,
    ) -> Optional[WorkShift]:
        """Update a work shift (admin only)"""
        query = select(WorkShift).where(
            WorkShift.id == shift_id,
            WorkShift.organization_id == organization_id,
        )
        result = await db.execute(query)
        shift = result.scalar_one_or_none()
        
        if not shift:
            return None
        
        if name is not None:
            shift.name = name
        if day_of_week is not None:
            if not 0 <= day_of_week <= 6:
                raise ValueError("day_of_week must be between 0-6")
            shift.day_of_week = day_of_week
        if start_time is not None:
            shift.start_time = start_time
        if end_time is not None:
            shift.end_time = end_time
        if max_staff is not None:
            if max_staff < 1:
                raise ValueError("max_staff must be at least 1")
            shift.max_staff = max_staff
        if is_active is not None:
            shift.is_active = is_active
        if registration_deadline_day is not None:
            shift.registration_deadline_day = registration_deadline_day
        if registration_deadline_time is not None:
            shift.registration_deadline_time = registration_deadline_time
        
        if shift.start_time == shift.end_time:
            raise ValueError("start_time cannot be equal to end_time")
        
        await db.commit()
        await db.refresh(shift)
        return shift

    @staticmethod
    async def delete_shift(
        db: AsyncSession,
        shift_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> bool:
        """Delete a work shift and all its registrations (admin only)"""
        query = select(WorkShift).where(
            WorkShift.id == shift_id,
            WorkShift.organization_id == organization_id,
        )
        result = await db.execute(query)
        shift = result.scalar_one_or_none()
        
        if not shift:
            return False
        
        await db.delete(shift)
        await db.commit()
        return True

    @staticmethod
    async def update_deadline_config(
        db: AsyncSession,
        organization_id: uuid.UUID,
        deadline_day: int,
        deadline_time: time,
    ) -> int:
        """Update deadline for ALL shifts in organization"""
        shifts = await WorkShiftService.get_shifts_by_org(db, organization_id)
        count = 0
        for shift in shifts:
            shift.registration_deadline_day = deadline_day
            shift.registration_deadline_time = deadline_time
            count += 1
        await db.commit()
        return count


class DeadlineService:
    """Service for handling registration deadlines and notifications"""
    
    @staticmethod
    def get_deadline_status(
        shifts: List[WorkShift],
        timezone: str = "Asia/Ho_Chi_Minh",
    ) -> dict:
        """Check registration deadline status for the organization"""
        try:
            tz = ZoneInfo(timezone)
        except Exception:
            tz = ZoneInfo("UTC")
        
        now = datetime.now(tz)
        today = now.date()
        current_dow = python_weekday_to_dow(today.weekday())  # 0=Sun..6=Sat
        
        # Use the first shift's deadline config (all shifts in org share same deadline)
        if not shifts:
            return {
                "deadline_day": 5,
                "deadline_time": "22:00",
                "is_open": True,
                "days_until_deadline": 0,
                "notification": None,
                "next_week_start": get_next_monday(today).isoformat(),
            }
        
        deadline_day = shifts[0].registration_deadline_day  # e.g. 5 = Friday
        deadline_time = shifts[0].registration_deadline_time  # e.g. 22:00
        
        # Calculate days until deadline
        days_diff = (deadline_day - current_dow) % 7
        if days_diff == 0 and now.time() > deadline_time:
            days_diff = 7  # Past deadline today, next deadline is next week
        
        # Is registration window open?
        is_open = True
        if days_diff == 0 and now.time() > deadline_time:
            is_open = False
        elif current_dow > deadline_day and current_dow != 0:
            # Past the deadline day this week (e.g., Saturday when deadline is Friday)
            is_open = False
            days_diff = (7 - current_dow + deadline_day) % 7
        
        # Notification logic: warn 2 days before deadline
        notification = None
        warning_threshold = 2  # days before deadline to start warning
        
        if is_open and days_diff <= warning_threshold and days_diff > 0:
            day_names = {0: "Chủ nhật", 1: "Thứ hai", 2: "Thứ ba", 3: "Thứ tư", 
                        4: "Thứ năm", 5: "Thứ sáu", 6: "Thứ bảy"}
            deadline_name = day_names.get(deadline_day, "")
            notification = f"⚠️ Còn {days_diff} ngày để đăng ký ca tuần mới! Hạn chót: {deadline_name} lúc {deadline_time.strftime('%H:%M')}"
        elif is_open and days_diff == 0:
            notification = f"🔴 Hôm nay là hạn chót đăng ký ca! Đăng ký trước {deadline_time.strftime('%H:%M')}"
        elif not is_open:
            notification = "❌ Đã quá hạn đăng ký ca tuần mới. Nếu chưa đăng ký, hệ thống sẽ tự động xếp ca."
        
        return {
            "deadline_day": deadline_day,
            "deadline_time": deadline_time.strftime("%H:%M") if deadline_time else "22:00",
            "is_open": is_open,
            "days_until_deadline": days_diff,
            "notification": notification,
            "next_week_start": get_next_monday(today).isoformat(),
        }


class AutoAssignService:
    """Service for auto-assigning unregistered staff after deadline"""
    
    @staticmethod
    async def auto_assign_for_week(
        db: AsyncSession,
        organization_id: uuid.UUID,
        week_start: date,
    ) -> dict:
        """Auto-assign staff who didn't register for the given week."""
        # 1. Get all active shifts for the org
        shifts = await WorkShiftService.get_shifts_by_org(db, organization_id, is_active=True)
        if not shifts:
            return {"assigned": 0, "message": "Không có ca làm việc nào"}
        
        # 2. Get all staff in the org
        staff_result = await db.execute(
            select(User).where(
                User.organization_id == organization_id,
                User.is_active == True,
            )
        )
        all_staff = list(staff_result.scalars().all())
        
        # 3. Get registrations for this week
        regs_result = await db.execute(
            select(StaffSchedule).where(
                StaffSchedule.week_start_date == week_start,
                StaffSchedule.status.in_([RegistrationStatus.PENDING.value, RegistrationStatus.APPROVED.value]),
            )
        )
        existing_regs = list(regs_result.scalars().all())
        
        registered_user_ids = {reg.user_id for reg in existing_regs}
        unregistered_staff = [s for s in all_staff if s.id not in registered_user_ids]
        
        if not unregistered_staff:
            return {"assigned": 0, "message": "Tất cả nhân viên đã đăng ký"}
        
        # 4. Build shift vacancy map
        shift_vacancies = {}
        for shift in shifts:
            approved_count = sum(
                1 for r in existing_regs
                if r.work_shift_id == shift.id and r.status == RegistrationStatus.APPROVED.value
            )
            remaining = shift.max_staff - approved_count
            if remaining > 0:
                shift_vacancies[shift.id] = {"shift": shift, "remaining": remaining}
        
        # 5. Get historical registrations for unregistered staff
        total_assigned = 0
        for staff in unregistered_staff:
            # Get their previous approved registrations to understand preference
            history_result = await db.execute(
                select(StaffSchedule).where(
                    StaffSchedule.user_id == staff.id,
                    StaffSchedule.status == RegistrationStatus.APPROVED.value,
                    StaffSchedule.auto_assigned == False,
                ).order_by(StaffSchedule.created_at.desc()).limit(20)
            )
            history = list(history_result.scalars().all())
            
            # Count how many times they worked each shift (by day_of_week + time)
            preferred_shifts = {}
            for h in history:
                key = (h.day_of_week, str(h.start_time), str(h.end_time))
                preferred_shifts[key] = preferred_shifts.get(key, 0) + 1
            
            # Try to assign based on preference (most-worked shifts first)
            assigned_this_staff = False
            sorted_prefs = sorted(preferred_shifts.items(), key=lambda x: -x[1])
            
            for (dow, st, et), _ in sorted_prefs:
                # Find matching shift with vacancy
                for sid, info in shift_vacancies.items():
                    s = info["shift"]
                    if (s.day_of_week == dow and 
                        str(s.start_time) == st and 
                        str(s.end_time) == et and 
                        info["remaining"] > 0):
                        # Auto-assign!
                        reg = StaffSchedule(
                            user_id=staff.id,
                            work_shift_id=s.id,
                            day_of_week=s.day_of_week,
                            start_time=s.start_time,
                            end_time=s.end_time,
                            status=RegistrationStatus.APPROVED.value,
                            week_start_date=week_start,
                            auto_assigned=True,
                            is_active=True,
                        )
                        db.add(reg)
                        info["remaining"] -= 1
                        total_assigned += 1
                        assigned_this_staff = True
                        break
                if assigned_this_staff:
                    break
            
            # If no historical preference matched, assign to any shift with vacancy
            if not assigned_this_staff:
                for sid, info in shift_vacancies.items():
                    if info["remaining"] > 0:
                        s = info["shift"]
                        reg = StaffSchedule(
                            user_id=staff.id,
                            work_shift_id=s.id,
                            day_of_week=s.day_of_week,
                            start_time=s.start_time,
                            end_time=s.end_time,
                            status=RegistrationStatus.APPROVED.value,
                            week_start_date=week_start,
                            auto_assigned=True,
                            is_active=True,
                        )
                        db.add(reg)
                        info["remaining"] -= 1
                        total_assigned += 1
                        break
        
        await db.commit()
        return {
            "assigned": total_assigned,
            "message": f"Đã tự động xếp ca cho {total_assigned} nhân viên",
            "unregistered_count": len(unregistered_staff),
        }


class ShiftSwapService:
    """Service for managing shift swap requests (same-day only)"""
    
    @staticmethod
    async def create_swap_request(
        db: AsyncSession,
        organization_id: uuid.UUID,
        requester_id: uuid.UUID,
        requester_schedule_id: uuid.UUID,
        target_schedule_id: uuid.UUID,
    ) -> ShiftSwapRequest:
        """Create a swap request. Must be same day_of_week."""
        # Load both schedules
        req_result = await db.execute(
            select(StaffSchedule).options(selectinload(StaffSchedule.work_shift))
            .where(StaffSchedule.id == requester_schedule_id)
        )
        req_schedule = req_result.scalar_one_or_none()
        
        tgt_result = await db.execute(
            select(StaffSchedule).options(selectinload(StaffSchedule.work_shift))
            .where(StaffSchedule.id == target_schedule_id)
        )
        tgt_schedule = tgt_result.scalar_one_or_none()
        
        if not req_schedule or not tgt_schedule:
            raise ValueError("Không tìm thấy ca đăng ký")
        
        if req_schedule.user_id != requester_id:
            raise ValueError("Bạn chỉ có thể đổi ca của mình")
        
        # Enforce same-day swap rule
        if req_schedule.day_of_week != tgt_schedule.day_of_week:
            raise ValueError("Chỉ có thể đổi ca trong cùng một ngày")
        
        # Check for existing pending swap
        existing = await db.execute(
            select(ShiftSwapRequest).where(
                ShiftSwapRequest.requester_schedule_id == requester_schedule_id,
                ShiftSwapRequest.status == SwapStatus.PENDING.value,
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("Đã có yêu cầu đổi ca đang chờ cho ca này")
        
        swap = ShiftSwapRequest(
            organization_id=organization_id,
            requester_id=requester_id,
            requester_schedule_id=requester_schedule_id,
            target_user_id=tgt_schedule.user_id,
            target_schedule_id=target_schedule_id,
            week_start_date=req_schedule.week_start_date,
            status=SwapStatus.PENDING.value,
        )
        
        db.add(swap)
        await db.commit()
        await db.refresh(swap)
        return swap

    @staticmethod
    async def respond_to_swap(
        db: AsyncSession,
        swap_id: uuid.UUID,
        user_id: uuid.UUID,
        accept: bool,
    ) -> ShiftSwapRequest:
        """Target staff responds to swap request."""
        query = (
            select(ShiftSwapRequest)
            .options(
                selectinload(ShiftSwapRequest.requester_schedule),
                selectinload(ShiftSwapRequest.target_schedule),
            )
            .where(ShiftSwapRequest.id == swap_id)
        )
        result = await db.execute(query)
        swap = result.scalar_one_or_none()
        
        if not swap:
            raise ValueError("Yêu cầu đổi ca không tồn tại")
        
        if swap.target_user_id != user_id:
            raise ValueError("Chỉ người được yêu cầu mới có thể phản hồi")
        
        if swap.status != SwapStatus.PENDING.value:
            raise ValueError("Yêu cầu đã được xử lý")
        
        if not accept:
            swap.status = SwapStatus.REJECTED.value
            await db.commit()
            await db.refresh(swap)
            return swap
        
        # Accept: execute the swap
        req_sched = swap.requester_schedule
        tgt_sched = swap.target_schedule
        
        # Swap the work_shift_id, start_time, end_time between the two schedules
        (req_sched.work_shift_id, tgt_sched.work_shift_id) = (tgt_sched.work_shift_id, req_sched.work_shift_id)
        (req_sched.start_time, tgt_sched.start_time) = (tgt_sched.start_time, req_sched.start_time)
        (req_sched.end_time, tgt_sched.end_time) = (tgt_sched.end_time, req_sched.end_time)
        
        swap.status = SwapStatus.ACCEPTED.value
        await db.commit()
        await db.refresh(swap)
        return swap

    @staticmethod
    async def get_swaps_for_user(
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> List[ShiftSwapRequest]:
        """Get all swap requests involving this user (as requester or target)"""
        query = (
            select(ShiftSwapRequest)
            .options(
                selectinload(ShiftSwapRequest.requester),
                selectinload(ShiftSwapRequest.target_user),
                selectinload(ShiftSwapRequest.requester_schedule).selectinload(StaffSchedule.work_shift),
                selectinload(ShiftSwapRequest.target_schedule).selectinload(StaffSchedule.work_shift),
            )
            .where(
                or_(
                    ShiftSwapRequest.requester_id == user_id,
                    ShiftSwapRequest.target_user_id == user_id,
                )
            )
            .order_by(ShiftSwapRequest.created_at.desc())
        )
        result = await db.execute(query)
        return list(result.scalars().unique().all())

    @staticmethod
    async def get_swaps_for_org(
        db: AsyncSession,
        organization_id: uuid.UUID,
    ) -> List[ShiftSwapRequest]:
        """Get all swap requests for an org (admin view)"""
        query = (
            select(ShiftSwapRequest)
            .options(
                selectinload(ShiftSwapRequest.requester),
                selectinload(ShiftSwapRequest.target_user),
                selectinload(ShiftSwapRequest.requester_schedule).selectinload(StaffSchedule.work_shift),
                selectinload(ShiftSwapRequest.target_schedule).selectinload(StaffSchedule.work_shift),
            )
            .where(ShiftSwapRequest.organization_id == organization_id)
            .order_by(ShiftSwapRequest.created_at.desc())
        )
        result = await db.execute(query)
        return list(result.scalars().unique().all())


class StaffScheduleService:
    """Service for managing staff shift registrations"""
    
    @staticmethod
    async def register_for_shift(
        db: AsyncSession,
        user_id: uuid.UUID,
        shift_id: uuid.UUID,
        week_start_date: Optional[date] = None,
    ) -> StaffSchedule:
        """Staff registers for a work shift"""
        shift = await WorkShiftService.get_shift_by_id(db, shift_id)
        if not shift:
            raise ValueError("Shift not found")
        
        if not shift.is_active:
            raise ValueError("Shift is not active")
        
        # Check if already registered
        query = select(StaffSchedule).where(
            StaffSchedule.user_id == user_id,
            StaffSchedule.work_shift_id == shift_id,
            StaffSchedule.status.in_([
                RegistrationStatus.PENDING.value,
                RegistrationStatus.APPROVED.value,
            ]),
        )
        if week_start_date:
            query = query.where(StaffSchedule.week_start_date == week_start_date)
        
        existing = await db.execute(query)
        if existing.scalar_one_or_none():
            raise ValueError("Bạn đã đăng ký ca này rồi")
        
        # Check max_staff limit
        approved_count_result = await db.execute(
            select(sa_func.count()).select_from(StaffSchedule).where(
                StaffSchedule.work_shift_id == shift_id,
                StaffSchedule.status == RegistrationStatus.APPROVED.value,
            )
        )
        approved_count = approved_count_result.scalar() or 0
        
        if approved_count >= shift.max_staff:
            raise ValueError(f"Ca này đã đủ {shift.max_staff} nhân viên")
        
        # Auto-compute week_start if not provided
        if not week_start_date:
            today = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()
            week_start_date = get_next_monday(today)
        
        registration = StaffSchedule(
            user_id=user_id,
            work_shift_id=shift_id,
            day_of_week=shift.day_of_week,
            start_time=shift.start_time,
            end_time=shift.end_time,
            status=RegistrationStatus.PENDING.value,
            week_start_date=week_start_date,
            auto_assigned=False,
            is_active=True,
        )
        
        db.add(registration)
        await db.commit()
        await db.refresh(registration)
        return registration

    @staticmethod
    async def approve_registration(
        db: AsyncSession,
        registration_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> Optional[StaffSchedule]:
        """Admin approves a registration"""
        query = (
            select(StaffSchedule)
            .options(selectinload(StaffSchedule.user))
            .join(User, StaffSchedule.user_id == User.id)
            .where(StaffSchedule.id == registration_id, User.organization_id == organization_id)
        )
        result = await db.execute(query)
        reg = result.scalar_one_or_none()
        
        if not reg:
            return None
        
        # Check max_staff limit before approving
        shift = await WorkShiftService.get_shift_by_id(db, reg.work_shift_id)
        if shift:
            approved_count_result = await db.execute(
                select(sa_func.count()).select_from(StaffSchedule).where(
                    StaffSchedule.work_shift_id == reg.work_shift_id,
                    StaffSchedule.status == RegistrationStatus.APPROVED.value,
                )
            )
            approved_count = approved_count_result.scalar() or 0
            if approved_count >= shift.max_staff:
                raise ValueError(f"Ca này đã đủ {shift.max_staff} nhân viên")
        
        reg.status = RegistrationStatus.APPROVED.value
        await db.commit()
        await db.refresh(reg)
        return reg

    @staticmethod
    async def reject_registration(
        db: AsyncSession,
        registration_id: uuid.UUID,
        organization_id: uuid.UUID,
    ) -> Optional[StaffSchedule]:
        """Admin rejects a registration"""
        query = (
            select(StaffSchedule)
            .join(User, StaffSchedule.user_id == User.id)
            .where(StaffSchedule.id == registration_id, User.organization_id == organization_id)
        )
        result = await db.execute(query)
        reg = result.scalar_one_or_none()
        
        if not reg:
            return None
        
        reg.status = RegistrationStatus.REJECTED.value
        await db.commit()
        await db.refresh(reg)
        return reg

    @staticmethod
    async def get_registrations_by_user(
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> List[StaffSchedule]:
        """Get all registrations for a user"""
        query = (
            select(StaffSchedule)
            .options(selectinload(StaffSchedule.work_shift))
            .where(StaffSchedule.user_id == user_id)
            .order_by(StaffSchedule.day_of_week, StaffSchedule.start_time)
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def get_registrations_by_org(
        db: AsyncSession,
        organization_id: uuid.UUID,
        status: Optional[str] = None,
    ) -> List[StaffSchedule]:
        """Get all registrations for an organization (admin view)"""
        query = (
            select(StaffSchedule)
            .join(User, StaffSchedule.user_id == User.id)
            .options(
                selectinload(StaffSchedule.user),
                selectinload(StaffSchedule.work_shift),
            )
            .where(User.organization_id == organization_id)
        )
        
        if status:
            query = query.where(StaffSchedule.status == status)
        
        query = query.order_by(StaffSchedule.created_at.desc())
        result = await db.execute(query)
        return list(result.scalars().unique().all())

    @staticmethod
    async def cancel_registration(
        db: AsyncSession,
        registration_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> bool:
        """Staff cancels their own registration"""
        query = select(StaffSchedule).where(
            StaffSchedule.id == registration_id,
            StaffSchedule.user_id == user_id,
        )
        result = await db.execute(query)
        reg = result.scalar_one_or_none()
        
        if not reg:
            return False
        
        await db.delete(reg)
        await db.commit()
        return True

    @staticmethod
    async def get_schedules_by_user(
        db: AsyncSession,
        user_id: uuid.UUID,
        is_active: Optional[bool] = None,
    ) -> List[StaffSchedule]:
        """Get all schedules for a staff member (approved only)"""
        query = select(StaffSchedule).where(
            StaffSchedule.user_id == user_id,
            StaffSchedule.status == RegistrationStatus.APPROVED.value,
        )
        
        if is_active is not None:
            query = query.where(StaffSchedule.is_active == is_active)
        
        query = query.order_by(StaffSchedule.day_of_week, StaffSchedule.start_time)
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def is_staff_on_shift(
        db: AsyncSession,
        user_id: uuid.UUID,
        timezone: str = "Asia/Ho_Chi_Minh",
    ) -> bool:
        """Check if staff is currently on shift"""
        try:
            tz = ZoneInfo(timezone)
        except Exception:
            tz = ZoneInfo("UTC")
        
        now = datetime.now(tz)
        current_day = (now.weekday() + 1) % 7
        current_time = now.time()
        
        query = select(StaffSchedule).where(
            and_(
                StaffSchedule.user_id == user_id,
                StaffSchedule.day_of_week == current_day,
                StaffSchedule.is_active == True,
                StaffSchedule.status == RegistrationStatus.APPROVED.value,
            )
        )
        
        result = await db.execute(query)
        schedules = result.scalars().all()
        
        for schedule in schedules:
            if schedule.start_time <= schedule.end_time:
                if schedule.start_time <= current_time <= schedule.end_time:
                    return True
            else:
                if current_time >= schedule.start_time or current_time <= schedule.end_time:
                    return True
        
        return False

    @staticmethod
    async def get_schedules_by_organization(
        db: AsyncSession,
        organization_id: uuid.UUID,
        user_id: Optional[uuid.UUID] = None,
        is_active: Optional[bool] = None,
    ) -> List[StaffSchedule]:
        """Get all schedules for an organization with user info"""
        query = (
            select(StaffSchedule)
            .join(User, StaffSchedule.user_id == User.id)
            .options(
                selectinload(StaffSchedule.user),
                selectinload(StaffSchedule.work_shift),
            )
            .where(User.organization_id == organization_id)
        )
        
        if user_id is not None:
            query = query.where(StaffSchedule.user_id == user_id)
        
        if is_active is not None:
            query = query.where(StaffSchedule.is_active == is_active)
        
        query = query.order_by(StaffSchedule.day_of_week, StaffSchedule.start_time)
        result = await db.execute(query)
        return list(result.scalars().unique().all())

    @staticmethod
    async def check_shift_conflicts(
        db: AsyncSession,
        user_id: uuid.UUID,
        new_day_of_week: int,
        new_start_time: time,
        new_end_time: time,
        week_start_date: Optional[date] = None,
        exclude_schedule_id: Optional[uuid.UUID] = None,
    ) -> List[dict]:
        """
        Check whether a new shift registration conflicts with existing approved/pending ones.

        Returns a list of conflict dicts (empty list = no conflicts).
        A conflict means same day_of_week with overlapping time ranges.
        """
        q = select(StaffSchedule).where(
            StaffSchedule.user_id == user_id,
            StaffSchedule.day_of_week == new_day_of_week,
            StaffSchedule.status.in_([
                RegistrationStatus.PENDING.value,
                RegistrationStatus.APPROVED.value,
            ]),
            StaffSchedule.is_active == True,
        )
        if week_start_date:
            q = q.where(StaffSchedule.week_start_date == week_start_date)
        if exclude_schedule_id:
            q = q.where(StaffSchedule.id != exclude_schedule_id)

        result = await db.execute(q)
        existing = result.scalars().all()

        conflicts = []
        for sched in existing:
            # Overlap: new_start < existing_end AND new_end > existing_start
            if new_start_time < sched.end_time and new_end_time > sched.start_time:
                conflicts.append({
                    "schedule_id": str(sched.id),
                    "day_of_week": sched.day_of_week,
                    "start_time": sched.start_time.strftime("%H:%M"),
                    "end_time": sched.end_time.strftime("%H:%M"),
                    "status": sched.status,
                })
        return conflicts


class StaffOnlineService:
    """Service for managing staff online sessions"""
    
    @staticmethod
    async def set_online(
        db: AsyncSession,
        user_id: uuid.UUID,
    ) -> StaffOnlineSession:
        # Close any previous sessions and set offline first
        await StaffOnlineService.set_offline(db, user_id, commit=False)
        
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        if user:
            user.is_online = True
            user.last_online_at = datetime.now(ZoneInfo("UTC"))
        
        session = StaffOnlineSession(
            user_id=user_id,
            online_at=datetime.now(ZoneInfo("UTC")),
        )
        
        db.add(session)
        await db.commit()
        await db.refresh(session)
        return session
    
    @staticmethod
    async def set_offline(
        db: AsyncSession,
        user_id: uuid.UUID,
        commit: bool = True,
    ) -> Optional[StaffOnlineSession]:
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        if user:
            user.is_online = False
        
        # May be multiple open rows (duplicate sessions / races); close all of them.
        result = await db.execute(
            select(StaffOnlineSession)
            .where(
                StaffOnlineSession.user_id == user_id,
                StaffOnlineSession.offline_at == None,
            )
            .order_by(StaffOnlineSession.online_at.desc())
        )
        sessions = list(result.scalars().all())

        last_closed: Optional[StaffOnlineSession] = None
        now = datetime.now(ZoneInfo("UTC"))
        for session in sessions:
            session.offline_at = now
            if session.online_at:
                delta = now - session.online_at
                session.duration_minutes = int(delta.total_seconds() / 60)
            last_closed = session

        if commit:
            await db.commit()
            if last_closed:
                await db.refresh(last_closed)

        return last_closed
    
    @staticmethod
    async def get_online_stats(
        db: AsyncSession,
        user_id: uuid.UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> dict:
        query = select(StaffOnlineSession).where(
            StaffOnlineSession.user_id == user_id,
            StaffOnlineSession.offline_at != None,
        )
        
        if start_date:
            query = query.where(StaffOnlineSession.online_at >= start_date)
        if end_date:
            query = query.where(StaffOnlineSession.online_at <= end_date)
        
        result = await db.execute(query)
        sessions = list(result.scalars().all())
        
        total_minutes = sum(s.duration_minutes or 0 for s in sessions)
        
        return {
            "total_sessions": len(sessions),
            "total_minutes": total_minutes,
            "average_minutes_per_session": total_minutes / len(sessions) if sessions else 0,
        }


# Singleton instances
staff_schedule_service = StaffScheduleService()
staff_online_service = StaffOnlineService()
work_shift_service = WorkShiftService()
deadline_service = DeadlineService()
auto_assign_service = AutoAssignService()
shift_swap_service = ShiftSwapService()

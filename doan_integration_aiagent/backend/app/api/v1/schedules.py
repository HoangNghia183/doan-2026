"""Staff Schedule API endpoints - Admin shift management, Staff registration, Swap, Auto-assign"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
from pydantic import BaseModel, field_validator
from uuid import UUID
from datetime import time, date

from app.db.database import get_db
from app.core.auth import require_auth
from app.services.staff_service import (
    WorkShiftService, StaffScheduleService, DeadlineService,
    AutoAssignService, ShiftSwapService, get_next_monday
)
from app.models import User
from app.models.user import TENANT_ADMIN_ROLES
from app.models.staff_schedule import StaffSchedule, RegistrationStatus

router = APIRouter()


# ── Schemas ──────────────────────────────────────────

class ShiftCreate(BaseModel):
    """Request to create a work shift (admin)"""
    name: str
    day_of_week: int
    start_time: str  # "HH:MM"
    end_time: str
    max_staff: int = 1

    @field_validator("day_of_week")
    @classmethod
    def validate_day(cls, v):
        if not 0 <= v <= 6:
            raise ValueError("day_of_week phải từ 0 đến 6")
        return v

    @field_validator("max_staff")
    @classmethod
    def validate_max_staff(cls, v):
        if v < 1:
            raise ValueError("max_staff must be at least 1")
        return v


class ShiftUpdate(BaseModel):
    """Request to update a work shift (admin)"""
    name: Optional[str] = None
    day_of_week: Optional[int] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    max_staff: Optional[int] = None
    is_active: Optional[bool] = None
    registration_deadline_day: Optional[int] = None
    registration_deadline_time: Optional[str] = None


class DeadlineConfigUpdate(BaseModel):
    """Request to update deadline config for all shifts"""
    deadline_day: int  # 0=Sun..6=Sat
    deadline_time: str  # "HH:MM"

    @field_validator("deadline_day")
    @classmethod
    def validate_day(cls, v):
        if not 0 <= v <= 6:
            raise ValueError("deadline_day phải từ 0 đến 6")
        return v


class SwapRequest(BaseModel):
    """Request to swap shifts"""
    requester_schedule_id: str
    target_schedule_id: str


class SwapResponse(BaseModel):
    """Response to a swap request"""
    accept: bool


# ── Admin Shift CRUD ─────────────────────────────────

@router.post("/shifts")
async def create_shift(
    body: ShiftCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Create a new work shift (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    org_id = current_user.organization_id
    
    try:
        st = time.fromisoformat(body.start_time)
        et = time.fromisoformat(body.end_time)
    except ValueError:
        raise HTTPException(status_code=400, detail="Định dạng giờ không hợp lệ. Dùng HH:MM")
    
    try:
        shift = await WorkShiftService.create_shift(
            db=db,
            organization_id=org_id,
            created_by=current_user.id,
            name=body.name,
            day_of_week=body.day_of_week,
            start_time=st,
            end_time=et,
            max_staff=body.max_staff,
        )
        return {
            "id": str(shift.id),
            "name": shift.name,
            "day_of_week": shift.day_of_week,
            "start_time": shift.start_time.strftime("%H:%M"),
            "end_time": shift.end_time.strftime("%H:%M"),
            "max_staff": shift.max_staff,
            "registration_deadline_day": shift.registration_deadline_day,
            "registration_deadline_time": shift.registration_deadline_time.strftime("%H:%M"),
            "is_active": shift.is_active,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/shifts")
async def get_shifts(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Get all shifts for the organization"""
    org_id = current_user.organization_id
    
    shifts = await WorkShiftService.get_shifts_by_org(db, org_id, is_active=True)
    
    result = []
    for s in shifts:
        approved_count = sum(1 for r in s.registrations if r.status == RegistrationStatus.APPROVED.value) if s.registrations else 0
        registered_count = len(s.registrations) if s.registrations else 0
        
        registrations_list = []
        if s.registrations:
            for r in s.registrations:
                registrations_list.append({
                    "id": str(r.id),
                    "user_id": str(r.user_id),
                    "user_name": r.user.full_name if r.user else "Không rõ",
                    "user_email": r.user.email if r.user else "",
                    "status": r.status,
                    "auto_assigned": r.auto_assigned,
                    "week_start_date": r.week_start_date.isoformat() if r.week_start_date else None,
                })
        
        result.append({
            "id": str(s.id),
            "name": s.name,
            "day_of_week": s.day_of_week,
            "start_time": s.start_time.strftime("%H:%M"),
            "end_time": s.end_time.strftime("%H:%M"),
            "max_staff": s.max_staff,
            "registration_deadline_day": s.registration_deadline_day,
            "registration_deadline_time": s.registration_deadline_time.strftime("%H:%M") if s.registration_deadline_time else "22:00",
            "is_active": s.is_active,
            "registered_count": registered_count,
            "approved_count": approved_count,
            "registrations": registrations_list,
        })
    
    return {"shifts": result}


@router.put("/shifts/{shift_id}")
async def update_shift(
    shift_id: str,
    body: ShiftUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Update a work shift (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    org_id = current_user.organization_id
    
    kwargs = {}
    if body.name is not None:
        kwargs["name"] = body.name
    if body.day_of_week is not None:
        kwargs["day_of_week"] = body.day_of_week
    if body.start_time is not None:
        kwargs["start_time"] = time.fromisoformat(body.start_time)
    if body.end_time is not None:
        kwargs["end_time"] = time.fromisoformat(body.end_time)
    if body.max_staff is not None:
        kwargs["max_staff"] = body.max_staff
    if body.is_active is not None:
        kwargs["is_active"] = body.is_active
    if body.registration_deadline_day is not None:
        kwargs["registration_deadline_day"] = body.registration_deadline_day
    if body.registration_deadline_time is not None:
        kwargs["registration_deadline_time"] = time.fromisoformat(body.registration_deadline_time)
    
    try:
        shift = await WorkShiftService.update_shift(
            db=db, shift_id=UUID(shift_id), organization_id=org_id, **kwargs
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    if not shift:
        raise HTTPException(status_code=404, detail="Không tìm thấy ca làm")
    
    return {
        "id": str(shift.id),
        "name": shift.name,
        "day_of_week": shift.day_of_week,
        "start_time": shift.start_time.strftime("%H:%M"),
        "end_time": shift.end_time.strftime("%H:%M"),
        "max_staff": shift.max_staff,
        "registration_deadline_day": shift.registration_deadline_day,
        "registration_deadline_time": shift.registration_deadline_time.strftime("%H:%M") if shift.registration_deadline_time else "22:00",
        "is_active": shift.is_active,
    }


@router.delete("/shifts/{shift_id}")
async def delete_shift(
    shift_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Delete a work shift (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    org_id = current_user.organization_id
    
    deleted = await WorkShiftService.delete_shift(db, UUID(shift_id), org_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Không tìm thấy ca làm")
    
    return {"message": "Đã xóa ca làm"}


# ── AI Shift Creation (Admin) ────────────────────────

class AiShiftParseRequest(BaseModel):
    """Request to create shifts via AI"""
    text: str


class AiParsedShift(BaseModel):
    """A single shift parsed by AI"""
    name: str
    day_of_week: int
    start_time: str
    end_time: str
    max_staff: int = 1


class AiShiftParseResponse(BaseModel):
    """Response from AI shift parsing"""
    shifts: List[AiParsedShift]
    message: str


@router.post("/shifts/parse-ai", response_model=AiShiftParseResponse)
async def parse_ai_shifts(
    request: AiShiftParseRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Admin: Use AI to generate shift definitions from natural language"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    from app.services.api_key_service import ApiKeyService
    from app.services.llm_router import llm_router
    import json
    
    chat_keys = await ApiKeyService.get_chat_keys_by_priority(
        db=db, organization_id=current_user.organization_id, decrypt=True
    )
    
    if not chat_keys:
        raise HTTPException(
            status_code=400,
            detail="Không có API key để xử lý AI. Vui lòng thêm API key trong cài đặt."
        )
    
    api_key_obj = chat_keys[0]
    
    system_prompt = """Bạn là AI chuyên tạo ca làm việc cho tổ chức. Người dùng sẽ mô tả bằng ngôn ngữ tự nhiên tiếng Việt.

Nhiệm vụ: Trích xuất các ca làm việc và trả về dưới dạng JSON array.

Mỗi ca có: name, day_of_week, start_time, end_time, max_staff

Quy tắc:
- day_of_week: 0=Chủ nhật, 1=Thứ hai, 2=Thứ ba, 3=Thứ tư, 4=Thứ năm, 5=Thứ sáu, 6=Thứ bảy
- start_time và end_time: định dạng "HH:MM" (24 giờ)
- "T2-T7" hoặc "thứ 2 đến thứ 7" = [1,2,3,4,5,6]
- "T2-T6" = [1,2,3,4,5]
- "cả tuần" = [0,1,2,3,4,5,6]
- "cuối tuần" = [0,6]
- "6 ngày" (không nói rõ) = [1,2,3,4,5,6] (T2-T7)
- "ca sáng" / "sáng" mặc định = 06:00-12:00, name="Ca sáng"
- "ca chiều" / "chiều" mặc định = 12:00-18:00, name="Ca chiều"
- "ca tối" / "tối" mặc định = 18:00-22:00, name="Ca tối"
- "ca đêm" mặc định = 22:00-06:00, name="Ca đêm"
- max_staff: nếu nói "3 người/ca" thì max_staff=3, mặc định=1
- name: tự động đặt tên như "Ca sáng", "Ca chiều", "Ca sáng T2", v.v.

Output: CHỈ trả về JSON array, KHÔNG có text nào khác.
Ví dụ: [{"name": "Ca sáng", "day_of_week": 1, "start_time": "06:00", "end_time": "12:00", "max_staff": 3}]"""
    
    try:
        response = await llm_router.generate(
            model_name=api_key_obj.model_name,
            provider=api_key_obj.provider,
            api_key=api_key_obj.decrypted_key,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": request.text},
            ],
            temperature=0.1,
            max_tokens=4000,
        )
        
        content = response.get("content", "[]")
        
        # Extract JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        
        content = content.strip()
        parsed_shifts = json.loads(content)
        
        if not isinstance(parsed_shifts, list):
            parsed_shifts = [parsed_shifts]
        
        shifts = []
        for s in parsed_shifts:
            shifts.append(AiParsedShift(
                name=s.get("name", "Ca làm việc"),
                day_of_week=s.get("day_of_week", 1),
                start_time=s.get("start_time", "08:00"),
                end_time=s.get("end_time", "17:00"),
                max_staff=s.get("max_staff", 1),
            ))
        
        return AiShiftParseResponse(
            shifts=shifts,
            message=f"AI đã tạo {len(shifts)} ca làm việc. Xem preview và nhấn Lưu để tạo.",
        )
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="AI không thể phân tích yêu cầu. Vui lòng thử lại.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi AI: {str(e)}")


@router.post("/shifts/batch")
async def batch_create_shifts(
    shifts: List[ShiftCreate],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Batch create shifts (admin only) — used after AI parse preview"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    org_id = current_user.organization_id
    
    created = []
    for s in shifts:
        try:
            st = time.fromisoformat(s.start_time)
            et = time.fromisoformat(s.end_time)
        except ValueError:
            continue
        
        try:
            shift = await WorkShiftService.create_shift(
                db=db,
                organization_id=org_id,
                created_by=current_user.id,
                name=s.name,
                day_of_week=s.day_of_week,
                start_time=st,
                end_time=et,
                max_staff=s.max_staff,
            )
            created.append({
                "id": str(shift.id),
                "name": shift.name,
                "day_of_week": shift.day_of_week,
                "start_time": shift.start_time.strftime("%H:%M"),
                "end_time": shift.end_time.strftime("%H:%M"),
                "max_staff": shift.max_staff,
            })
        except ValueError:
            continue
    
    return {"created": created, "count": len(created)}


# ── Deadline ─────────────────────────────────────────

@router.get("/deadline-status")
async def get_deadline_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Get registration deadline status and notifications"""
    org_id = current_user.organization_id
    shifts = await WorkShiftService.get_shifts_by_org(db, org_id, is_active=True)
    status = DeadlineService.get_deadline_status(shifts)
    return status


@router.put("/deadline/config")
async def update_deadline_config(
    body: DeadlineConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Admin: Update registration deadline config for all shifts"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    org_id = current_user.organization_id
    
    try:
        dt = time.fromisoformat(body.deadline_time)
    except ValueError:
        raise HTTPException(status_code=400, detail="Định dạng giờ không hợp lệ")
    
    count = await WorkShiftService.update_deadline_config(
        db, org_id, body.deadline_day, dt
    )
    
    return {"message": f"Đã cập nhật deadline cho {count} ca làm việc", "count": count}


# ── Auto-Assignment ──────────────────────────────────

@router.post("/auto-assign")
async def trigger_auto_assign(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Admin trigger or scheduled auto-assignment for next week"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    org_id = current_user.organization_id
    
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()
    next_week = get_next_monday(today)
    
    result = await AutoAssignService.auto_assign_for_week(db, org_id, next_week)
    return result


# ── Staff Registration ───────────────────────────────

@router.post("/register/{shift_id}")
async def register_for_shift(
    shift_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Staff registers for a work shift"""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()
    next_week = get_next_monday(today)
    
    try:
        registration = await StaffScheduleService.register_for_shift(
            db=db,
            user_id=current_user.id,
            shift_id=UUID(shift_id),
            week_start_date=next_week,
        )
        return {
            "id": str(registration.id),
            "shift_id": str(registration.work_shift_id),
            "day_of_week": registration.day_of_week,
            "start_time": registration.start_time.strftime("%H:%M"),
            "end_time": registration.end_time.strftime("%H:%M"),
            "status": registration.status,
            "week_start_date": registration.week_start_date.isoformat() if registration.week_start_date else None,
            "auto_assigned": registration.auto_assigned,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/my-registrations")
async def get_my_registrations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Staff: get own registrations"""
    registrations = await StaffScheduleService.get_registrations_by_user(
        db=db, user_id=current_user.id
    )
    
    result = []
    for r in registrations:
        result.append({
            "id": str(r.id),
            "shift_id": str(r.work_shift_id) if r.work_shift_id else None,
            "shift_name": r.work_shift.name if r.work_shift else None,
            "day_of_week": r.day_of_week,
            "start_time": r.start_time.strftime("%H:%M"),
            "end_time": r.end_time.strftime("%H:%M"),
            "status": r.status,
            "week_start_date": r.week_start_date.isoformat() if r.week_start_date else None,
            "auto_assigned": r.auto_assigned,
        })
    
    return {"registrations": result}


@router.delete("/registrations/{registration_id}")
async def cancel_registration(
    registration_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Staff: cancel own registration"""
    deleted = await StaffScheduleService.cancel_registration(
        db=db,
        registration_id=UUID(registration_id),
        user_id=current_user.id,
    )
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Không tìm thấy đăng ký")
    
    return {"message": "Đã hủy đăng ký"}


# ── Admin Registration Management ────────────────────

@router.get("/registrations/all")
async def get_all_registrations(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Admin: get all registrations for the org"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    org_id = current_user.organization_id
    
    registrations = await StaffScheduleService.get_registrations_by_org(
        db=db, organization_id=org_id, status=status
    )
    
    result = []
    for r in registrations:
        result.append({
            "id": str(r.id),
            "user_id": str(r.user_id),
            "user_name": r.user.full_name if r.user else "Không rõ",
            "user_email": r.user.email if r.user else "",
            "shift_id": str(r.work_shift_id) if r.work_shift_id else None,
            "shift_name": r.work_shift.name if r.work_shift else None,
            "day_of_week": r.day_of_week,
            "start_time": r.start_time.strftime("%H:%M"),
            "end_time": r.end_time.strftime("%H:%M"),
            "status": r.status,
            "week_start_date": r.week_start_date.isoformat() if r.week_start_date else None,
            "auto_assigned": r.auto_assigned,
        })
    
    return {"registrations": result}


@router.put("/registrations/{registration_id}/approve")
async def approve_registration(
    registration_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Admin: approve a registration"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    try:
        reg = await StaffScheduleService.approve_registration(
            db=db, registration_id=UUID(registration_id), organization_id=current_user.organization_id
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    if not reg:
        raise HTTPException(status_code=404, detail="Không tìm thấy đăng ký")
    
    return {"message": "Đã duyệt đăng ký", "id": str(reg.id), "status": reg.status}


@router.put("/registrations/{registration_id}/reject")
async def reject_registration(
    registration_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Admin: reject a registration"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    reg = await StaffScheduleService.reject_registration(
        db=db, registration_id=UUID(registration_id), organization_id=current_user.organization_id
    )
    
    if not reg:
        raise HTTPException(status_code=404, detail="Không tìm thấy đăng ký")
    
    return {"message": "Đã từ chối đăng ký", "id": str(reg.id), "status": reg.status}


# ── Shift Swap ───────────────────────────────────────

@router.post("/swap/request")
async def create_swap_request(
    body: SwapRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Staff: request to swap shift with another staff (same day only)"""
    try:
        swap = await ShiftSwapService.create_swap_request(
            db=db,
            organization_id=current_user.organization_id,
            requester_id=current_user.id,
            requester_schedule_id=UUID(body.requester_schedule_id),
            target_schedule_id=UUID(body.target_schedule_id),
        )
        return {
            "id": str(swap.id),
            "status": swap.status,
            "message": "Yêu cầu đổi ca đã được gửi",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/swap/{swap_id}/respond")
async def respond_to_swap(
    swap_id: str,
    body: SwapResponse,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Target staff: accept or reject a swap request"""
    try:
        swap = await ShiftSwapService.respond_to_swap(
            db=db,
            swap_id=UUID(swap_id),
            user_id=current_user.id,
            accept=body.accept,
        )
        action = "chấp nhận" if body.accept else "từ chối"
        return {
            "id": str(swap.id),
            "status": swap.status,
            "message": f"Đã {action} yêu cầu đổi ca",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/swap/my-requests")
async def get_my_swaps(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Staff: get all swap requests involving me"""
    swaps = await ShiftSwapService.get_swaps_for_user(db, current_user.id)
    
    result = []
    for s in swaps:
        result.append({
            "id": str(s.id),
            "requester_id": str(s.requester_id),
            "requester_name": s.requester.full_name if s.requester else "Không rõ",
            "target_user_id": str(s.target_user_id),
            "target_user_name": s.target_user.full_name if s.target_user else "Không rõ",
            "requester_shift": {
                "id": str(s.requester_schedule_id),
                "shift_name": s.requester_schedule.work_shift.name if s.requester_schedule and s.requester_schedule.work_shift else None,
                "start_time": s.requester_schedule.start_time.strftime("%H:%M") if s.requester_schedule else None,
                "end_time": s.requester_schedule.end_time.strftime("%H:%M") if s.requester_schedule else None,
                "day_of_week": s.requester_schedule.day_of_week if s.requester_schedule else None,
            },
            "target_shift": {
                "id": str(s.target_schedule_id),
                "shift_name": s.target_schedule.work_shift.name if s.target_schedule and s.target_schedule.work_shift else None,
                "start_time": s.target_schedule.start_time.strftime("%H:%M") if s.target_schedule else None,
                "end_time": s.target_schedule.end_time.strftime("%H:%M") if s.target_schedule else None,
                "day_of_week": s.target_schedule.day_of_week if s.target_schedule else None,
            },
            "status": s.status,
            "week_start_date": s.week_start_date.isoformat() if s.week_start_date else None,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        })
    
    return {"swaps": result}


@router.get("/swap/all")
async def get_all_swaps(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Admin: get all swap requests for the org"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    org_id = current_user.organization_id
    swaps = await ShiftSwapService.get_swaps_for_org(db, org_id)
    
    result = []
    for s in swaps:
        result.append({
            "id": str(s.id),
            "requester_name": s.requester.full_name if s.requester else "Không rõ",
            "target_user_name": s.target_user.full_name if s.target_user else "Không rõ",
            "requester_shift": {
                "shift_name": s.requester_schedule.work_shift.name if s.requester_schedule and s.requester_schedule.work_shift else None,
                "start_time": s.requester_schedule.start_time.strftime("%H:%M") if s.requester_schedule else None,
                "end_time": s.requester_schedule.end_time.strftime("%H:%M") if s.requester_schedule else None,
            },
            "target_shift": {
                "shift_name": s.target_schedule.work_shift.name if s.target_schedule and s.target_schedule.work_shift else None,
                "start_time": s.target_schedule.start_time.strftime("%H:%M") if s.target_schedule else None,
                "end_time": s.target_schedule.end_time.strftime("%H:%M") if s.target_schedule else None,
            },
            "status": s.status,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        })
    
    return {"swaps": result}


# ── Calendar View ────────────────────────────────────

@router.get("/all")
async def get_all_schedules(
    user_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Calendar view: get schedules with user info"""
    org_id = current_user.organization_id
    
    uid = UUID(user_id) if user_id else None
    schedules = await StaffScheduleService.get_schedules_by_organization(
        db=db, organization_id=org_id, user_id=uid
    )
    
    result = []
    for s in schedules:
        result.append({
            "id": str(s.id),
            "user_id": str(s.user_id),
            "user_name": s.user.full_name if s.user else "Không rõ",
            "user_email": s.user.email if s.user else "",
            "day_of_week": s.day_of_week,
            "start_time": s.start_time.strftime("%H:%M"),
            "end_time": s.end_time.strftime("%H:%M"),
            "is_active": s.is_active,
            "status": s.status,
            "shift_name": s.work_shift.name if s.work_shift else None,
            "auto_assigned": s.auto_assigned,
            "week_start_date": s.week_start_date.isoformat() if s.week_start_date else None,
        })
    
    return {"schedules": result}


# ── AI Natural Language (Staff) ──────────────────────

class NaturalLanguageRequest(BaseModel):
    """Request to parse natural language schedule"""
    text: str
    save_immediately: bool = False


class ParsedScheduleItem(BaseModel):
    """A single parsed schedule"""
    day_of_week: int
    start_time: str
    end_time: str
    id: str | None = None


class ParsedScheduleResponse(BaseModel):
    """Response from natural language parsing"""
    schedules: List[ParsedScheduleItem]
    message: str
    saved: bool = False


class ScheduleUpdate(BaseModel):
    """Admin update for a single staff schedule (calendar view)"""
    day_of_week: Optional[int] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None


@router.post("/parse-natural", response_model=ParsedScheduleResponse)
async def parse_natural_language(
    request: NaturalLanguageRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """
    Parse natural language schedule description using AI.
    Both admin and staff can use this.
    - Staff: returns preview only (save_immediately is ignored)
    - Admin: can save_immediately if requested
    """
    from app.services.api_key_service import ApiKeyService
    from app.services.llm_router import llm_router
    import json
    
    chat_keys = await ApiKeyService.get_chat_keys_by_priority(
        db=db, organization_id=current_user.organization_id, decrypt=True
    )
    
    if not chat_keys:
        raise HTTPException(
            status_code=400,
            detail="Không có API key để xử lý AI. Vui lòng thêm API key trong cài đặt."
        )
    
    api_key_obj = chat_keys[0]
    
    system_prompt = """Bạn là AI chuyên phân tích lịch làm việc. Người dùng sẽ mô tả lịch làm việc bằng ngôn ngữ tự nhiên tiếng Việt.

Nhiệm vụ: Trích xuất các ca làm việc và trả về dưới dạng JSON.

Quy tắc:
- day_of_week: 0=Chủ nhật, 1=Thứ hai, 2=Thứ ba, 3=Thứ tư, 4=Thứ năm, 5=Thứ sáu, 6=Thứ bảy
- start_time và end_time: định dạng "HH:MM" (24 giờ)
- "T2-T6" = Thứ 2 đến Thứ 6 = [1,2,3,4,5]
- "cả tuần" = [0,1,2,3,4,5,6]
- "cuối tuần" = [0,6]
- "sáng" mặc định = 06:00-12:00
- "chiều" mặc định = 12:00-18:00
- "tối" mặc định = 18:00-22:00
- "8h" = "08:00", "17h" = "17:00"
- "8h sáng" = "08:00", "5h chiều" = "17:00"

Output: CHỈ trả về JSON array, KHÔNG có text nào khác.
Format: [{"day_of_week": 1, "start_time": "08:00", "end_time": "17:00"}]"""
    
    try:
        response = await llm_router.generate(
            model_name=api_key_obj.model_name,
            provider=api_key_obj.provider,
            api_key=api_key_obj.decrypted_key,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": request.text},
            ],
            temperature=0.1,
            max_tokens=4000,
        )
        
        content = response.get("content", "[]")
        
        # Extract JSON
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        
        content = content.strip()
        parsed_schedules = json.loads(content)
        
        if not isinstance(parsed_schedules, list):
            parsed_schedules = [parsed_schedules]
        
        schedules = []
        for s in parsed_schedules:
            schedules.append(ParsedScheduleItem(
                day_of_week=s.get("day_of_week", 1),
                start_time=s.get("start_time", "08:00"),
                end_time=s.get("end_time", "17:00"),
            ))
        
        return ParsedScheduleResponse(
            schedules=schedules,
            message=f"AI đã phân tích {len(schedules)} ca làm việc từ mô tả.",
            saved=False,
        )
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="AI không thể phân tích yêu cầu. Vui lòng mô tả rõ hơn.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi: {str(e)}")


# ── Calendar Schedule Update/Delete (for calendar view) ─────────────


@router.put("/{schedule_id}")
async def update_schedule(
    schedule_id: str,
    body: ScheduleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Admin: update a single staff schedule (used by calendar edit/drag)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")

    sched_uuid = UUID(schedule_id)

    if body.day_of_week is not None and not 0 <= body.day_of_week <= 6:
        raise HTTPException(status_code=400, detail="day_of_week must be between 0 and 6")

    start_time_obj = None
    end_time_obj = None

    if body.start_time is not None:
        try:
            start_time_obj = time.fromisoformat(body.start_time)
        except ValueError:
            raise HTTPException(status_code=400, detail="Định dạng start_time không hợp lệ. Dùng HH:MM")

    if body.end_time is not None:
        try:
            end_time_obj = time.fromisoformat(body.end_time)
        except ValueError:
            raise HTTPException(status_code=400, detail="Định dạng end_time không hợp lệ. Dùng HH:MM")

    if start_time_obj is not None and end_time_obj is not None and start_time_obj == end_time_obj:
        raise HTTPException(status_code=400, detail="start_time không được bằng end_time")

    query = (
        select(StaffSchedule)
        .join(User, StaffSchedule.user_id == User.id)
        .where(
            StaffSchedule.id == sched_uuid,
            User.organization_id == current_user.organization_id,
        )
    )
    result = await db.execute(query)
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(status_code=404, detail="Không tìm thấy lịch làm")

    if body.day_of_week is not None:
        schedule.day_of_week = body.day_of_week
    if start_time_obj is not None:
        schedule.start_time = start_time_obj
    if end_time_obj is not None:
        schedule.end_time = end_time_obj

    await db.commit()
    await db.refresh(schedule)

    return {
        "id": str(schedule.id),
        "user_id": str(schedule.user_id),
        "day_of_week": schedule.day_of_week,
        "start_time": schedule.start_time.strftime("%H:%M"),
        "end_time": schedule.end_time.strftime("%H:%M"),
        "is_active": schedule.is_active,
        "status": schedule.status,
        "shift_name": schedule.work_shift.name if schedule.work_shift else None,
        "auto_assigned": schedule.auto_assigned,
        "week_start_date": schedule.week_start_date.isoformat() if schedule.week_start_date else None,
    }


@router.delete("/{schedule_id}")
async def delete_schedule(
    schedule_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """
    Delete a schedule.
    - Admin: can delete any schedule within their organization.
    - Staff: can delete only their own schedule.
    """
    sched_uuid = UUID(schedule_id)

    if current_user.role in TENANT_ADMIN_ROLES:
        query = (
            select(StaffSchedule)
            .join(User, StaffSchedule.user_id == User.id)
            .where(
                StaffSchedule.id == sched_uuid,
                User.organization_id == current_user.organization_id,
            )
        )
    else:
        query = select(StaffSchedule).where(
            StaffSchedule.id == sched_uuid,
            StaffSchedule.user_id == current_user.id,
        )

    result = await db.execute(query)
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(status_code=404, detail="Không tìm thấy lịch làm")

    await db.delete(schedule)
    await db.commit()
    return {"message": "Đã xóa lịch làm"}


# ── Legacy Endpoints ─────────────────────────────────

@router.get("/check-on-shift/{user_id}")
async def check_on_shift(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Check if a staff member is currently on shift"""
    is_on_shift = await StaffScheduleService.is_staff_on_shift(
        db=db, user_id=UUID(user_id)
    )
    return {"is_on_shift": is_on_shift}


@router.delete("/admin/{schedule_id}")
async def delete_schedule_admin(
    schedule_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Delete any schedule (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ dành cho quản trị viên")
    
    from sqlalchemy import select
    from app.models.staff_schedule import StaffSchedule
    
    query = (
        select(StaffSchedule)
        .join(User, StaffSchedule.user_id == User.id)
        .where(StaffSchedule.id == UUID(schedule_id), User.organization_id == current_user.organization_id)
    )
    result = await db.execute(query)
    schedule = result.scalar_one_or_none()
    
    if not schedule:
        raise HTTPException(status_code=404, detail="Không tìm thấy lịch làm")
    
    await db.delete(schedule)
    await db.commit()
    return {"message": "Đã xóa lịch làm"}

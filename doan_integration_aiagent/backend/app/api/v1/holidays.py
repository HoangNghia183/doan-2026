"""Holiday API endpoints - Admin management of holidays"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel
from uuid import UUID
from datetime import date

from app.db.database import get_db
from app.core.auth import require_auth
from app.core.org_context import get_current_org_id
from app.services.holiday_service import HolidayService
from app.models import User
from app.models.user import TENANT_ADMIN_ROLES

router = APIRouter()


class HolidayCreate(BaseModel):
    """Request to create a holiday"""
    date: str  # "2026-01-01"
    name: str


class HolidayUpdate(BaseModel):
    """Request to update a holiday"""
    name: Optional[str] = None
    is_active: Optional[bool] = None


class HolidayResponse(BaseModel):
    """Holiday response"""
    id: str
    date: str
    name: str
    source: str
    is_active: bool
    
    class Config:
        from_attributes = True


class SyncRequest(BaseModel):
    """Request to sync holidays from Nager.Date"""
    country_code: str = "VN"
    year: Optional[int] = None


@router.get("/", response_model=List[HolidayResponse])
async def list_holidays(
    year: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """List all holidays for organization"""
    holidays = await HolidayService.get_holidays(db, org_id, year)
    
    return [
        HolidayResponse(
            id=str(h.id),
            date=h.date.isoformat(),
            name=h.name,
            source=h.source,
            is_active=h.is_active,
        )
        for h in holidays
    ]


@router.post("/sync")
async def sync_holidays(
    request: SyncRequest,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Sync holidays from Nager.Date API (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có thể đồng bộ ngày lễ")
    
    created = await HolidayService.sync_from_nager(
        db=db,
        organization_id=org_id,
        country_code=request.country_code,
        year=request.year,
    )
    
    return {
        "message": f"Đã đồng bộ {len(created)} ngày lễ mới",
        "count": len(created),
    }


@router.post("/", response_model=HolidayResponse)
async def create_holiday(
    request: HolidayCreate,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Create a manual holiday (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có thể tạo ngày lễ")
    
    try:
        holiday_date = date.fromisoformat(request.date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Định dạng ngày không hợp lệ. Dùng YYYY-MM-DD")
    
    holiday = await HolidayService.create_holiday(
        db=db,
        organization_id=org_id,
        holiday_date=holiday_date,
        name=request.name,
    )
    
    return HolidayResponse(
        id=str(holiday.id),
        date=holiday.date.isoformat(),
        name=holiday.name,
        source=holiday.source,
        is_active=holiday.is_active,
    )


@router.put("/{holiday_id}", response_model=HolidayResponse)
async def update_holiday(
    holiday_id: str,
    request: HolidayUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
    org_id: UUID = Depends(get_current_org_id),
):
    """Update a holiday (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có thể cập nhật ngày lễ")
    
    holiday = await HolidayService.update_holiday(
        db=db,
        holiday_id=UUID(holiday_id),
        organization_id=org_id,
        name=request.name,
        is_active=request.is_active,
    )
    
    if not holiday:
        raise HTTPException(status_code=404, detail="Không tìm thấy ngày lễ")
    
    return HolidayResponse(
        id=str(holiday.id),
        date=holiday.date.isoformat(),
        name=holiday.name,
        source=holiday.source,
        is_active=holiday.is_active,
    )


@router.delete("/{holiday_id}")
async def delete_holiday(
    holiday_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
    org_id: UUID = Depends(get_current_org_id),
):
    """Delete a holiday (admin only)"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Chỉ quản trị viên mới có thể xóa ngày lễ")
    
    deleted = await HolidayService.delete_holiday(db, UUID(holiday_id), org_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Không tìm thấy ngày lễ")
    
    return {"message": "Đã xóa ngày lễ"}

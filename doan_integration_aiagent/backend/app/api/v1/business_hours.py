"""Business Hours API Endpoints"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.core.auth import get_current_user, require_auth
from app.models import User
from app.schemas.business_hours import (
    BusinessHoursCreate,
    BusinessHoursUpdate,
    BusinessHoursResponse,
    AutoReplySet,
    AutoReplyResponse,
    BusinessStatusResponse,
)
from app.services.business_hours_service import business_hours_service


router = APIRouter(prefix="/business-hours", tags=["Business Hours"])


@router.post("", response_model=BusinessHoursResponse, status_code=status.HTTP_201_CREATED)
async def create_business_hours(
    data: BusinessHoursCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Create business hours for a day"""
    try:
        hours = await business_hours_service.create_business_hours(
            db=db,
            organization_id=org_id,
            day_of_week=data.day_of_week,
            start_time=data.start_time,
            end_time=data.end_time,
        )
        return hours
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("", response_model=List[BusinessHoursResponse])
async def list_business_hours(
    is_active: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """List all business hours"""
    hours = await business_hours_service.get_business_hours(
        db=db,
        organization_id=org_id,
        is_active=is_active,
    )
    return hours


@router.put("/{hours_id}", response_model=BusinessHoursResponse)
async def update_business_hours(
    hours_id: str,
    data: BusinessHoursUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Update business hours"""
    try:
        hours = await business_hours_service.update_business_hours(
            db=db,
            hours_id=hours_id,
            organization_id=org_id,
            start_time=data.start_time,
            end_time=data.end_time,
            is_active=data.is_active,
        )
        
        if not hours:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Business hours not found",
            )
        
        return hours
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{hours_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_business_hours(
    hours_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Delete business hours"""
    success = await business_hours_service.delete_business_hours(
        db=db,
        hours_id=hours_id,
        organization_id=org_id,
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business hours not found",
        )


@router.get("/status", response_model=BusinessStatusResponse)
async def get_business_status(
    timezone: str = Query("UTC", description="Timezone (e.g., 'Asia/Ho_Chi_Minh')"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Check if business is currently open"""
    is_open = await business_hours_service.is_business_hours_now(
        db=db,
        organization_id=org_id,
        timezone=timezone,
    )
    
    auto_reply = await business_hours_service.get_appropriate_auto_reply(
        db=db,
        organization_id=org_id,
        timezone=timezone,
    )
    
    return BusinessStatusResponse(
        is_open=is_open,
        auto_reply_message=auto_reply,
    )


# Auto-Reply Endpoints

@router.post("/auto-replies", response_model=AutoReplyResponse)
async def set_auto_reply(
    data: AutoReplySet,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """Set or update an auto-reply message"""
    auto_reply = await business_hours_service.set_auto_reply(
        db=db,
        organization_id=org_id,
        reply_type=data.type,
        message=data.message,
        is_active=data.is_active,
    )
    return auto_reply


@router.get("/auto-replies", response_model=List[AutoReplyResponse])
async def list_auto_replies(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auth),
):
    """List all auto-reply messages"""
    replies = await business_hours_service.get_auto_replies(
        db=db,
        organization_id=org_id,
    )
    return replies


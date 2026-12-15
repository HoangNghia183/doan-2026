"""Business Hours Schemas"""
from typing import Optional
from datetime import datetime, time
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.business_hours import AutoReplyType


class BusinessHoursCreate(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6, description="0=Sunday, 1=Monday, ..., 6=Saturday")
    start_time: time
    end_time: time


class BusinessHoursUpdate(BaseModel):
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    is_active: Optional[bool] = None


class BusinessHoursResponse(BaseModel):
    id: UUID
    organization_id: UUID
    day_of_week: int
    start_time: time
    end_time: time
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class AutoReplySet(BaseModel):
    type: AutoReplyType
    message: str = Field(..., min_length=1)
    is_active: bool = True


class AutoReplyResponse(BaseModel):
    id: UUID
    organization_id: UUID
    type: AutoReplyType
    message: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class BusinessStatusResponse(BaseModel):
    is_open: bool
    auto_reply_message: Optional[str] = None

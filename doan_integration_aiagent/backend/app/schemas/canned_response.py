"""Canned Response Schemas"""
from typing import Optional, List
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CannedResponseCreate(BaseModel):
    shortcut: str = Field(..., min_length=1, max_length=50, description="Shortcut trigger (e.g., '/hello')")
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    tags: List[str] = Field(default_factory=list)


class CannedResponseUpdate(BaseModel):
    shortcut: Optional[str] = Field(None, min_length=1, max_length=50)
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    content: Optional[str] = None
    tags: Optional[List[str]] = None
    is_active: Optional[bool] = None


class CannedResponseResponse(BaseModel):
    id: UUID
    organization_id: UUID
    shortcut: str
    title: str
    content: str
    tags: List[str]
    usage_count: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class CannedResponseSubstitutionRequest(BaseModel):
    variables: dict = Field(default_factory=dict, description="Variables to substitute (e.g., {'customer_name': 'John'})")


class CannedResponseSubstitutionResponse(BaseModel):
    content: str

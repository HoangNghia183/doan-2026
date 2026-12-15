"""Customer Schemas"""
from typing import Optional, Dict, List
from datetime import datetime
from uuid import UUID

from pydantic import AliasChoices, BaseModel, EmailStr, Field, field_validator


class CustomerCreate(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    name: Optional[str] = None
    external_id: Optional[str] = None
    metadata: Dict = Field(default_factory=dict)


class CustomerUpdate(BaseModel):
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    name: Optional[str] = None
    external_id: Optional[str] = None
    metadata: Optional[Dict] = None


class OrderResponse(BaseModel):
    id: UUID
    external_order_id: Optional[str]
    customer_id: UUID
    status: Optional[str]
    total_amount: Optional[float]
    subtotal: Optional[float] = None
    discount_amount: Optional[float] = None
    shipping_fee: Optional[float] = None
    currency: Optional[str] = None
    items: List = Field(default_factory=list)
    metadata: Dict = Field(default_factory=dict, validation_alias=AliasChoices("extra_data", "metadata"))
    created_at: datetime
    
    class Config:
        from_attributes = True


class CustomerResponse(BaseModel):
    id: UUID
    organization_id: UUID
    email: Optional[str]
    phone: Optional[str]
    name: Optional[str]
    external_id: Optional[str]
    metadata: Dict = Field(validation_alias=AliasChoices("extra_data", "metadata"))
    created_at: datetime
    updated_at: datetime = Field(validation_alias=AliasChoices("last_contact", "updated_at"))
    order_count: Optional[int] = None

    @field_validator("metadata", mode="before")
    @classmethod
    def default_metadata(cls, value):
        return {} if value is None else value
    
    class Config:
        from_attributes = True


class CustomerConversation(BaseModel):
    id: UUID
    status: str
    channel: str
    updated_at: datetime

    class Config:
        from_attributes = True


class CustomerDetailResponse(CustomerResponse):
    orders: List[OrderResponse] = Field(default_factory=list)
    conversations: List[CustomerConversation] = Field(default_factory=list)


class CustomerContextResponse(BaseModel):
    customer_name: str
    customer_email: Optional[str]
    customer_phone: Optional[str]
    total_orders: int
    recent_orders: List[Dict]

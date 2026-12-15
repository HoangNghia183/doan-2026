"""Schemas for Order Sync Configuration and related API responses"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Any, Dict, Literal
from uuid import UUID
from datetime import datetime


# ─────────────────────────────────────────────────────────────────────────────
# Config schemas
# ─────────────────────────────────────────────────────────────────────────────

class OrderFieldMappingItem(BaseModel):
    """Map an external JSON path to an internal extra_data key"""
    json_path: str = Field(..., description="Path in external JSON, e.g. 'shipping_address'")
    internal_key: str = Field(..., description="Key written into Order.extra_data")


class OrderSyncScheduleConfig(BaseModel):
    """Scheduler config for automatic order sync (mirrors product sync)"""
    enabled: bool = False
    type: Literal["interval", "cron"] = "interval"
    params: Dict[str, Any] = Field(
        default_factory=lambda: {"hours": 1},
        description=(
            "For interval: {'hours': 1} or {'minutes': 30}. "
            "For cron: {'hour': 2, 'minute': 0}"
        ),
    )


class SaveOrderSyncConfigRequest(BaseModel):
    """Request body to save/update order sync configuration"""
    api_url: str = Field(..., description="External API endpoint that returns order list")
    auth_type: Literal["none", "api_key", "bearer"] = "none"
    auth_header: Optional[str] = Field("Authorization", description="Header name for auth")
    auth_value: Optional[str] = Field(None, description="API key or Bearer token value")

    # JSON path configuration
    orders_path: Optional[str] = Field("", description="Path to orders array, e.g. 'data.orders'")
    order_id_path: str = Field("id", description="Path to unique order ID")
    customer_identifier_path: str = Field(
        "customer.email",
        description="Path to customer identifier (email / phone / external_id)",
    )
    customer_identifier_type: Literal["email", "phone", "external_id"] = Field(
        "email",
        description="What the customer_identifier_path resolves to",
    )
    status_path: str = Field("status", description="Path to order status string")
    total_amount_path: Optional[str] = Field("total", description="Path to order total")
    items_path: Optional[str] = Field("items", description="Path to order items array")
    order_date_path: Optional[str] = Field("created_at", description="Path to order date")

    # Extended field mappings → extra_data
    field_mappings: List[OrderFieldMappingItem] = Field(default_factory=list)
    mappings: Optional[Dict[str, Any]] = None

    # Scheduler
    schedule: Optional[OrderSyncScheduleConfig] = None

    # Observability
    alert_webhook_url: Optional[str] = Field(
        None, description="URL to POST alert when consecutive failures threshold reached"
    )


class TestOrderConnectionRequest(BaseModel):
    """Request to test the external order API connection"""
    api_url: str
    auth_type: Literal["none", "api_key", "bearer"] = "none"
    auth_header: Optional[str] = "Authorization"
    auth_value: Optional[str] = None
    orders_path: Optional[str] = ""


class ExtractedOrderPath(BaseModel):
    """Extracted field path from sample order JSON"""
    path: str
    value: Any
    value_type: str
    sample_value: Optional[str] = None


class TestOrderConnectionResponse(BaseModel):
    """Response from test order connection"""
    success: bool
    sample_order: Optional[dict] = None
    extracted_paths: List[ExtractedOrderPath] = Field(default_factory=list)
    total_orders: Optional[int] = None
    error: Optional[str] = None


# ─────────────────────────────────────────────────────────────────────────────
# Sync trigger / history
# ─────────────────────────────────────────────────────────────────────────────

class OrderSyncTriggerResponse(BaseModel):
    """Response from POST /order-sync/sync"""
    success: bool
    created: int = 0
    updated: int = 0
    errors: int = 0
    dry_run: bool = False
    message: str


class OrderSyncHistoryItem(BaseModel):
    """One sync history entry"""
    id: UUID
    level: str
    message: str
    created_at: datetime
    created: int = 0
    updated: int = 0
    errors: int = 0
    triggered_by: str = "scheduled"

    class Config:
        from_attributes = True


class OrderSyncHistoryResponse(BaseModel):
    """Paginated sync history"""
    items: List[OrderSyncHistoryItem]
    total: int


# ─────────────────────────────────────────────────────────────────────────────
# Order read schemas (for tool layer / chat context)
# ─────────────────────────────────────────────────────────────────────────────

class OrderRead(BaseModel):
    """Order representation for API responses and agent tools"""
    id: UUID
    organization_id: UUID
    customer_id: Optional[UUID] = None
    external_order_id: str
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    status: Optional[str] = None
    total_amount: Optional[str] = None
    subtotal: Optional[str] = None
    discount_amount: Optional[str] = None
    shipping_fee: Optional[str] = None
    currency: Optional[str] = None
    payment_status: Optional[str] = None
    cancellation_reason: Optional[str] = None
    items: List[Any] = Field(default_factory=list)
    extra_data: Dict[str, Any] = Field(default_factory=dict)
    order_date: Optional[datetime] = None
    synced_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    @field_validator("items", "extra_data", mode="before")
    @classmethod
    def missing_json(cls, value, info):
        if value is None:
            return [] if info.field_name == "items" else {}
        return value

    class Config:
        from_attributes = True


class OrderStatusUpdateRequest(BaseModel):
    """Request to update an order's status (confirm / cancel)"""
    new_status: str = Field(..., description="New status string, e.g. 'confirmed', 'cancelled'")
    reason: Optional[str] = Field(None, max_length=500, description="Customer-visible reason for cancellation")

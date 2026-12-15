"""Schemas for Product Sync Configuration"""
from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict, Literal
from uuid import UUID
from datetime import datetime


class ProductSyncConfig(BaseModel):
    """Configuration for syncing products from external API"""
    api_url: str = Field(..., description="URL to fetch products")
    auth_type: Literal["none", "api_key", "bearer"] = "none"
    auth_header: Optional[str] = Field("Authorization", description="Header name for auth")
    auth_value: Optional[str] = Field(None, description="API key or Bearer token value")
    products_path: Optional[str] = Field("", description="JSON path to products array, e.g., 'data.products'")
    product_id_path: str = Field("id", description="JSON path to product unique ID")
    # Legacy path-based fields (kept for backward compat)
    product_name_path: Optional[str] = Field("name", description="JSON path to product name (legacy)")
    product_description_path: Optional[str] = Field("description", description="JSON path to product description (legacy)")
    product_images_path: Optional[str] = Field("images", description="JSON path to product images (legacy)")
    image_url_extract_mode: Literal["auto", "array", "string"] = Field(
        "auto",
        description="How to parse image URL value from product_images_path",
    )
    image_url_delimiters: Optional[str] = Field(
        ",;|",
        description="Extra delimiters for splitting image URL string values",
    )
    image_object_url_path: Optional[str] = Field(
        "",
        description="Relative path inside object image field to locate URL value",
    )
    image_array_item_url_path: Optional[str] = Field(
        "",
        description="Relative path inside each array item to locate URL value",
    )
    # Legacy EAV mappings (deprecated, kept for backward compat)
    field_mappings: List["FieldMappingItem"] = Field(default_factory=list)
    # NEW: 7-group canonical mappings
    mappings: Dict[str, Any] = Field(
        default_factory=dict,
        description="7-group canonical mapping: search, category, variants, pricing, detail, reviews, media",
    )

    class Config:
        from_attributes = True


class FieldMappingItem(BaseModel):
    """Mapping between JSON path and field definition"""
    json_path: str = Field(..., description="Path in JSON, e.g., 'price' or 'inventory.quantity'")
    field_definition_id: Optional[UUID] = Field(None, description="Link to existing field definition")
    # For creating new field definition on save
    create_new_field: bool = False
    new_field_label: Optional[str] = None
    new_field_type: Optional[str] = None  # TEXT, NUMBER, SELECT, etc.


class TestConnectionRequest(BaseModel):
    """Request to test API connection"""
    api_url: str
    auth_type: Literal["none", "api_key", "bearer"] = "none"
    auth_header: Optional[str] = "Authorization"
    auth_value: Optional[str] = None
    products_path: Optional[str] = ""
    detail_api_url: Optional[str] = None
    detail_path: Optional[str] = ""
    detail_enabled: bool = False
    detail_id_path: Optional[str] = None


class ExtractedPath(BaseModel):
    """Extracted field path from JSON"""
    path: str
    value: Any
    value_type: str  # string, number, boolean, array, object
    sample_value: Optional[str] = None


class TestConnectionResponse(BaseModel):
    """Response from test connection"""
    success: bool
    sample_product: Optional[dict] = None
    detail_sample: Optional[dict] = None
    merged_sample: Optional[dict] = None
    extracted_paths: List[ExtractedPath] = Field(default_factory=list)
    total_products: Optional[int] = None
    error: Optional[str] = None


class ScheduleConfig(BaseModel):
    """Scheduler configuration for automatic product sync"""
    enabled: bool = False
    type: Literal["interval", "cron"] = "interval"
    params: Dict[str, Any] = Field(
        default_factory=lambda: {"hours": 1},
        description=(
            "For interval: {'hours': 1} or {'minutes': 30}. "
            "For cron: {'hour': 2, 'minute': 0} or {'day_of_week': 'mon,wed', 'hour': 3}"
        ),
    )


class SaveConfigRequest(BaseModel):
    """Request to save sync configuration"""
    api_url: str
    auth_type: Literal["none", "api_key", "bearer"] = "none"
    auth_header: Optional[str] = "Authorization"
    auth_value: Optional[str] = None
    products_path: Optional[str] = ""
    product_id_path: str = "id"
    # Optional detail-by-id enrichment (same auth as list)
    detail_api_url: Optional[str] = Field(
        None,
        description="Template URL with {id} placeholder, e.g. https://api.example.com/products/{id}",
    )
    detail_path: Optional[str] = Field(
        "",
        description="JSON path to product object inside detail response, e.g. data",
    )
    detail_enabled: bool = False
    detail_id_path: Optional[str] = Field(
        None,
        description="Path to id on list item; defaults to product_id_path when omitted",
    )
    detail_timeout_sec: float = Field(30.0, ge=5.0, le=120.0)
    detail_rate_limit_rps: float = Field(2.0, ge=0.0, le=100.0)
    detail_concurrency: int = Field(3, ge=1, le=20)
    detail_retry_max: int = Field(3, ge=0, le=10)
    # JMESPath overrides evaluated on detail payload only (optional)
    mappings_detail: Optional[Dict[str, Any]] = Field(
        None,
        description="Same group shape as mappings; expressions run against detail JSON only",
    )
    # Legacy path-based fields
    product_name_path: Optional[str] = "name"
    product_description_path: Optional[str] = "description"
    product_images_path: Optional[str] = "images"
    image_url_extract_mode: Literal["auto", "array", "string"] = "auto"
    image_url_delimiters: Optional[str] = ",;|"
    image_object_url_path: Optional[str] = ""
    image_array_item_url_path: Optional[str] = ""
    # Legacy EAV mappings (deprecated)
    field_mappings: List[FieldMappingItem] = Field(default_factory=list)
    # NEW: 7-group canonical mappings
    mappings: Dict[str, Any] = Field(default_factory=dict)
    schedule: Optional[ScheduleConfig] = None
    # Webhook security for inbound events
    webhook_secret: Optional[str] = Field(None, description="Secret for X-Webhook-Secret header verification")
    use_hmac: bool = Field(False, description="Use HMAC-SHA256 for webhook signature verification")
    # Resilience / observability settings
    alert_webhook_url: Optional[str] = Field(None, description="URL to POST alert when sync_failed is triggered")
    supports_delta: bool = Field(False, description="Whether external API supports updated_since for delta sync")


class ValidateMappingRequest(BaseModel):
    """Optional live API sample for validation preview (same shape as test connection)."""

    api_url: Optional[str] = None
    auth_type: Literal["none", "api_key", "bearer"] = "none"
    auth_header: Optional[str] = "Authorization"
    auth_value: Optional[str] = None
    products_path: Optional[str] = ""


class SyncTriggerResponse(BaseModel):
    """Response from sync trigger"""
    success: bool
    created: int = 0
    updated: int = 0
    errors: int = 0
    deactivated: int = 0
    dry_run: bool = False
    message: str
    queued: bool = False
    job_id: Optional[str] = None


class SyncHistoryItem(BaseModel):
    """One sync history entry from SystemLog"""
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


class SyncHistoryResponse(BaseModel):
    """List of sync history items"""
    items: List[SyncHistoryItem]
    total: int


# Update forward references
ProductSyncConfig.model_rebuild()

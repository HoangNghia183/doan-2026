"""
Organization Settings API Endpoints
=============================================
Author: Agent
Create date: 26/01/2026
Description: Manage organization widget and general settings
=============================================
"""
import re
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import AnyHttpUrl, BaseModel, Field, field_validator
from typing import Optional, List

from app.db.database import get_db
from app.core.auth import require_auth
from app.core.org_context import get_current_org
from app.models import User, Organization
from app.models.user import TENANT_ADMIN_ROLES

router = APIRouter()


# =============================================
# Request/Response Schemas
# =============================================

class CustomCommand(BaseModel):
    """Custom slash command for quick messages"""
    name: str  # e.g., "/privacy"
    label: str  # e.g., "Chính sách bảo mật"
    message: str  # Message to send when command is used


class WidgetTheme(BaseModel):
    """Visual theming options for the chat widget"""
    primary_color: str = "#0D47A1"
    background_theme: str = "default"  # default | gradient-blue | gradient-green | dark | minimal
    font_family: str = "system"        # system | manrope | inter | roboto
    border_radius: str = "rounded"     # sharp | rounded | pill
    animation: str = "slide"           # none | slide | bounce | fade
    # Message bubble colors
    ai_bubble_bg: str = "#ffffff"
    ai_bubble_text: str = "#1e293b"
    customer_bubble_bg: str = ""       # empty = use primary_color
    customer_bubble_text: str = "#ffffff"
    staff_bubble_bg: str = "#eff6ff"
    staff_bubble_text: str = "#1e40af"


class WidgetSettings(BaseModel):
    """Widget configuration settings"""
    welcome_message: Optional[str] = None
    placeholder_text: Optional[str] = None
    custom_commands: List[CustomCommand] = []
    theme: Optional[WidgetTheme] = None


class OrganizationSettings(BaseModel):
    """Full organization settings"""
    widget: WidgetSettings = WidgetSettings()


class OrganizationInfo(BaseModel):
    """Organization basic information"""
    id: str
    name: str
    slug: str
    created_at: str
    updated_at: str


class OrganizationUpdate(BaseModel):
    """Schema for updating organization info"""
    name: Optional[str] = None
    slug: Optional[str] = None


class WidgetSettingsWithOrg(BaseModel):
    """Widget settings with organization information"""
    organization: OrganizationInfo
    widget_settings: WidgetSettings


class ProactiveChatPublic(BaseModel):
    """Proactive open + timing (mirrors org.settings.proactive_chat, safe for embed)."""
    enabled: bool = False
    delay_seconds: int = 30
    # Effective greeting text: prefers widget welcome_message, then stored proactive greeting
    greeting_message: Optional[str] = None


class WidgetSettingsResponse(BaseModel):
    """Public widget settings response (for widget to fetch)"""
    org_name: str
    org_slug: Optional[str] = None
    welcome_message: Optional[str] = None
    placeholder_text: Optional[str] = None
    custom_commands: List[CustomCommand] = []
    theme: Optional[WidgetTheme] = None
    proactive_chat: Optional[ProactiveChatPublic] = None


# =============================================
# Helper Functions
# =============================================

_DEPRECATED_WIDGET_KEYS = frozenset({
    "escalate_command_enabled",
    "escalate_command_name",
    "min_messages_before_escalate",
    "show_escalate_button",
})


def get_default_widget_settings() -> dict:
    """Get default widget settings"""
    return {
        "welcome_message": None,
        "placeholder_text": "Nhập tin nhắn hoặc / để xem lệnh...",
        "custom_commands": [],
        "theme": None,
    }


def merge_widget_settings(stored: dict) -> dict:
    """Merge stored settings with defaults (drops deprecated keys)."""
    defaults = get_default_widget_settings()
    if not stored:
        return defaults
    cleaned = {k: v for k, v in stored.items() if k not in _DEPRECATED_WIDGET_KEYS}
    return {**defaults, **cleaned}


def build_proactive_chat_public(org_settings: dict) -> ProactiveChatPublic:
    """Proactive payload for closed-widget teaser (kept separate from first in-chat greeting)."""
    raw = org_settings.get("proactive_chat") if isinstance(org_settings.get("proactive_chat"), dict) else {}
    legacy_g = raw.get("greeting_message")
    legacy_str = legacy_g.strip() if isinstance(legacy_g, str) else None
    try:
        delay = int(raw.get("delay_seconds", 30))
    except (TypeError, ValueError):
        delay = 30
    delay = max(5, min(600, delay))
    return ProactiveChatPublic(
        enabled=bool(raw.get("enabled", False)),
        delay_seconds=delay,
        greeting_message=legacy_str,
    )


# =============================================
# Admin Endpoints (Require Auth)
# =============================================

@router.get("/widget", response_model=WidgetSettingsWithOrg)
async def get_widget_settings(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """
    Get widget settings with organization information.
    
    Admin can specify organization via X-Organization-Id header.
    """
    # Check permission: only Admin can access
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can access settings"
        )
    
    settings = org.settings or {}
    widget_settings = merge_widget_settings(settings.get("widget", {}))
    
    # Prepare organization info
    org_info = OrganizationInfo(
        id=str(org.id),
        name=org.name,
        slug=org.slug,
        created_at=org.created_at.isoformat(),
        updated_at=org.updated_at.isoformat()
    )
    
    return WidgetSettingsWithOrg(
        organization=org_info,
        widget_settings=WidgetSettings(**widget_settings)
    )


@router.put("/widget", response_model=WidgetSettings)
async def update_widget_settings(
    settings: WidgetSettings,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """
    Update widget settings for the organization.
    
    Admin can specify organization via X-Organization-Id header.
    """
    # Check permission: only Admin can update
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update settings"
        )
    
    # Create a new dict to ensure SQLAlchemy detects the change
    current_settings = dict(org.settings) if org.settings else {}
    current_settings["widget"] = settings.model_dump()
    
    # Assign the new dict (this triggers SQLAlchemy's change detection)
    org.settings = current_settings
    
    # Mark as modified for extra safety
    from sqlalchemy.orm.attributes import flag_modified
    flag_modified(org, "settings")
    
    # Commit the changes
    await db.commit()
    await db.refresh(org)
    
    return settings


@router.put("/organization", response_model=OrganizationInfo)
async def update_organization(
    update_data: OrganizationUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """
    Update organization info (name, slug).
    
    Admin only.
    """
    # Check permission: only Admin can update
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update organization"
        )
    
    # If updating slug, check uniqueness
    if update_data.slug and update_data.slug != org.slug:
        from sqlalchemy import select
        existing = await db.execute(
            select(Organization).where(Organization.slug == update_data.slug)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Slug already exists. Please choose a different slug."
            )
        org.slug = update_data.slug
    
    # Update name if provided
    if update_data.name:
        org.name = update_data.name
    
    await db.commit()
    await db.refresh(org)
    
    return OrganizationInfo(
        id=str(org.id),
        name=org.name,
        slug=org.slug,
        created_at=org.created_at.isoformat(),
        updated_at=org.updated_at.isoformat()
    )


# =============================================
# Generic settings blob (org-level override management)
# =============================================

class GenericSettingsResponse(BaseModel):
    settings: dict


class GenericSettingsUpdate(BaseModel):
    settings: dict


class LookupIntegrationConfig(BaseModel):
    enabled: bool = False
    website_origin: str = Field("", max_length=255)
    session_endpoint: str = Field("", max_length=255)
    commerce_endpoint: str = Field("", max_length=255)

    @field_validator("website_origin")
    @classmethod
    def validate_website_origin(cls, value: str) -> str:
        value = value.strip()
        if not value:
            return ""
        try:
            url = urlsplit(value)
            port = url.port
        except ValueError as exc:
            raise ValueError("Tên miền website không hợp lệ.") from exc
        if (
            url.scheme not in ("http", "https") or not url.hostname or url.username is not None
            or url.path not in ("", "/") or url.query or url.fragment or port == 0
            or re.search(r"[\\\s?#]", value)
        ):
            raise ValueError("Nhập origin website, ví dụ https://shop.example.com.")
        return str(AnyHttpUrl(value)).rstrip("/")

    @field_validator("session_endpoint", "commerce_endpoint")
    @classmethod
    def validate_same_origin_endpoint(cls, value: str) -> str:
        value = value.strip()
        if value and (
            not re.fullmatch(r"/[a-zA-Z0-9/_~.-]+", value)
            or "//" in value or any(part in (".", "..") for part in value.split("/"))
        ):
            raise ValueError("Nhập đường dẫn cùng nguồn, ví dụ /api/shop/me.")
        return value


class LookupIntegrationResponse(LookupIntegrationConfig):
    organization_id: str
    organization_name: str
    organization_slug: str


class ProactiveChatUpdate(BaseModel):
    enabled: bool = False
    delay_seconds: int = 30
    greeting_message: Optional[str] = None


@router.get("", response_model=GenericSettingsResponse)
async def get_org_settings(
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Return the raw org.settings JSON blob."""
    return GenericSettingsResponse(settings=org.settings or {})


@router.get("/lookup-integration", response_model=LookupIntegrationResponse)
async def get_lookup_integration(
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Only admins can view the lookup integration")
    tenant_settings = org.settings or {}
    integration = tenant_settings.get("lookup_integration")
    config = LookupIntegrationConfig.model_validate(integration if isinstance(integration, dict) else {})
    return LookupIntegrationResponse(
        **config.model_copy(update={"enabled": tenant_settings.get("storefront_checkout") is True}).model_dump(),
        organization_id=str(org.id), organization_name=org.name, organization_slug=org.slug,
    )


@router.put("/lookup-integration", response_model=LookupIntegrationResponse)
async def update_lookup_integration(
    config: LookupIntegrationConfig,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="Only admins can update the lookup integration")
    if config.enabled and not (config.website_origin and config.session_endpoint and config.commerce_endpoint):
        raise HTTPException(status_code=422, detail="Cần nhập website và hai đường dẫn API trước khi bật tích hợp.")
    tenant_settings = dict(org.settings or {})
    tenant_settings["lookup_integration"] = config.model_dump(exclude={"enabled"})
    tenant_settings["storefront_checkout"] = config.enabled
    org.settings = tenant_settings
    await db.commit()
    return LookupIntegrationResponse(
        **config.model_dump(), organization_id=str(org.id), organization_name=org.name, organization_slug=org.slug,
    )


@router.put("", response_model=GenericSettingsResponse)
async def update_org_settings(
    body: GenericSettingsUpdate,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Replace org.settings with the provided dict."""
    if current_user.role not in TENANT_ADMIN_ROLES and any(
        (org.settings or {}).get(key) != body.settings.get(key)
        for key in ("storefront_checkout", "lookup_integration")
    ):
        raise HTTPException(status_code=403, detail="Only admins can change the storefront lookup integration")
    org.settings = body.settings
    await db.commit()
    await db.refresh(org)
    return GenericSettingsResponse(settings=org.settings or {})


@router.put("/proactive", response_model=GenericSettingsResponse)
async def update_proactive_chat_settings(
    body: ProactiveChatUpdate,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Update only proactive_chat settings while preserving other org.settings keys."""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update settings",
        )

    try:
        delay = int(body.delay_seconds)
    except (TypeError, ValueError):
        delay = 30
    delay = max(5, min(600, delay))

    current_settings = dict(org.settings) if org.settings else {}
    current_settings["proactive_chat"] = {
        "enabled": bool(body.enabled),
        "delay_seconds": delay,
        "greeting_message": (body.greeting_message or "").strip() or None,
    }

    org.settings = current_settings
    await db.commit()
    await db.refresh(org)
    return GenericSettingsResponse(settings=org.settings or {})


# =============================================
# Public Endpoints (For Widget - No Auth)
# =============================================

@router.get("/widget/public/{org_identifier}", response_model=WidgetSettingsResponse)
async def get_public_widget_settings(
    org_identifier: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get public widget settings by organization ID or slug (no auth required)
    
    This endpoint is used by the chat widget to fetch configuration.
    Supports both UUID (org_id) and slug lookup.
    """
    from sqlalchemy import select, or_
    import uuid as uuid_module
    
    # Try to determine if it's a UUID or slug
    is_uuid = False
    try:
        uuid_module.UUID(org_identifier)
        is_uuid = True
    except ValueError:
        pass
    
    # Build query to match by id or slug
    if is_uuid:
        result = await db.execute(
            select(Organization).where(
                or_(
                    Organization.id == org_identifier,
                    Organization.slug == org_identifier
                )
            )
        )
    else:
        result = await db.execute(
            select(Organization).where(Organization.slug == org_identifier)
        )
    
    org = result.scalar_one_or_none()
    
    if not org:
        # Return defaults if org not found
        defaults = get_default_widget_settings()
        return WidgetSettingsResponse(
            org_name="AI Assistant",
            org_slug=None,
            proactive_chat=ProactiveChatPublic(),
            **defaults,
        )

    settings = org.settings or {}
    widget_settings = merge_widget_settings(settings.get("widget", {}))
    proactive = build_proactive_chat_public(settings)

    return WidgetSettingsResponse(
        org_name=org.name,
        org_slug=org.slug,
        proactive_chat=proactive,
        **widget_settings,
    )

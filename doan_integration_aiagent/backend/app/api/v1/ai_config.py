"""
AI Configuration API Endpoints
=============================================
Author: Agent
Create date: 01/02/2026
Description: Manage AI provider configuration (API keys, base URLs, provider settings)
=============================================
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm.attributes import flag_modified

from app.db.database import get_db
from app.core.auth import require_auth
from app.core.org_context import get_current_org
from app.models import User, Organization, ApiKey
from app.models.user import TENANT_ADMIN_ROLES
from app.models.api_usage import AIProvider
from app.core.security import api_key_encryption
from app.utils.openai_compat_url import normalize_openai_sdk_base_url
from app.utils.openai_httpx import get_shared_openai_compatible_http_client
from app.utils.external_ai_providers import EXTERNAL_AI_PROVIDERS

router = APIRouter()


# =============================================
# Request/Response Schemas
# =============================================

class ProviderConfig(BaseModel):
    """Configuration for a single AI provider"""
    provider: str  # openai, gemini, deepseek
    api_key: Optional[str] = None  # Only for update, masked on read
    base_url: Optional[str] = None  # Custom base URL (proxy), null = use default
    is_enabled: bool = True
    is_primary: bool = False  # Primary for chat
    is_primary_embedding: bool = False  # Primary for embedding


class AIConfigResponse(BaseModel):
    """AI configuration response"""
    providers: List[dict]
    primary_chat_provider: Optional[str] = None
    primary_embedding_provider: Optional[str] = None
    fallback_order: List[str] = ["gemini", "deepseek", "openai"]


class AIConfigUpdate(BaseModel):
    """Update AI configuration"""
    provider: str  # Which provider to update
    api_key: Optional[str] = None  # New API key (if changing)
    base_url: Optional[str] = None  # Custom base URL
    is_enabled: bool = True
    is_primary: bool = False
    is_primary_embedding: bool = False


class ProviderTestRequest(BaseModel):
    """Test provider connection"""
    provider: str
    api_key: Optional[str] = None  # Use stored if not provided
    base_url: Optional[str] = None
    key_id: Optional[UUID] = None


class ProviderTestResponse(BaseModel):
    """Provider test result"""
    success: bool
    message: str
    provider: str


# =============================================
# Default URLs for providers
# =============================================

DEFAULT_PROVIDER_URLS = {
    "openai": None,  # OpenAI SDK uses default
    "gemini": None,  # google.generativeai uses default
    "deepseek": "https://api.deepseek.com/v1",
}


# =============================================
# Helper Functions
# =============================================

def get_default_ai_settings() -> dict:
    """Get default AI settings"""
    return {
        "primary_chat_provider": "gemini",
        "primary_embedding_provider": "gemini",
        "fallback_order": ["gemini", "deepseek", "openai"],
        "prompt_similarity_threshold": 0.45,  # Threshold for matching assistant prompts
        "providers": {
            "openai": {"base_url": None, "is_enabled": True},
            "gemini": {"base_url": None, "is_enabled": True},
            "deepseek": {"base_url": None, "is_enabled": True},
        }
    }



def mask_api_key(key: str) -> str:
    """Mask API key for display"""
    if not key or len(key) < 8:
        return "***"
    return f"{key[:4]}...{key[-4:]}"


async def get_provider_keys(db: AsyncSession, org_id) -> dict:
    """Get all API keys for organization grouped by provider"""
    result = await db.execute(
        select(ApiKey).where(
            ApiKey.organization_id == org_id,
            ApiKey.is_active == True
        )
    )
    keys = result.scalars().all()
    
    provider_keys = {}
    for key in keys:
        provider = key.provider.value if hasattr(key.provider, 'value') else str(key.provider)
        provider_keys[provider] = {
            "id": str(key.id),
            "display_name": key.display_name,
            "key_masked": mask_api_key(key.key_encrypted),
            "is_primary": key.is_primary,
            "has_key": bool(key.key_encrypted),
        }
    
    return provider_keys


# =============================================
# API Endpoints
# =============================================

@router.get("", response_model=AIConfigResponse)
async def get_ai_config(
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """
    Get AI configuration for the organization.
    Returns provider settings, API key status (masked), and configuration.
    """
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can access AI configuration"
        )
    
    # Get AI settings from org settings
    org_settings = org.settings or {}
    ai_settings = org_settings.get("ai", get_default_ai_settings())
    
    # Merge with defaults
    defaults = get_default_ai_settings()
    for key in defaults:
        if key not in ai_settings:
            ai_settings[key] = defaults[key]
    
    # Get API keys
    provider_keys = await get_provider_keys(db, org.id)
    
    # Build provider list
    providers = []
    for provider_name in ["gemini", "deepseek", "openai"]:
        provider_settings = ai_settings.get("providers", {}).get(provider_name, {})
        key_info = provider_keys.get(provider_name, {})
        
        providers.append({
            "provider": provider_name,
            "base_url": provider_settings.get("base_url"),
            "default_url": DEFAULT_PROVIDER_URLS.get(provider_name),
            "is_enabled": provider_settings.get("is_enabled", True),
            "has_api_key": key_info.get("has_key", False),
            "api_key_masked": key_info.get("key_masked", "Not set"),
            "is_primary": ai_settings.get("primary_chat_provider") == provider_name,
            "is_primary_embedding": ai_settings.get("primary_embedding_provider") == provider_name,
        })
    
    return AIConfigResponse(
        providers=providers,
        primary_chat_provider=ai_settings.get("primary_chat_provider"),
        primary_embedding_provider=ai_settings.get("primary_embedding_provider"),
        fallback_order=ai_settings.get("fallback_order", ["gemini", "deepseek", "openai"]),
    )


@router.put("/provider")
async def update_provider_config(
    config: AIConfigUpdate,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """
    Update configuration for a specific provider.
    Can update API key, base URL, and primary status.
    """
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update AI configuration"
        )
    
    # Validate provider
    valid_providers = ["openai", "gemini", "deepseek"]
    if config.provider not in valid_providers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid provider. Must be one of: {', '.join(valid_providers)}"
        )
    
    # Get current AI settings
    org_settings = dict(org.settings) if org.settings else {}
    ai_settings = org_settings.get("ai", get_default_ai_settings())
    
    # Initialize providers if not exists
    if "providers" not in ai_settings:
        ai_settings["providers"] = {}
    if config.provider not in ai_settings["providers"]:
        ai_settings["providers"][config.provider] = {}
    
    # Update provider settings
    ai_settings["providers"][config.provider]["base_url"] = config.base_url
    ai_settings["providers"][config.provider]["is_enabled"] = config.is_enabled
    
    # Update primary status
    if config.is_primary:
        ai_settings["primary_chat_provider"] = config.provider
    if config.is_primary_embedding:
        ai_settings["primary_embedding_provider"] = config.provider
    
    # Update API key if provided
    if config.api_key:
        # Get provider enum
        try:
            provider_enum = AIProvider(config.provider)
        except ValueError:
            provider_enum = AIProvider.OPENAI  # fallback
        
        # Check if key exists for this provider
        result = await db.execute(
            select(ApiKey).where(
                ApiKey.organization_id == org.id,
                ApiKey.provider == provider_enum
            )
        )
        existing_key = result.scalar_one_or_none()
        
        if existing_key:
            # Update existing key (encrypt before storing)
            existing_key.key_encrypted = api_key_encryption.encrypt(config.api_key)
            existing_key.is_active = True
        else:
            # Create new key (encrypt before storing)
            new_key = ApiKey(
                organization_id=org.id,
                provider=provider_enum,
                display_name=f"{config.provider.title()} API Key",
                key_encrypted=api_key_encryption.encrypt(config.api_key),
                is_active=True,
                is_primary=config.is_primary,
            )
            db.add(new_key)
    
    # Save settings
    org_settings["ai"] = ai_settings
    org.settings = org_settings
    flag_modified(org, "settings")
    
    await db.commit()
    await db.refresh(org)
    
    return {"success": True, "message": f"Updated {config.provider} configuration"}


@router.post("/test", response_model=ProviderTestResponse)
async def test_provider(
    request: ProviderTestRequest,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """
    Test connection to a provider.
    Uses provided API key or falls back to stored key.
    """
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can test providers"
        )
    
    # Get API key
    api_key = request.api_key
    key_record = None
    if request.key_id or not api_key:
        # Get stored key
        try:
            provider_enum = AIProvider(request.provider)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid provider"
            )
        
        query = select(ApiKey).where(ApiKey.organization_id == org.id, ApiKey.provider == provider_enum)
        if request.key_id:
            query = query.where(ApiKey.id == request.key_id)
        else:
            query = query.where(ApiKey.is_active.is_(True)).limit(1)
        result = await db.execute(query)
        key_record = result.scalar_one_or_none()
        if request.key_id and key_record is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy khóa API trong tenant.")
        if key_record:
            # Decrypt API key with fallback to plain text
            from app.core.security import api_key_encryption
            try:
                api_key = api_key_encryption.decrypt(key_record.key_encrypted)
            except Exception:
                api_key = key_record.key_encrypted
    
    if not api_key:
        return ProviderTestResponse(
            success=False,
            message="No API key found for this provider",
            provider=request.provider
        )
    
    # Get base URL from request or settings
    base_url = key_record.base_url if request.key_id and key_record else request.base_url
    if not base_url and not request.key_id:
        org_settings = org.settings or {}
        ai_settings = org_settings.get("ai", {})
        providers = ai_settings.get("providers", {})
        base_url = providers.get(request.provider, {}).get("base_url")
    
    # Test connection
    try:
        if request.provider == "openai":
            from openai import AsyncOpenAI
            client = AsyncOpenAI(
                api_key=api_key,
                base_url=normalize_openai_sdk_base_url(base_url),
                http_client=get_shared_openai_compatible_http_client(),
            )
            await client.models.list()
            
        elif request.provider == "gemini":
            import google.generativeai as genai
            if base_url:
                genai.configure(
                    api_key=api_key,
                    transport='rest',
                    client_options={'api_endpoint': base_url}
                )
            else:
                genai.configure(api_key=api_key)
            # Simple test - list models
            list(genai.list_models())
            
        elif request.provider == "deepseek":
            from openai import AsyncOpenAI
            _ds = normalize_openai_sdk_base_url(base_url) if base_url else None
            client = AsyncOpenAI(
                api_key=api_key,
                base_url=_ds or "https://api.deepseek.com/v1",
                http_client=get_shared_openai_compatible_http_client(),
            )
            await client.models.list()
        elif request.provider in EXTERNAL_AI_PROVIDERS:
            from app.api.v1.models import ValidateModelRequest, _fetch_available_models, validate_model

            if key_record and key_record.model_name:
                validated = await validate_model(ValidateModelRequest(
                    provider=request.provider, api_key=api_key, base_url=base_url,
                    model_name=key_record.model_name, test_type="embedding" if key_record.model_type == 2 else "chat",
                ))
                if not validated.success:
                    return ProviderTestResponse(success=False, message=validated.message, provider=request.provider)
            else:
                available = await _fetch_available_models(request.provider, api_key, base_url)
                if available.error:
                    return ProviderTestResponse(success=False, message=available.error, provider=request.provider)
        else:
            return ProviderTestResponse(success=False, message="Nhà cung cấp không được hỗ trợ.", provider=request.provider)
        
        return ProviderTestResponse(
            success=True,
            message=f"Successfully connected to {request.provider}",
            provider=request.provider
        )
        
    except Exception as e:
        return ProviderTestResponse(
            success=False,
            message=f"Connection failed: {str(e).replace(api_key, '[redacted]')}",
            provider=request.provider
        )


@router.put("/fallback-order")
async def update_fallback_order(
    order: List[str],
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Update provider fallback order"""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update AI configuration"
        )
    
    # Validate order
    valid_providers = {"openai", "gemini", "deepseek"}
    if set(order) != valid_providers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order must contain exactly: openai, gemini, deepseek"
        )
    
    # Update settings
    org_settings = dict(org.settings) if org.settings else {}
    ai_settings = org_settings.get("ai", get_default_ai_settings())
    ai_settings["fallback_order"] = order
    
    org_settings["ai"] = ai_settings
    org.settings = org_settings
    flag_modified(org, "settings")
    
    await db.commit()
    
    return {"success": True, "fallback_order": order}


class PromptSettingsUpdate(BaseModel):
    """Update prompt matching settings"""
    prompt_similarity_threshold: float


@router.put("/prompt-settings")
async def update_prompt_settings(
    settings: PromptSettingsUpdate,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """
    Update prompt matching settings.
    
    - prompt_similarity_threshold: 0.0-1.0 (higher = stricter matching)
    """
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can update AI configuration"
        )
    
    # Validate threshold
    if not 0.0 <= settings.prompt_similarity_threshold <= 1.0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="prompt_similarity_threshold must be between 0.0 and 1.0"
        )
    
    # Update settings
    org_settings = dict(org.settings) if org.settings else {}
    ai_settings = org_settings.get("ai", get_default_ai_settings())
    ai_settings["prompt_similarity_threshold"] = settings.prompt_similarity_threshold
    
    org_settings["ai"] = ai_settings
    org.settings = org_settings
    flag_modified(org, "settings")
    
    await db.commit()
    
    return {
        "success": True,
        "prompt_similarity_threshold": settings.prompt_similarity_threshold,
    }


@router.get("/prompt-settings")
async def get_prompt_settings(
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Get prompt matching settings"""
    org_settings = org.settings or {}
    ai_settings = org_settings.get("ai", get_default_ai_settings())
    
    return {
        "prompt_similarity_threshold": ai_settings.get("prompt_similarity_threshold", 0.45),
    }


import logging
import time
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import List, Optional
from pydantic import BaseModel, ConfigDict
from uuid import UUID

from app.schemas.pydantic_compat import SchemaWithModelFields
from app.config import settings
from app.utils.openai_compat_url import normalize_openai_sdk_base_url
from app.utils.openai_httpx import get_shared_openai_compatible_http_client
from app.utils.external_ai_providers import (
    EXTERNAL_AI_PROVIDERS, external_ai_base_url, is_embedding_model_name, list_cloudflare_models,
)
from app.db.database import get_db
from app.models.api_usage import AIProvider
from app.services.api_key_service import ApiKeyService
from app.services.api_usage_service import ApiUsageService
from app.core.org_context import get_current_org
from app.core.auth import require_auth, require_admin
from app.core.security import api_key_encryption
from app.models import Organization, User, ApiKey as ApiKeyModel, SystemLog

router = APIRouter()
logger = logging.getLogger(__name__)


def _mask_api_key_for_log(key: Optional[str]) -> str:
    """Never log full API keys."""
    if not key:
        return "(empty)"
    s = key.strip()
    if len(s) <= 8:
        return "***"
    return f"...{s[-4:]}"


def _format_exc_chain(exc: BaseException, max_len: int = 1200) -> str:
    """OpenAI/httpx often wrap the real error; log the chain."""
    parts: List[str] = [f"{type(exc).__name__}: {exc}"]
    cur: Optional[BaseException] = exc.__cause__ or exc.__context__
    depth = 0
    while cur is not None and depth < 5:
        parts.append(f"{type(cur).__name__}: {cur}")
        cur = cur.__cause__ or cur.__context__
        depth += 1
    return " | ".join(parts)[:max_len]


def _available_models_url_ctx(
    provider: str,
    base_url: Optional[str],
    resolved_base_log: str,
) -> str:
    """Always include in logs so failures show which URL was used (grep: available_models)."""
    raw = (
        base_url.strip()
        if (base_url and str(base_url).strip())
        else "(empty → SDK default for OpenAI)"
    )
    return f"provider={provider} base_url_in={raw!r} resolved_base_url={resolved_base_log!r}"


class ModelInfo(BaseModel):
    """Model information"""
    name: str
    provider: str
    input_cost_per_1k: float
    output_cost_per_1k: float
    max_tokens: int
    context_window: int


class ApiKeyCreate(SchemaWithModelFields):
    """Create API key request"""
    provider: str
    key_value: str
    display_name: str
    model_name: Optional[str] = None
    base_url: Optional[str] = None


class ApiKeyUpdate(SchemaWithModelFields):
    """Update API key request"""
    provider: Optional[str] = None
    display_name: Optional[str] = None
    model_name: Optional[str] = None
    base_url: Optional[str] = None
    key_value: Optional[str] = None  # Optional: only update if provided
    is_active: Optional[bool] = None


class ApiKeyResponse(SchemaWithModelFields):
    """API key response"""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: str
    provider: str
    display_name: str
    model_name: Optional[str] = None
    base_url: Optional[str] = None
    model_type: Optional[int] = None  # 1=chat, 2=embedding
    is_active: bool
    is_primary_chat: bool
    is_primary_embedding: bool
    priority_chat: Optional[int] = None
    priority_embedding: Optional[int] = None
    created_at: str


def detect_model_type(model_name: Optional[str]) -> int:
    """Detect model type from model name. Returns 1=chat, 2=embedding"""
    if not model_name:
        return 1  # Default to chat
    if is_embedding_model_name(model_name):
        return 2
    return 1


class ApiKeyReorderRequest(BaseModel):
    """Request to reorder API keys"""
    key_type: str  # "chat" or "embedding"
    key_ids: List[UUID]  # Ordered list of active key IDs (first = priority 1)


class ApiKeyImportSyncRequest(BaseModel):
    """Request to import or sync API keys from another organization"""
    source_org_id: str  # UUID of the source organization


class LogResponse(BaseModel):
    """System log response"""
    id: str
    log_type: str
    level: str
    message: str
    extra_data: Optional[dict] = None
    created_at: str
    
    class Config:
        from_attributes = True


@router.get("/")
async def list_models():
    """
    List available AI models.
    NOTE: This endpoint is deprecated. Use /available endpoint with API key to fetch models dynamically.
    """
    return {
        "message": "Prefer POST /models/available with JSON body {provider, api_key, base_url?} (key not in URL). GET with query still works for backward compatibility.",
        "supported_providers": [provider.value for provider in AIProvider],
    }


# =============================================
# Model Listing & Validation Endpoints
# =============================================

class AvailableModel(SchemaWithModelFields):
    """Available model from provider"""
    id: str
    name: str
    model_type: str  # chat, embedding, or both


class AvailableModelsResponse(BaseModel):
    """Response for available models"""
    models: List[AvailableModel]
    provider: str
    error: Optional[str] = None


class AvailableModelsRequest(SchemaWithModelFields):
    """List models — use this body on POST /models/available so api_key is not in the query string."""
    provider: str
    api_key: str
    base_url: Optional[str] = None


class ValidateModelRequest(SchemaWithModelFields):
    """Request to validate API key + model"""
    provider: str
    api_key: str
    model_name: str
    base_url: Optional[str] = None
    test_type: str = "chat"  # chat or embedding


class ValidateModelResponse(SchemaWithModelFields):
    """Response for model validation"""
    success: bool
    message: str
    model_name: str
    hint: Optional[str] = None  # Gợi ý xử lý (vd: lỗi mạng)
    detail: Optional[str] = None  # Chuỗi lỗi kỹ thuật rút gọn (debug, không chứa key)


def _is_non_chat_model(provider: str, model_name: str) -> bool:
    name = model_name.lower()
    if provider == "openai":
        return name.startswith(("chatgpt-image-", "gpt-image-", "dall-e-"))
    if provider == "groq":
        return any(part in name for part in (
            "whisper", "playai-tts", "canopylabs/", "prompt-guard", "llama-guard", "safeguard", "orpheus",
        )) or is_embedding_model_name(name)
    return provider == "gemini" and "-computer-use-" in name


async def _fetch_available_models(
    provider: str,
    api_key: str,
    base_url: Optional[str] = None,
) -> AvailableModelsResponse:
    """Shared implementation for GET and POST /models/available."""
    models: List[AvailableModel] = []
    error_msg = None
    t0 = time.perf_counter()
    resolved_base_log = "(n/a)"
    if provider == "openai":
        _r = normalize_openai_sdk_base_url(base_url)
        resolved_base_log = _r if _r else "(SDK default https://api.openai.com/v1)"
    elif provider == "deepseek":
        _r = normalize_openai_sdk_base_url(base_url) if base_url else None
        resolved_base_log = _r or "https://api.deepseek.com/v1"
    url_ctx = _available_models_url_ctx(provider, base_url, resolved_base_log)
    logger.info(
        "[models/available] start %s api_key=%s",
        url_ctx,
        _mask_api_key_for_log(api_key),
    )

    try:
        if provider == "openai":
            from openai import AsyncOpenAI
            client = AsyncOpenAI(
                api_key=api_key,
                base_url=normalize_openai_sdk_base_url(base_url),
                http_client=get_shared_openai_compatible_http_client(),
            )
            response = await client.models.list()

            for model in response.data:
                model_id = model.id
                if _is_non_chat_model(provider, model_id):
                    continue
                if "embedding" in model_id.lower():
                    model_type = "embedding"
                elif any(x in model_id.lower() for x in ["gpt", "o1", "o3", "chatgpt"]):
                    model_type = "chat"
                else:
                    model_type = "other"

                if model_type in ["chat", "embedding"]:
                    models.append(
                        AvailableModel(
                            id=model_id,
                            name=model_id,
                            model_type=model_type,
                        )
                    )

        elif provider == "gemini":
            import google.generativeai as genai

            genai.configure(api_key=api_key)

            for model in genai.list_models():
                model_name = model.name.replace("models/", "")
                if _is_non_chat_model(provider, model_name):
                    continue
                methods = model.supported_generation_methods or ()

                if "embedContent" in methods:
                    model_type = "embedding"
                elif "generateContent" in methods:
                    model_type = "chat"
                else:
                    model_type = "other"

                if model_type in ["chat", "embedding"]:
                    models.append(
                        AvailableModel(
                            id=model_name,
                            name=model.display_name or model_name,
                            model_type=model_type,
                        )
                    )

        elif provider == "deepseek":
            from openai import AsyncOpenAI

            _ds = normalize_openai_sdk_base_url(base_url) if base_url else None
            client = AsyncOpenAI(
                api_key=api_key,
                base_url=_ds or "https://api.deepseek.com/v1",
                http_client=get_shared_openai_compatible_http_client(),
            )
            response = await client.models.list()

            for model in response.data:
                models.append(
                    AvailableModel(
                        id=model.id,
                        name=model.id,
                        model_type="chat",
                    )
                )

        elif provider == "groq":
            from openai import AsyncOpenAI

            client = AsyncOpenAI(
                api_key=api_key, base_url=external_ai_base_url(provider, base_url),
                http_client=get_shared_openai_compatible_http_client(),
            )
            response = await client.models.list()
            models = [
                AvailableModel(id=row.id, name=row.id, model_type="chat")
                for row in response.data
                if getattr(row, "active", None) is not False and not _is_non_chat_model(provider, row.id)
            ]
        elif provider == "cloudflare":
            entries = await list_cloudflare_models(api_key, external_ai_base_url(provider, base_url))
            models = [AvailableModel(id=name, name=name, model_type=mode) for name, mode in entries]
        else:
            error_msg = f"Unknown provider: {provider}"

    except Exception as e:
        error_msg = str(e).replace(api_key, "[redacted]") if api_key else str(e)
        logger.warning(
            "[models/available] FAILED %s elapsed_ms=%.1f error=%s",
            url_ctx,
            (time.perf_counter() - t0) * 1000,
            error_msg[:1200],
            exc_info=bool(settings.DEBUG) and provider not in EXTERNAL_AI_PROVIDERS,
        )
    else:
        if error_msg:
            logger.warning(
                "[models/available] provider_error %s error_msg=%s elapsed_ms=%.1f",
                url_ctx,
                error_msg[:500],
                (time.perf_counter() - t0) * 1000,
            )
        else:
            logger.info(
                "[models/available] ok %s model_count=%d elapsed_ms=%.1f",
                url_ctx,
                len(models),
                (time.perf_counter() - t0) * 1000,
            )

    models.sort(key=lambda x: (0 if x.model_type == "chat" else 1, x.id))

    return AvailableModelsResponse(
        models=models,
        provider=provider,
        error=error_msg,
    )


@router.post("/available", response_model=AvailableModelsResponse)
async def post_available_models(body: AvailableModelsRequest):
    """
    Preferred: `api_key` and optional `base_url` in JSON body (not in query string).
    Avoids leaking keys via access logs, proxies, and browser history.
    """
    return await _fetch_available_models(body.provider, body.api_key, body.base_url)


@router.get("/available", response_model=AvailableModelsResponse)
async def get_available_models(
    provider: str,
    api_key: str,
    base_url: Optional[str] = None,
):
    """
    Fetch available models (backward compatible). Prefer **POST /available** with JSON body
    so the API key is not part of the URL.
    """
    return await _fetch_available_models(provider, api_key, base_url)


@router.post("/validate", response_model=ValidateModelResponse)
async def validate_model(request: ValidateModelRequest):
    """
    Validate that an API key and model combination works.
    Makes a minimal test request to verify the configuration.
    Auto-detects if model is for embedding or chat based on name.
    """
    
    def parse_error_vi(full_error_text: str, status_code: Optional[int]) -> tuple[str, Optional[str]]:
        """Parse error chain to user-friendly Vietnamese. Input should be _format_exc_chain output."""
        error_lower = full_error_text.lower()
        hint = None

        if any(s in error_lower for s in ("api_key_expired", "api key expired", "api key has expired")):
            return "Nhà cung cấp báo API key đã hết hạn", None
        if status_code == 401 or any(
            s in error_lower for s in ("api_key_invalid", "api key not valid", "invalid api key", "incorrect api key")
        ):
            return "API key không hợp lệ", None
        if "no longer available" in error_lower:
            return f"Model '{request.model_name}' không còn khả dụng", "Chọn model khác trong danh sách."
        if status_code == 404 or "not found" in error_lower or "does not exist" in error_lower:
            return f"Không tìm thấy model '{request.model_name}' ở nhà cung cấp hoặc Base URL này", "Kiểm tra tên model hoặc chọn model khác."
        if "insufficient_quota" in error_lower or "quota" in error_lower:
            return "Dự án đã chạm giới hạn sử dụng API", "Kiểm tra quota và thanh toán của dự án chứa API key tại nhà cung cấp."
        if status_code == 429 or "rate limit" in error_lower:
            return "Nhà cung cấp đang giới hạn số yêu cầu API", "Thử lại sau hoặc kiểm tra giới hạn của dự án."
        if status_code == 403 or "permission" in error_lower or "forbidden" in error_lower:
            return "Không có quyền truy cập model này", None
        if "timeout" in error_lower or "timed out" in error_lower:
            return "Kết nối quá thời gian chờ", "Kiểm tra kết nối internet hoặc thử lại sau."

        # Từ chối TCP — thường sai host:port hoặc dịch vụ chưa chạy
        if any(
            x in error_lower
            for x in (
                "connection refused",
                "econnrefused",
                "actively refused",
                "errno 111",
                "10061",
                "bad gateway",
            )
        ):
            return (
                "Không kết nối được tới Base URL (máy chủ từ chối hoặc chưa lắng nghe).",
                "Kiểm tra đúng cổng; Ollama/proxy đã chạy. Backend trong Docker + model trên máy: dùng http://host.docker.internal:<port> (thêm /v1 nếu API kiểu OpenAI).",
            )

        # TLS — tách khỏi "mạng" chung
        if any(
            x in error_lower
            for x in (
                "ssleof",
                "ssl:",
                "ssl error",
                "tls",
                "certificate",
                "cert verify",
                "unexpected_eof",
            )
        ):
            return (
                "Lỗi TLS/SSL khi gọi Base URL.",
                "Nếu model chạy trên cùng máy với Docker, thử http://host.docker.internal:<port> thay vì URL https công khai. Kiểm tra firewall.",
            )

        if "not supported" in error_lower:
            return f"Model '{request.model_name}' không hỗ trợ thao tác này", None

        # APIConnectionError / ConnectError chung (sau khi đã lọc refused/ssl)
        if (
            "network" in error_lower
            or "connecterror" in error_lower
            or "apiconnectionerror" in error_lower
            or "econnrefused" in error_lower
            or "enotfound" in error_lower
            or "name or service not known" in error_lower
            or "failed to fetch" in error_lower
            or "fetch failed" in error_lower
            or ("connection" in error_lower and "error" in error_lower)
        ):
            hint = (
                "Kiểm tra Base URL. Model trên host + backend Docker: http://host.docker.internal:<port>/v1. "
                "Embedding Ollama: model ví dụ nomic-embed-text, API key có thể đặt bất kỳ nếu server không kiểm tra."
            )
            return "Lỗi kết nối tới máy chủ model", hint

        # Default
        return "Không thể xác thực model. Vui lòng kiểm tra lại API key, tên model và Base URL.", None
    
    def is_embedding_model(model_name: str) -> bool:
        """Auto-detect if model is for embedding based on name"""
        name_lower = model_name.lower()
        return "embedding" in name_lower or "embed" in name_lower
    
    # Auto-detect test type if not explicitly embedding
    actual_test_type = request.test_type
    if is_embedding_model(request.model_name) or is_embedding_model_name(request.model_name):
        actual_test_type = "embedding"

    if request.provider == "groq" and actual_test_type == "embedding":
        return ValidateModelResponse(success=False, message="Groq chỉ hỗ trợ model Chat trong ứng dụng.", model_name=request.model_name)

    if _is_non_chat_model(request.provider, request.model_name):
        return ValidateModelResponse(
            success=False,
            message=f"Model '{request.model_name}' không hỗ trợ chat văn bản hoặc embedding trong ứng dụng",
            model_name=request.model_name,
            hint="Chọn model chat văn bản hoặc embedding trong danh sách.",
        )

    t0 = time.perf_counter()
    _vb = request.base_url
    if request.provider == "openai":
        _resolved_v = normalize_openai_sdk_base_url(_vb)
        _resolved_log = _resolved_v if _resolved_v else "(SDK default https://api.openai.com/v1)"
    elif request.provider == "deepseek":
        _resolved_v = normalize_openai_sdk_base_url(_vb) if _vb else None
        _resolved_log = _resolved_v or "https://api.deepseek.com/v1"
    else:
        _resolved_log = _vb or "(n/a)"
    logger.info(
        "validate_model start provider=%s model=%s test_type=%s base_url=%s resolved_base_url=%s api_key=%s",
        request.provider,
        request.model_name,
        actual_test_type,
        _vb or "(default)",
        _resolved_log,
        _mask_api_key_for_log(request.api_key),
    )

    try:
        if request.provider == "openai":
            from openai import AsyncOpenAI
            client = AsyncOpenAI(
                api_key=request.api_key,
                base_url=normalize_openai_sdk_base_url(request.base_url),
                http_client=get_shared_openai_compatible_http_client(),
            )
            
            if actual_test_type == "embedding":
                # Khớp vector(768) trong DB; text-embedding-3-large mặc định 3072 chiều
                emb_kw = {}
                if request.model_name and "text-embedding-3" in request.model_name.lower():
                    emb_kw["dimensions"] = 768
                await client.embeddings.create(
                    model=request.model_name,
                    input="test",
                    **emb_kw,
                )
            else:
                await client.chat.completions.create(
                    model=request.model_name,
                    messages=[{"role": "user", "content": "Hi"}],
                    max_tokens=5
                )
        
        elif request.provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=request.api_key)
            
            if actual_test_type == "embedding":
                # For Gemini embedding, use the correct model format
                model_name = request.model_name
                if not model_name.startswith("models/"):
                    model_name = f"models/{model_name}"
                genai.embed_content(
                    model=model_name,
                    content="test"
                )
            else:
                model = genai.GenerativeModel(request.model_name)
                model.generate_content("Hi", generation_config={"max_output_tokens": 5})
        
        elif request.provider == "deepseek":
            from openai import AsyncOpenAI
            _ds_v = normalize_openai_sdk_base_url(request.base_url) if request.base_url else None
            client = AsyncOpenAI(
                api_key=request.api_key,
                base_url=_ds_v or "https://api.deepseek.com/v1",
                http_client=get_shared_openai_compatible_http_client(),
            )
            
            if actual_test_type == "embedding":
                logger.info(
                    "validate_model skip deepseek embedding model=%s elapsed_ms=%.1f",
                    request.model_name,
                    (time.perf_counter() - t0) * 1000,
                )
                return ValidateModelResponse(
                    success=False,
                    message="DeepSeek không hỗ trợ model embedding",
                    model_name=request.model_name,
                )
            
            await client.chat.completions.create(
                model=request.model_name,
                messages=[{"role": "user", "content": "Hi"}],
                max_tokens=5
            )
        
        elif request.provider in EXTERNAL_AI_PROVIDERS:
            from openai import AsyncOpenAI

            resolved_url = external_ai_base_url(request.provider, request.base_url)
            client = AsyncOpenAI(
                api_key=request.api_key, base_url=resolved_url,
                http_client=get_shared_openai_compatible_http_client(),
            )
            if actual_test_type == "embedding":
                await client.embeddings.create(model=request.model_name, input="test", encoding_format="float")
            else:
                await client.chat.completions.create(
                    model=request.model_name, messages=[{"role": "user", "content": "Hi"}], max_tokens=32,
                )
        else:
            logger.warning(
                "validate_model unsupported provider=%s model=%s elapsed_ms=%.1f",
                request.provider,
                request.model_name,
                (time.perf_counter() - t0) * 1000,
            )
            return ValidateModelResponse(
                success=False,
                message=f"Provider không được hỗ trợ: {request.provider}",
                model_name=request.model_name,
            )
        
        elapsed_ms = (time.perf_counter() - t0) * 1000
        logger.info(
            "validate_model ok provider=%s model=%s test_type=%s elapsed_ms=%.1f",
            request.provider,
            request.model_name,
            actual_test_type,
            elapsed_ms,
        )
        return ValidateModelResponse(
            success=True,
            message=f"Xác thực thành công model '{request.model_name}'",
            model_name=request.model_name,
        )
    
    except Exception as e:
        elapsed_ms = (time.perf_counter() - t0) * 1000
        chain = _format_exc_chain(e)
        if request.api_key:
            chain = chain.replace(request.api_key, "[redacted]")
        status_code = getattr(e, "status_code", None) or getattr(e, "code", None)
        if request.provider in EXTERNAL_AI_PROVIDERS and isinstance(e, ValueError):
            msg, hint = str(e), None
        else:
            msg, hint = parse_error_vi(chain, status_code)
        detail = chain[:500]
        logger.warning(
            "validate_model failed provider=%s model=%s test_type=%s elapsed_ms=%.1f error=%s",
            request.provider,
            request.model_name,
            actual_test_type,
            elapsed_ms,
            chain[:800],
        )
        return ValidateModelResponse(
            success=False,
            message=msg,
            model_name=request.model_name,
            hint=hint,
            detail=detail,
        )


@router.get("/api-keys", response_model=List[ApiKeyResponse])
async def list_api_keys(
    provider: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """List API keys for organization"""
    query = select(ApiKeyModel).where(ApiKeyModel.organization_id == org.id)
    
    if provider:
        from app.models.api_usage import AIProvider as AIProviderEnum
        query = query.where(ApiKeyModel.provider == AIProviderEnum(provider))
    
    result = await db.execute(query.order_by(ApiKeyModel.is_active.desc(), *ApiKeyService.priority_order()))
    keys = result.scalars().all()
    
    return [
        ApiKeyResponse(
            id=str(key.id),
            provider=key.provider.value,
            display_name=key.display_name or f"{key.provider.value} key",
            model_name=getattr(key, 'model_name', None),
            base_url=getattr(key, 'base_url', None),
            model_type=getattr(key, 'model_type', None),
            is_active=key.is_active,
            is_primary_chat=getattr(key, 'is_primary_chat', False),
            is_primary_embedding=getattr(key, 'is_primary_embedding', False),
            priority_chat=getattr(key, 'priority_chat', None),
            priority_embedding=getattr(key, 'priority_embedding', None),
            created_at=key.created_at.isoformat(),
        )
        for key in keys
    ]


def validate_external_key_configuration(provider: str, model_name: str | None, base_url: str | None):
    if provider not in EXTERNAL_AI_PROVIDERS:
        return base_url
    if not model_name or not model_name.strip():
        raise HTTPException(400, "Chọn hoặc nhập tên model của nhà cung cấp.")
    if _is_non_chat_model(provider, model_name):
        raise HTTPException(400, "Groq chỉ hỗ trợ model Chat trong ứng dụng.")
    try:
        return external_ai_base_url(provider, base_url)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/api-keys", response_model=ApiKeyResponse)
async def create_api_key(
    data: ApiKeyCreate,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Create new API key"""
    from app.models.api_usage import AIProvider as AIProviderEnum
    
    try:
        provider_enum = AIProviderEnum(data.provider)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid provider: {data.provider}")
    
    # Encrypt the API key before storing
    encrypted_key = api_key_encryption.encrypt(data.key_value)
    
    # Auto-detect model type from model name
    model_type_val = detect_model_type(data.model_name)
    
    # Create key with new fields
    key = ApiKeyModel(
        organization_id=org.id,
        provider=provider_enum,
        display_name=data.display_name,
        model_name=data.model_name,
        base_url=validate_external_key_configuration(data.provider, data.model_name, data.base_url),
        key_encrypted=encrypted_key,
        model_type=model_type_val,
        is_active=True,
        is_primary_chat=False,
        is_primary_embedding=False,
    )
    
    db.add(key)
    await db.commit()
    await db.refresh(key)
    
    return ApiKeyResponse(
        id=str(key.id),
        provider=key.provider.value,
        display_name=key.display_name,
        model_name=key.model_name,
        base_url=key.base_url,
        model_type=key.model_type,
        is_active=key.is_active,
        is_primary_chat=key.is_primary_chat,
        is_primary_embedding=key.is_primary_embedding,
        priority_chat=getattr(key, 'priority_chat', None),
        priority_embedding=getattr(key, 'priority_embedding', None),
        created_at=key.created_at.isoformat(),
    )


@router.put("/api-keys/reorder")
async def reorder_api_keys(
    data: ApiKeyReorderRequest,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Persist the complete order for one group of active keys in this organization."""
    if data.key_type not in ("chat", "embedding"):
        raise HTTPException(status_code=400, detail="Loại khóa phải là chat hoặc embedding")

    is_chat = data.key_type == "chat"
    keys = (await db.scalars(
        select(ApiKeyModel).where(
            ApiKeyModel.organization_id == org.id,
            ApiKeyModel.model_type == (1 if is_chat else 2),
        ).order_by(ApiKeyModel.id).with_for_update()
    )).all()
    positions = {key_id: position for position, key_id in enumerate(data.key_ids, start=1)}
    active_ids = {key.id for key in keys if key.is_active}
    if len(positions) != len(data.key_ids) or positions.keys() != active_ids:
        raise HTTPException(status_code=409, detail="Danh sách khóa đã thay đổi. Hãy tải lại rồi thử sắp xếp lại.")

    for key in keys:
        priority = positions.get(key.id)
        if is_chat:
            key.priority_chat = priority
            key.is_primary_chat = priority == 1
        else:
            key.priority_embedding = priority
            key.is_primary_embedding = priority == 1
    await db.commit()
    return {"message": "Đã lưu thứ tự ưu tiên", "key_type": data.key_type, "order": data.key_ids}


@router.put("/api-keys/{key_id}", response_model=ApiKeyResponse)
async def update_api_key(
    key_id: str,
    data: ApiKeyUpdate,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Update API key"""
    result = await db.execute(
        select(ApiKeyModel).where(
            ApiKeyModel.id == UUID(key_id),
            ApiKeyModel.organization_id == org.id,
        )
    )
    key = result.scalar_one_or_none()
    
    if not key:
        raise HTTPException(status_code=404, detail="Không tìm thấy API key")

    if key.provider.value in EXTERNAL_AI_PROVIDERS:
        key.base_url = validate_external_key_configuration(
            key.provider.value,
            data.model_name if data.model_name is not None else key.model_name,
            data.base_url if data.base_url is not None else key.base_url,
        )
    
    # Update fields
    if data.display_name is not None:
        key.display_name = data.display_name
    if data.model_name is not None:
        key.model_name = data.model_name
        # Re-detect model type when model_name changes
        model_type = detect_model_type(data.model_name)
        if key.model_type != model_type:
            key.is_primary_chat = False
            key.is_primary_embedding = False
        key.model_type = model_type
    if data.base_url is not None and key.provider.value not in EXTERNAL_AI_PROVIDERS:
        key.base_url = data.base_url
    if data.is_active is not None:
        key.is_active = data.is_active
    if data.key_value:
        key.key_encrypted = api_key_encryption.encrypt(data.key_value)
    
    await db.commit()
    await db.refresh(key)
    
    return ApiKeyResponse(
        id=str(key.id),
        provider=key.provider.value,
        display_name=key.display_name,
        model_name=key.model_name,
        base_url=key.base_url,
        model_type=key.model_type,
        is_active=key.is_active,
        is_primary_chat=key.is_primary_chat,
        is_primary_embedding=key.is_primary_embedding,
        priority_chat=getattr(key, 'priority_chat', None),
        priority_embedding=getattr(key, 'priority_embedding', None),
        created_at=key.created_at.isoformat(),
    )


@router.delete("/api-keys/{key_id}")
async def delete_api_key(
    key_id: str,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Delete API key"""
    result = await db.execute(
        select(ApiKeyModel).where(
            ApiKeyModel.id == UUID(key_id),
            ApiKeyModel.organization_id == org.id,
        )
    )
    key = result.scalar_one_or_none()
    
    if not key:
        raise HTTPException(status_code=404, detail="Không tìm thấy API key")
    
    await db.delete(key)
    await db.commit()
    
    return {"message": "Đã xóa API key"}


@router.put("/api-keys/{key_id}/set-primary-chat")
async def set_primary_chat(
    key_id: str,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Set API key as primary for chat"""
    # First, unset all primary chat
    await db.execute(
        update(ApiKeyModel)
        .where(ApiKeyModel.organization_id == org.id)
        .values(is_primary_chat=False)
    )
    
    # Then set this one
    result = await db.execute(
        select(ApiKeyModel).where(
            ApiKeyModel.id == UUID(key_id),
            ApiKeyModel.organization_id == org.id,
        )
    )
    key = result.scalar_one_or_none()
    
    if not key:
        raise HTTPException(status_code=404, detail="Không tìm thấy API key")
    
    key.is_primary_chat = True
    await db.commit()
    
    return {"message": "Đã cập nhật API key chat chính"}


@router.put("/api-keys/{key_id}/set-primary-embedding")
async def set_primary_embedding(
    key_id: str,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Set API key as primary for embedding"""
    # First, unset all primary embedding
    await db.execute(
        update(ApiKeyModel)
        .where(ApiKeyModel.organization_id == org.id)
        .values(is_primary_embedding=False)
    )
    
    # Then set this one
    result = await db.execute(
        select(ApiKeyModel).where(
            ApiKeyModel.id == UUID(key_id),
            ApiKeyModel.organization_id == org.id,
        )
    )
    key = result.scalar_one_or_none()
    
    if not key:
        raise HTTPException(status_code=404, detail="Không tìm thấy API key")
    
    key.is_primary_embedding = True
    await db.commit()
    
    return {"message": "Đã cập nhật API key embedding chính"}


@router.post("/api-keys/import-from-org")
async def import_api_keys_from_org(
    data: ApiKeyImportSyncRequest,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_admin),
):
    """
    Import API keys from another organization. Only adds keys for (provider, model_type)
    that do not exist in the current org. Does not overwrite existing keys.
    """
    try:
        source_uuid = UUID(data.source_org_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID tổ chức nguồn không hợp lệ")
    if source_uuid == org.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tổ chức nguồn phải khác tổ chức hiện tại")
    org_exists = await db.get(Organization, source_uuid)
    if not org_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tổ chức nguồn")
    added = await ApiKeyService.copy_keys_from_org(db, source_uuid, org.id)
    await db.commit()
    return {"message": f"Đã nhập {added} API key từ tổ chức nguồn.", "added": added}


@router.post("/api-keys/sync-from-org")
async def sync_api_keys_from_org(
    data: ApiKeyImportSyncRequest,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_admin),
):
    """
    Sync API keys from another organization. Updates matching (provider, model_type) keys
    in current org from source. Adds extra source keys. Does not remove target-only keys.
    """
    try:
        source_uuid = UUID(data.source_org_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID tổ chức nguồn không hợp lệ")
    if source_uuid == org.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tổ chức nguồn phải khác tổ chức hiện tại")
    org_exists = await db.get(Organization, source_uuid)
    if not org_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tổ chức nguồn")
    updated, added = await ApiKeyService.sync_keys_from_org(db, source_uuid, org.id)
    await db.commit()
    return {
        "message": f"Đã đồng bộ: cập nhật {updated} key, thêm {added} key.",
        "updated": updated,
        "added": added,
    }


@router.get("/usage/overview")
async def get_usage_overview(
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Get API usage overview"""
    stats = await ApiUsageService.get_organization_usage(db, org.id)
    
    return {
        "total_cost_usd": float(stats["total_cost"]),
        "total_tokens": stats["total_tokens"],
        "total_requests": stats["total_requests"],
        "by_model": {
            model: {
                "count": data["count"],
                "cost_usd": float(data["cost"]),
                "tokens": data["tokens"]
            }
            for model, data in stats["by_model"].items()
        }
    }


@router.get("/logs", response_model=List[LogResponse])
async def get_logs(
    log_type: Optional[str] = None,
    level: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    org: Organization = Depends(get_current_org),
    current_user: User = Depends(require_auth),
):
    """Get system logs for organization"""
    query = select(SystemLog).where(
        SystemLog.organization_id == org.id
    ).order_by(SystemLog.created_at.desc()).limit(limit)
    
    if log_type:
        query = query.where(SystemLog.log_type == log_type)
    if level:
        query = query.where(SystemLog.level == level)
    
    result = await db.execute(query)
    logs = result.scalars().all()
    
    return [
        LogResponse(
            id=str(log.id),
            log_type=log.log_type,
            level=log.level,
            message=log.message,
            extra_data=log.extra_data,
            created_at=log.created_at.isoformat()
        )
        for log in logs
    ]

"""API endpoints for Product Sync Configuration"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, desc, func, cast, Date
from typing import Any, Dict, List, Optional
from uuid import UUID
from datetime import datetime, timezone, timedelta
import httpx
import logging

from app.db.database import get_db
from app.core.auth import require_auth
from app.core.org_context import get_current_org_id, require_admin
from app.models import Organization, User
from app.models.system_log import SystemLog, LogType
from app.models.user import UserRole
from app.schemas.product_sync import (
    TestConnectionRequest,
    TestConnectionResponse,
    ExtractedPath,
    SaveConfigRequest,
    SyncTriggerResponse,
    FieldMappingItem,
    SyncHistoryItem,
    SyncHistoryResponse,
    ValidateMappingRequest,
)
from app.services.product_sync_mapping_validation import (
    compute_mapping_validation_snapshot,
    validate_mapping_readiness,
)
from app.services.product_sync_queue import (
    enqueue_product_sync_job,
    get_dlq_jobs,
    get_queue_metrics,
    purge_dlq,
    retry_dlq_job,
)
from app.services.product_sync import ProductSyncService
from app.services.sync_scheduler import sync_scheduler, _persist_sync_result
from app.services.notification_service import sync_notification_manager
from app.models.system_log import LogLevel

router = APIRouter()
logger = logging.getLogger(__name__)


def extract_paths_from_json(data: Any, prefix: str = "") -> List[ExtractedPath]:
    """
    Recursively extract all paths from a JSON object.
    Returns list of {path, value, value_type, sample_value}
    """
    paths = []

    if isinstance(data, dict):
        for key, value in data.items():
            current_path = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                paths.append(ExtractedPath(
                    path=current_path,
                    value=value,
                    value_type="object",
                    sample_value="{...}"
                ))
                paths.extend(extract_paths_from_json(value, current_path))
            elif isinstance(value, list):
                paths.append(ExtractedPath(
                    path=current_path,
                    value=value,
                    value_type="array",
                    sample_value=f"[{len(value)} items]"
                ))
                if value and isinstance(value[0], dict):
                    paths.extend(extract_paths_from_json(value[0], f"{current_path}[0]"))
            else:
                value_type = "string"
                if isinstance(value, bool):
                    value_type = "boolean"
                elif isinstance(value, (int, float)):
                    value_type = "number"
                elif value is None:
                    value_type = "null"

                sample = str(value)[:100] if value is not None else "null"
                paths.append(ExtractedPath(
                    path=current_path,
                    value=value,
                    value_type=value_type,
                    sample_value=sample
                ))

    return paths


def get_nested_value(data: Dict, path: str, default: Any = None) -> Any:
    """Get nested value from dict using dot notation with array support"""
    if not path:
        return data

    keys = path.replace("[", ".").replace("]", "").split(".")
    current = data

    for key in keys:
        if not key:
            continue
        if isinstance(current, dict):
            current = current.get(key, default)
        elif isinstance(current, list):
            try:
                idx = int(key)
                current = current[idx] if idx < len(current) else default
            except (ValueError, IndexError):
                return default
        else:
            return default

        if current is None:
            return default

    return current


@router.get("/config")
async def get_sync_config(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Get current product sync configuration"""
    result = await db.execute(
        select(Organization).where(Organization.id == org_id)
    )
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=404, detail="Không tìm thấy tổ chức")

    return org.product_sync_config or {}


@router.put("/config")
async def save_sync_config(
    config: SaveConfigRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Save product sync configuration.

    Uses 7-group canonical mappings (JMESPath).
    """
    result = await db.execute(
        select(Organization).where(Organization.id == org_id)
    )
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=404, detail="Không tìm thấy tổ chức")

    processed_mappings = []
    created_fields = []

    # Preserve existing last_sync_* metadata from old config
    existing_config = dict(org.product_sync_config or {})
    last_sync_at = existing_config.get("last_sync_at")
    last_sync_status = existing_config.get("last_sync_status")
    last_sync_result = existing_config.get("last_sync_result")

    sync_config: Dict[str, Any] = {
        "api_url": config.api_url,
        "auth": {
            "type": config.auth_type,
            "header": config.auth_header,
            "value": config.auth_value,
        },
        "products_path": config.products_path,
        "product_id_path": config.product_id_path,
        "detail_api_url": config.detail_api_url,
        "detail_path": config.detail_path or "",
        "detail_enabled": config.detail_enabled,
        "detail_id_path": config.detail_id_path,
        "detail_timeout_sec": config.detail_timeout_sec,
        "detail_rate_limit_rps": config.detail_rate_limit_rps,
        "detail_concurrency": config.detail_concurrency,
        "detail_retry_max": config.detail_retry_max,
        # Inbound webhook security
        "webhook_secret": config.webhook_secret,
        "use_hmac": config.use_hmac,
        # Resilience / observability
        "alert_webhook_url": config.alert_webhook_url,
        "supports_delta": config.supports_delta,
    }

    # 7-group canonical mappings (always used)
    sync_config["mappings"] = config.mappings
    if config.mappings_detail:
        sync_config["mappings_detail"] = config.mappings_detail

    # Persist schedule subkey
    if config.schedule is not None:
        sync_config["schedule"] = {
            "enabled": config.schedule.enabled,
            "type": config.schedule.type,
            "params": config.schedule.params,
        }
    elif "schedule" in existing_config:
        sync_config["schedule"] = existing_config["schedule"]

    # Re-attach last_sync metadata and failure tracking (must not be lost on config save)
    if last_sync_at:
        sync_config["last_sync_at"] = last_sync_at
    if last_sync_status:
        sync_config["last_sync_status"] = last_sync_status
    if last_sync_result:
        sync_config["last_sync_result"] = last_sync_result
    for carry_key in ("consecutive_failures", "sync_failed"):
        if carry_key in existing_config:
            sync_config[carry_key] = existing_config[carry_key]

    snap = compute_mapping_validation_snapshot(sync_config)
    sync_config["mapping_validation"] = snap
    sync_config["mapping_ready"] = snap["mapping_ready"]

    org.product_sync_config = sync_config
    await db.commit()

    # Hot-reload scheduler job
    sync_scheduler.reload_job_for_org(str(org_id), sync_config)

    return {
        "success": True,
        "config": sync_config,
        "created_fields": created_fields,
    }


@router.post("/validate-mapping")
async def validate_mapping_endpoint(
    body: ValidateMappingRequest = ValidateMappingRequest(),
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Structural + optional live-sample mapping readiness check."""
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Không tìm thấy tổ chức")
    cfg = dict(org.product_sync_config or {})

    list_sample: Optional[Dict[str, Any]] = None
    detail_sample: Optional[Dict[str, Any]] = None

    merged_cfg = dict(cfg)
    if body.api_url:
        merged_cfg["api_url"] = body.api_url
    if body.auth_value is not None or body.auth_type:
        merged_cfg["auth"] = {
            **(cfg.get("auth") or {}),
            "type": body.auth_type,
            "header": body.auth_header or "Authorization",
            "value": body.auth_value,
        }
    if body.products_path is not None:
        merged_cfg["products_path"] = body.products_path

    api_url = (merged_cfg.get("api_url") or "").strip()
    if api_url:
        headers: Dict[str, str] = {}
        auth = merged_cfg.get("auth") or {}
        if auth.get("type") == "api_key" and auth.get("value"):
            headers[str(auth.get("header") or "Authorization")] = str(auth["value"])
        elif auth.get("type") == "bearer" and auth.get("value"):
            headers["Authorization"] = f"Bearer {auth['value']}"
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(api_url, headers=headers or None)
                resp.raise_for_status()
                data = resp.json()
            pp = (merged_cfg.get("products_path") or "").strip()
            products = data
            if pp:
                products = get_nested_value(data, pp, [])
            if isinstance(products, dict):
                products = [products]
            elif not isinstance(products, list):
                products = []
            if products:
                list_sample = products[0]
                if cfg.get("detail_enabled") and (cfg.get("detail_api_url") or "").strip() and list_sample:
                    from app.services.grouped_mapping_engine import deep_merge_product_payload

                    id_path = (cfg.get("detail_id_path") or cfg.get("product_id_path") or "id").strip()
                    ext_id = str(get_nested_value(list_sample, id_path, "") or "")
                    if ext_id:
                        detail_url = str(cfg["detail_api_url"]).replace("{id}", ext_id)
                        resp2 = await client.get(detail_url, headers=headers or None)
                        resp2.raise_for_status()
                        dj = resp2.json()
                        dp = (cfg.get("detail_path") or "").strip()
                        if dp:
                            inner = get_nested_value(dj, dp, None)
                            detail_sample = inner if isinstance(inner, dict) else None
                        else:
                            detail_sample = dj if isinstance(dj, dict) else None
        except Exception as ex:
            logger.warning("validate-mapping live fetch failed: %s", ex)

    snap = compute_mapping_validation_snapshot(cfg, list_sample=list_sample, detail_sample=detail_sample)
    return snap


@router.post("/suggest-mapping")
async def suggest_mapping(
    test_request: TestConnectionRequest,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Fetch sample product from API and suggest 7-group mapping.

    Returns both a naive default mapping (based on key names) and
    an AI-suggested mapping (if LLM key is configured).
    """
    import json as json_module
    from app.services.grouped_mapping_engine import build_default_mappings_for_sample
    from app.services.canonical_schema import get_group_schema_for_prompt

    def _strip_markdown_code_fence(raw_text: str) -> str:
        cleaned = (raw_text or "").strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
            cleaned = cleaned.rsplit("```", 1)[0]
        return cleaned.strip()

    def _try_parse_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
        cleaned = _strip_markdown_code_fence(raw_text)
        if not cleaned:
            return None

        try:
            parsed = json_module.loads(cleaned)
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            pass

        decoder = json_module.JSONDecoder()
        first_brace = cleaned.find("{")
        while first_brace != -1:
            try:
                parsed, _end_idx = decoder.raw_decode(cleaned[first_brace:])
                return parsed if isinstance(parsed, dict) else None
            except Exception:
                first_brace = cleaned.find("{", first_brace + 1)
        return None

    def _prepare_sample_for_prompt(
        value: Any,
        *,
        max_string_length: int = 280,
        max_list_items: int = 12,
        max_depth: int = 8,
        _depth: int = 0,
    ) -> Any:
        """Trim oversized sample values while preserving key structure."""
        if _depth >= max_depth:
            if isinstance(value, (dict, list)):
                return "[truncated: depth_limit]"
            if isinstance(value, str) and len(value) > max_string_length:
                return value[:max_string_length] + "...[truncated]"
            return value

        if isinstance(value, dict):
            return {
                str(k): _prepare_sample_for_prompt(
                    v,
                    max_string_length=max_string_length,
                    max_list_items=max_list_items,
                    max_depth=max_depth,
                    _depth=_depth + 1,
                )
                for k, v in value.items()
            }

        if isinstance(value, list):
            sliced = value[:max_list_items]
            return [
                _prepare_sample_for_prompt(
                    item,
                    max_string_length=max_string_length,
                    max_list_items=max_list_items,
                    max_depth=max_depth,
                    _depth=_depth + 1,
                )
                for item in sliced
            ]

        if isinstance(value, str) and len(value) > max_string_length:
            return value[:max_string_length] + "...[truncated]"

        return value

    # Fetch sample product
    headers = {}
    if test_request.auth_type == "api_key" and test_request.auth_value:
        header_name = test_request.auth_header or "Authorization"
        headers[header_name] = test_request.auth_value
    elif test_request.auth_type == "bearer" and test_request.auth_value:
        headers["Authorization"] = f"Bearer {test_request.auth_value}"

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(test_request.api_url, headers=headers)
            response.raise_for_status()
            data = response.json()

        products = data
        if test_request.products_path:
            products = get_nested_value(data, test_request.products_path, [])

        if isinstance(products, dict):
            products = [products]
        elif not isinstance(products, list):
            products = []

        if not products:
            return {"success": False, "error": "No products found"}

        sample = products[0]
        sample_source = "list"
        detail_sample: Optional[Dict[str, Any]] = None
        merged_sample = sample
        if test_request.detail_enabled and (test_request.detail_api_url or "").strip():
            id_path = (test_request.detail_id_path or "id").strip()
            ext_id = str(get_nested_value(sample, id_path, "") or sample.get("id") or "")
            if ext_id:
                detail_url = str(test_request.detail_api_url).replace("{id}", ext_id)
                try:
                    async with httpx.AsyncClient(timeout=30.0) as client:
                        dr = await client.get(detail_url, headers=headers)
                        dr.raise_for_status()
                        dj = dr.json()
                    dp = (test_request.detail_path or "").strip()
                    if dp:
                        inner = get_nested_value(dj, dp, None)
                        detail_sample = inner if isinstance(inner, dict) else None
                    else:
                        detail_sample = dj if isinstance(dj, dict) else None
                except Exception as derr:
                    logger.warning("suggest-mapping detail fetch failed: %s", derr)
                if detail_sample:
                    from app.services.grouped_mapping_engine import deep_merge_product_payload

                    merged_sample = deep_merge_product_payload(sample, detail_sample)
                    sample_source = "list+detail"

        default_mappings = build_default_mappings_for_sample(merged_sample)

        # Try AI suggestion
        ai_suggested = None
        try:
            from app.services.api_key_service import ApiKeyService
            from app.services.llm_router import llm_router

            chat_keys = await ApiKeyService.get_chat_keys_by_priority(
                db=db,
                organization_id=org_id,
                decrypt=True,
            )
            if chat_keys:
                schema_desc = get_group_schema_for_prompt()
                prompt_sample = _prepare_sample_for_prompt(merged_sample)
                sample_json = json_module.dumps(prompt_sample, ensure_ascii=False, indent=2)

                prompt = f"""Analyze this product JSON and map each field to the canonical schema groups.

CANONICAL SCHEMA (7 groups):
{schema_desc}

SAMPLE PRODUCT JSON:
{sample_json}

INSTRUCTIONS:
- For each group, provide JMESPath expressions mapping canonical fields to JSON fields
- For category: choose strategy (flat_string, nested_object, breadcrumb_array)
- For variants: choose strategy (from_product, from_array)
- Also identify useful extended/custom fields from the sample that should be kept for AI context
- Each extended field should include: path, reason, suggested_context_key
- Return ONLY valid JSON, no markdown
- Keep JSON compact (no long prose/explanations)

Output format:
{{
  "search": {{"name": "title", "description": "description", ...}},
  "category": {{"strategy": "flat_string", "category_name": "category", ...}},
  "variants": {{"strategy": "from_array", "array_path": "variants", ...}},
  "pricing": {{"base_price": "price", ...}},
  "detail": {{"warranty": "warrantyInformation", ...}},
  "reviews": {{"average_rating": "rating", ...}},
  "media": {{"thumbnail": "thumbnail", "images": "images"}},
  "extended_context_fields": [
    {{
      "path": "attributes.material",
      "reason": "Useful to answer product spec questions",
      "suggested_context_key": "material"
    }}
  ]
}}"""
                last_ai_err: Optional[Exception] = None
                for key in chat_keys:
                    try:
                        # No max_tokens — let the model finish the JSON naturally.
                        # suggest-mapping output is bounded by schema size (~300–600 tokens),
                        # not by an arbitrary cap that causes truncation when prompt is large.
                        result = await llm_router.generate(
                            model=key.model_name or "gemini-2.0-flash",
                            messages=[{"role": "user", "content": prompt}],
                            api_key=key.key_plain,
                            provider=key.provider,
                            base_url=key.base_url,
                            temperature=0.1,
                            max_tokens=None,
                        )
                        raw_content = result.content or ""
                        ai_suggested = _try_parse_json_object(raw_content)

                        if ai_suggested is None:
                            raise ValueError(
                                f"LLM suggest-mapping returned non-JSON "
                                f"(finish_reason={result.metadata.get('finish_reason')!r})"
                            )

                        break
                    except Exception as key_err:
                        last_ai_err = key_err
                        logger.warning(
                            "AI suggest-mapping failed with key %s (%s): %s",
                            getattr(key, "display_name", "unknown"),
                            getattr(getattr(key, "provider", None), "value", getattr(key, "provider", "unknown")),
                            key_err,
                        )
                if ai_suggested is None and last_ai_err is not None:
                    raise last_ai_err
        except Exception as ai_err:
            # Use module logger directly to avoid NameError
            logging.getLogger(__name__).warning("AI suggest-mapping failed: %s", ai_err)

        return {
            "success": True,
            "sample": merged_sample,
            "sample_source": sample_source,
            "list_sample": sample,
            "detail_sample": detail_sample,
            "default_mappings": default_mappings,
            "ai_suggested": ai_suggested,
        }

    except Exception as e:
        return {"success": False, "error": str(e)}

@router.post("/test", response_model=TestConnectionResponse)
async def test_connection(
    test_request: TestConnectionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Test API connection and fetch sample product with extracted paths.

    When detail_enabled is True and detail_api_url is set, also fetches
    the detail for the first sample product and returns list, detail,
    and merged views.
    """
    try:
        headers = {}
        if test_request.auth_type == "api_key" and test_request.auth_value:
            header_name = test_request.auth_header or "Authorization"
            headers[header_name] = test_request.auth_value
        elif test_request.auth_type == "bearer" and test_request.auth_value:
            headers["Authorization"] = f"Bearer {test_request.auth_value}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(test_request.api_url, headers=headers)
            response.raise_for_status()
            data = response.json()

        products = data
        if test_request.products_path:
            products = get_nested_value(data, test_request.products_path, [])

        if isinstance(products, dict):
            products = [products]
        elif not isinstance(products, list):
            products = []

        total_products = len(products)
        sample_product = products[0] if products else None

        extracted_paths = []
        if sample_product:
            extracted_paths = extract_paths_from_json(sample_product)

        # ── Detail fetch (when enabled) ────────────────────────────
        detail_sample = None
        merged_sample = None

        if (
            sample_product
            and test_request.detail_enabled
            and test_request.detail_api_url
        ):
            try:
                from app.services.product_sync import ExternalAPIConnector
                from app.services.grouped_mapping_engine import deep_merge_product_payload

                connector_cfg = {
                    "api_url": test_request.api_url,
                    "detail_api_url": test_request.detail_api_url,
                    "detail_path": test_request.detail_path or "",
                    "detail_enabled": True,
                    "detail_id_path": test_request.detail_id_path or "id",
                    "detail_timeout_sec": 30,
                    "detail_retry_max": 2,
                    "detail_rate_limit_rps": 5.0,
                    "auth": {
                        "type": test_request.auth_type,
                        "header": test_request.auth_header or "Authorization",
                        "value": test_request.auth_value or "",
                    },
                }
                connector = ExternalAPIConnector(connector_cfg)

                # Resolve product ID from sample using detail_id_path
                id_path = test_request.detail_id_path or "id"
                sample_id = get_nested_value(sample_product, id_path)
                if sample_id is not None:
                    detail_sample = await connector.fetch_product_detail(str(sample_id))
                    if detail_sample:
                        merged_sample = deep_merge_product_payload(sample_product, detail_sample)
                        # Re-extract paths from merged for richer field list
                        extracted_paths = extract_paths_from_json(merged_sample)
            except Exception as detail_exc:
                logger.warning("Detail fetch during test failed: %s", detail_exc)
                # Non-fatal — still return list-only result

        return TestConnectionResponse(
            success=True,
            sample_product=sample_product,
            detail_sample=detail_sample,
            merged_sample=merged_sample,
            extracted_paths=extracted_paths,
            total_products=total_products,
        )

    except httpx.HTTPStatusError as e:
        return TestConnectionResponse(
            success=False,
            error=f"HTTP Error {e.response.status_code}: {e.response.text[:200]}"
        )
    except httpx.RequestError as e:
        return TestConnectionResponse(
            success=False,
            error=f"Connection Error: {str(e)}"
        )
    except Exception as e:
        return TestConnectionResponse(
            success=False,
            error=f"Error: {str(e)}"
        )


@router.post("/sync", response_model=SyncTriggerResponse)
async def trigger_sync(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
    dry_run: bool = Query(False, description="Preview changes without committing to DB"),
):
    """Trigger manual product sync and persist result to history.
    
    Set ?dry_run=true to preview how many products would be created/updated/deactivated
    without making any actual changes.
    """
    try:
        res = await db.execute(select(Organization).where(Organization.id == org_id))
        org = res.scalar_one_or_none()
        if not org:
            raise HTTPException(status_code=404, detail="Không tìm thấy tổ chức")
        cfg = dict(org.product_sync_config or {})
        ready, missing, warnings = validate_mapping_readiness(cfg)
        if not ready:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Mapping chưa đủ điều kiện đồng bộ",
                    "missing_requirements": missing,
                    "warnings": warnings,
                },
            )

        if not dry_run:
            job_id = await enqueue_product_sync_job(
                str(org_id),
                dry_run=False,
                triggered_by="manual",
            )
            return SyncTriggerResponse(
                success=True,
                created=0,
                updated=0,
                errors=0,
                deactivated=0,
                dry_run=False,
                message="Đã thêm tác vụ đồng bộ vào hàng đợi. Kết quả sẽ cập nhật khi worker xử lý xong.",
                queued=True,
                job_id=job_id,
            )

        stats = await ProductSyncService.sync_organization_products(
            db=db,
            organization_id=org_id,
            dry_run=True,
            use_delta=False,
        )

        deactivated = stats.get("deactivated", 0)
        msg = (
            "[DRY RUN] Đã xem trước: "
            f"{stats.get('created', 0)} mới, "
            f"{stats.get('updated', 0)} cập nhật, "
            f"{deactivated} ngừng hoạt động, "
            f"{stats.get('errors', 0)} lỗi."
        )

        return SyncTriggerResponse(
            success=True,
            created=stats.get("created", 0),
            updated=stats.get("updated", 0),
            errors=stats.get("errors", 0),
            deactivated=deactivated,
            dry_run=True,
            message=msg,
        )
    except HTTPException:
        raise
    except ValueError as e:
        return SyncTriggerResponse(
            success=False,
            message=str(e)
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        return SyncTriggerResponse(
            success=False,
            message=f"Lỗi đồng bộ: {repr(e)}"
        )


@router.get("/stats")
async def get_sync_stats(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
    days: int = Query(7, ge=1, le=30, description="Number of days to include in trend"),
):
    """
    Return a 7-day (configurable) trend of product sync activity:
    - Per-day totals: total_syncs, errors, products_created, products_updated, products_deactivated
    - Summary: total_syncs, error_rate, avg_products_per_run
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)

    result = await db.execute(
        select(SystemLog)
        .where(
            SystemLog.organization_id == org_id,
            SystemLog.log_type == LogType.PRODUCT_SYNC,
            SystemLog.created_at >= since,
        )
        .order_by(SystemLog.created_at)
    )
    logs = result.scalars().all()

    # Build per-day buckets
    buckets: Dict[str, Dict[str, Any]] = {}
    for log in logs:
        day = log.created_at.strftime("%Y-%m-%d")
        if day not in buckets:
            buckets[day] = {
                "date": day,
                "total_syncs": 0,
                "errors": 0,
                "created": 0,
                "updated": 0,
                "deactivated": 0,
            }
        b = buckets[day]
        b["total_syncs"] += 1
        extra = log.extra_data or {}
        b["created"] += extra.get("created", 0)
        b["updated"] += extra.get("updated", 0)
        b["deactivated"] += extra.get("deactivated", 0)
        if log.level == "error":
            b["errors"] += 1

    trend = list(buckets.values())

    total_syncs = len(logs)
    total_errors = sum(1 for log in logs if log.level == "error")
    total_products = sum((log.extra_data or {}).get("created", 0) + (log.extra_data or {}).get("updated", 0) for log in logs)
    error_rate = round(total_errors / total_syncs * 100, 1) if total_syncs else 0
    avg_products = round(total_products / total_syncs, 1) if total_syncs else 0

    # Current org sync_failed state
    org_result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = org_result.scalar_one_or_none()
    org_config = (org.product_sync_config or {}) if org else {}

    return {
        "days": days,
        "trend": trend,
        "summary": {
            "total_syncs": total_syncs,
            "total_errors": total_errors,
            "error_rate_pct": error_rate,
            "avg_products_per_run": avg_products,
            "consecutive_failures": org_config.get("consecutive_failures", 0),
            "sync_failed": org_config.get("sync_failed", False),
        },
    }


@router.post("/reset-failure")
async def reset_sync_failure(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """
    Reset the sync_failed flag and consecutive_failures counter for this org,
    then re-activate the scheduled sync job if one is configured.
    """
    result = await db.execute(
        select(Organization).where(Organization.id == org_id)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Không tìm thấy tổ chức")

    config = dict(org.product_sync_config or {})
    was_failed = config.pop("sync_failed", False)
    config["consecutive_failures"] = 0
    org.product_sync_config = config
    await db.commit()

    # Re-enable scheduler if a schedule is configured
    sync_scheduler.reload_job_for_org(str(org_id), config)

    return {
        "success": True,
        "was_failed": was_failed,
        "message": "Sync failure state cleared. Scheduled sync re-activated if configured.",
    }


@router.get("/queue-metrics")
async def queue_metrics_endpoint(
    current_user: User = Depends(require_auth),
):
    """Return current queue state: lengths, active job, pending checkpoints."""
    metrics = await get_queue_metrics()
    dlq_jobs = await get_dlq_jobs()
    return {
        **metrics,
        "dlq_jobs": dlq_jobs,
    }


@router.post("/dlq/retry")
async def retry_dlq_job_endpoint(
    job_id: str = Query(..., description="Job ID to retry from DLQ"),
    current_user: User = Depends(require_auth),
):
    """Move a specific job from DLQ back to the main queue."""
    found = await retry_dlq_job(job_id)
    if not found:
        raise HTTPException(status_code=404, detail="Job not found in DLQ")
    return {"success": True, "message": f"Job {job_id} re-enqueued from DLQ"}


@router.delete("/dlq")
async def purge_dlq_endpoint(
    current_user: User = Depends(require_auth),
):
    """Purge all jobs in the dead-letter queue."""
    count = await purge_dlq()
    return {"success": True, "purged": count}


@router.get("/history", response_model=SyncHistoryResponse)
async def get_sync_history(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None, description="Filter by level: success | error | warning"),
):
    """Return product sync log entries for this organization with pagination and status filter."""
    base_where = [
        SystemLog.organization_id == org_id,
        SystemLog.log_type == LogType.PRODUCT_SYNC,
    ]
    if status:
        base_where.append(SystemLog.level == status)

    # Total count for pagination metadata
    count_result = await db.execute(
        select(func.count()).select_from(SystemLog).where(*base_where)
    )
    total = count_result.scalar_one()

    result = await db.execute(
        select(SystemLog)
        .where(*base_where)
        .order_by(desc(SystemLog.created_at))
        .offset(offset)
        .limit(limit)
    )
    logs = result.scalars().all()

    items = []
    for log in logs:
        extra = log.extra_data or {}
        items.append(SyncHistoryItem(
            id=log.id,
            level=log.level,
            message=log.message,
            created_at=log.created_at,
            created=extra.get("created", 0),
            updated=extra.get("updated", 0),
            errors=extra.get("errors", 0),
            triggered_by=extra.get("triggered_by", "scheduled"),
        ))

    return SyncHistoryResponse(items=items, total=total)


# ─────────────────────────────────────────────────────────────────────────────
# Admin-only: all-org sync dashboard
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/all-org-stats")
async def get_all_org_sync_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
    days: int = Query(7, ge=1, le=30),
):
    """
    Super-admin view: return sync status summary for ALL organizations.

    Requires admin role. Returns one row per org with:
    - org name/slug
    - last_sync_at, last_sync_status
    - consecutive_failures, sync_failed flag
    - total_syncs and error_count in last N days
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)

    org_result = await db.execute(
        select(Organization).order_by(Organization.name)
    )
    organizations = org_result.scalars().all()

    rows = []
    for org in organizations:
        config = org.product_sync_config or {}

        # Count syncs and errors in the window
        # Use separate queries for count + error count
        total_result = await db.execute(
            select(func.count()).select_from(SystemLog).where(
                SystemLog.organization_id == org.id,
                SystemLog.log_type == LogType.PRODUCT_SYNC,
                SystemLog.created_at >= since,
            )
        )
        total_syncs = total_result.scalar_one()

        error_result = await db.execute(
            select(func.count()).select_from(SystemLog).where(
                SystemLog.organization_id == org.id,
                SystemLog.log_type == LogType.PRODUCT_SYNC,
                SystemLog.level == "error",
                SystemLog.created_at >= since,
            )
        )
        error_count = error_result.scalar_one()

        rows.append({
            "org_id": str(org.id),
            "org_name": org.name,
            "org_slug": org.slug,
            "sync_configured": bool(config.get("api_url")),
            "last_sync_at": config.get("last_sync_at"),
            "last_sync_status": config.get("last_sync_status"),
            "last_sync_result": config.get("last_sync_result"),
            "consecutive_failures": config.get("consecutive_failures", 0),
            "sync_failed": config.get("sync_failed", False),
            "schedule_enabled": (config.get("schedule") or {}).get("enabled", False),
            "total_syncs_in_window": total_syncs,
            "errors_in_window": error_count,
            "error_rate_pct": round(error_count / total_syncs * 100, 1) if total_syncs else 0,
        })

    return {
        "days": days,
        "organizations": rows,
        "total": len(rows),
    }


# ─────────────────────────────────────────────────────────────────────────────
# WebSocket — real-time sync status notifications
# ─────────────────────────────────────────────────────────────────────────────

@router.websocket("/ws/sync-status")
async def sync_status_websocket(
    websocket: WebSocket,
    token: str = Query(...),
    organization_id: UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """
    WebSocket endpoint for real-time product sync status notifications.

    Connect: ``ws://<host>/api/v1/product-sync/ws/sync-status?token=<jwt>``

    The server pushes JSON messages when a scheduled or manual sync completes:
      - ``{ "type": "sync_completed", "created": N, "updated": N, ... }``
      - ``{ "type": "sync_failed", "error": "...", "consecutive_failures": N }``
      - ``{ "type": "pong" }`` (heartbeat reply)
    """
    from app.core.security import verify_token

    # Authenticate via token query param
    payload = verify_token(token)
    if payload is None or payload.get("type") == "refresh":
        await websocket.close(code=4001)
        return

    # JWT uses sub=email and user_id=UUID (see auth.create_tokens)
    user_id = payload.get("user_id")
    email = payload.get("sub")
    if not user_id and not email:
        await websocket.close(code=4001)
        return

    # Look up user to get org_id
    from app.models import User as UserModel
    if user_id:
        user_result = await db.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
    else:
        user_result = await db.execute(
            select(UserModel).where(UserModel.email == email)
        )
    user = user_result.scalar_one_or_none()
    if not user or not user.is_active:
        await websocket.close(code=4003)
        return

    if organization_id and organization_id != user.organization_id:
        if user.role != UserRole.ADMIN or not await db.get(Organization, organization_id):
            await websocket.close(code=4003)
            return

    org_id = str(organization_id or user.organization_id)
    await sync_notification_manager.connect(websocket, org_id)

    try:
        while True:
            data = await websocket.receive_text()
            try:
                import json as _json
                msg = _json.loads(data)
                if msg.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
            except Exception:
                pass
    except WebSocketDisconnect:
        sync_notification_manager.disconnect(websocket, org_id)

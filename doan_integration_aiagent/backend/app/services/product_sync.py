"""Product Sync Service - Sync products from external e-commerce APIs

Source of Truth conventions enforced here:
  - extra_data  : raw API payload
  - Canonical 7-group mappings : JMESPath-based field extraction via GroupedMappingEngine
  - Embedding   : built from canonical extracted fields
"""
from typing import Dict, List, Optional, Any, Set, NamedTuple, Tuple, Callable, Awaitable, TypeVar
import httpx
from datetime import datetime, timezone
import asyncio
import logging
import json
from hashlib import sha256
import re
from urllib.parse import parse_qs, quote, urlsplit, urlunsplit
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, update, func
import uuid

from app.models import Product, ProductVariant, Organization
from app.services.embedding import get_embedding_service, EmbeddingService
from app.services.grouped_mapping_engine import deep_merge_product_payload

from app.config import settings

logger = logging.getLogger(__name__)

SYNC_CHECKPOINT_BATCH = 20


class SimpleAsyncRateLimiter:
    """Minimum spacing between partner API calls (detail fetch)."""

    def __init__(self, rps: float):
        self._min_interval = (1.0 / rps) if rps and rps > 0 else 0.0
        self._last = 0.0
        self._lock = asyncio.Lock()

    async def throttle(self) -> None:
        if self._min_interval <= 0:
            return
        async with self._lock:
            loop = asyncio.get_event_loop()
            now = loop.time()
            wait = max(0.0, self._min_interval - (now - self._last))
            if wait:
                await asyncio.sleep(wait)
            self._last = loop.time()

T = TypeVar("T")
_IMAGE_URL_KEYS = ("src", "url", "href", "image_url", "thumbnail_url", "link", "original_url")
_URL_REGEX = re.compile(r"https?://[^\"'<>\\s,;|]+", re.IGNORECASE)
_LIKELY_IMAGE_KEY_HINTS = ("image", "img", "thumb", "thumbnail", "photo", "picture", "gallery", "banner")


class SyncProductResult(NamedTuple):
    """Kết quả đồng bộ một SP: batch embedding dùng ``pending_embedding_text``."""

    is_new: bool
    product_id: uuid.UUID
    pending_embedding_text: Optional[str]


async def _async_retry_on_rate_limit(
    factory: Callable[[], Awaitable[T]],
    *,
    max_retries: Optional[int] = None,
) -> T:
    """Retry khi 429 / quota / rate limit (Gemini, OpenAI)."""
    cap = max_retries if max_retries is not None else settings.EMBEDDING_SYNC_MAX_RETRIES
    delay = 1.0
    last_exc: Optional[BaseException] = None
    for attempt in range(cap):
        try:
            return await factory()
        except Exception as e:
            last_exc = e
            msg = str(e).lower()
            transient = (
                "429" in msg
                or "quota" in msg
                or "rate" in msg
                or "resource exhausted" in msg
                or "too many requests" in msg
            )
            if not transient:
                raise
            if attempt == cap - 1:
                break
            logger.warning(
                "Embedding rate limited (lần %s/%s), chờ %.1fs rồi thử lại: %s",
                attempt + 1,
                cap,
                delay,
                e,
            )
            await asyncio.sleep(delay)
            delay = min(delay * 2.0, 60.0)
    assert last_exc is not None
    raise last_exc


def _embedding_failure_hint(exc: Exception) -> str:
    """Gợi ý ngắn theo loại lỗi (tránh luôn nhắc 404 khi thực tế là quota Gemini)."""
    msg = str(exc).lower()
    if "429" in msg or "quota" in msg or "rate" in msg or "resource exhausted" in msg:
        return (
            "Hết quota / rate limit (Gemini hoặc OpenAI). Đợi rồi đồng bộ lại, "
            "nâng gói billing, hoặc đổi API key / provider embedding trong Cài đặt."
        )
    if "404" in msg or "not found" in msg:
        return (
            "HTTP 404: kiểm tra base_url embedding (vd. https://api.openai.com/v1) và tên model trong Cài đặt > API Keys."
        )
    if "401" in msg or "403" in msg or ("invalid" in msg and "key" in msg):
        return "Kiểm tra API key và quyền gọi API embedding."
    return "Sản phẩm vẫn được lưu (duyệt danh sách); RAG cần embedding khi API ổn định."


def _extract_image_urls(
    raw_value: Any,
    mode: str = "auto",
    extra_delimiters: Optional[str] = None,
    object_url_path: Optional[str] = None,
    array_item_url_path: Optional[str] = None,
) -> List[str]:
    """Normalize image values into a flat URL list.

    Accepts:
    - list/tuple/set of strings or objects
    - object with common URL keys
    - string containing 1 URL or many URLs (comma/newline/JSON text)
    """
    urls: List[str] = []

    normalized_mode = (mode or "auto").strip().lower()
    object_url_path = (object_url_path or "").strip()
    array_item_url_path = (array_item_url_path or "").strip()

    def _nested_from_obj(obj: Any, path: str) -> Any:
        if not path:
            return obj
        cur: Any = obj
        for part in path.split("."):
            key = part.strip()
            if not key:
                continue
            if isinstance(cur, dict):
                cur = cur.get(key)
            else:
                return None
        return cur

    def _normalize_extracted_url(url: str) -> str:
        clean = (url or "").strip().strip(",;")
        if not clean or not clean.lower().startswith(("http://", "https://")):
            return ""
        try:
            parsed = urlsplit(clean)
            encoded_path = quote(parsed.path, safe="/%:@+~!*()$,.-_")
            encoded_query = quote(parsed.query, safe="=&%:@+~!*()$,.-_")
            encoded_fragment = quote(parsed.fragment, safe="%:@+~!*()$,.-_")
            return urlunsplit((parsed.scheme, parsed.netloc, encoded_path, encoded_query, encoded_fragment))
        except Exception:
            return clean.replace(" ", "%20")

    def _push(value: Any) -> None:
        if value is None:
            return

        if isinstance(value, (list, tuple, set)):
            if normalized_mode == "string":
                return
            for item in value:
                if array_item_url_path:
                    nested = _nested_from_obj(item, array_item_url_path)
                    _push(nested)
                else:
                    _push(item)
            return

        if isinstance(value, dict):
            if normalized_mode == "string":
                return
            if object_url_path:
                nested = _nested_from_obj(value, object_url_path)
                _push(nested)
                return
            for key in _IMAGE_URL_KEYS:
                v = value.get(key)
                if isinstance(v, str) and v.strip():
                    normalized = _normalize_extracted_url(v)
                    if normalized:
                        urls.append(normalized)
            return

        if isinstance(value, str):
            if normalized_mode == "array":
                return
            text = value.strip()
            if not text:
                return

            # Handle JSON string payloads, e.g. '["https://...","https://..."]'
            if (text.startswith("[") and text.endswith("]")) or (text.startswith("{") and text.endswith("}")):
                try:
                    parsed = json.loads(text)
                except Exception:
                    parsed = None
                if parsed is not None:
                    _push(parsed)

            delimiter_chars = ",;|" + (extra_delimiters or "")
            split_pattern = "[" + re.escape(delimiter_chars) + r"\r\n\t]+"
            parts = [p.strip() for p in re.split(split_pattern, text) if p and p.strip()]

            added_from_split = 0
            for part in parts:
                if part.lower().startswith(("http://", "https://")):
                    normalized = _normalize_extracted_url(part)
                    if normalized:
                        urls.append(normalized)
                        added_from_split += 1

            # Fallback regex only when split-based extraction found nothing.
            if added_from_split == 0:
                matches = _URL_REGEX.findall(text)
                if matches:
                    for m in matches:
                        normalized = _normalize_extracted_url(m)
                        if normalized:
                            urls.append(normalized)
                elif text.lower().startswith(("http://", "https://")):
                    normalized = _normalize_extracted_url(text)
                    if normalized:
                        urls.append(normalized)
            elif text.lower().startswith(("http://", "https://")) and len(parts) == 1:
                normalized = _normalize_extracted_url(text)
                if normalized:
                    urls.append(normalized)

    _push(raw_value)

    # Normalize and de-duplicate while preserving order.
    normalized: List[str] = []
    seen: Set[str] = set()
    for u in urls:
        clean = _normalize_extracted_url(u)
        if not clean:
            continue
        if clean not in seen:
            seen.add(clean)
            normalized.append(clean)
    return normalized


def _is_likely_image_url(url: str) -> bool:
    candidate = (url or "").lower()
    if not candidate.startswith(("http://", "https://")):
        return False
    if re.search(r"\.(png|jpe?g|gif|webp|bmp|svg|avif)(\?|#|$)", candidate):
        return True
    if re.search(r"(\/image\/|\/images\/|\/img\/|thumbnail|thumb|cdn)", candidate):
        return True
    return False


def _auto_detect_image_urls_from_payload(payload: Any) -> List[str]:
    """Best-effort fallback when configured image path returns nothing useful."""
    found: List[str] = []

    def _add_many(items: List[str]) -> None:
        for item in items:
            if item and item not in found:
                found.append(item)

    def _walk(value: Any) -> None:
        if value is None:
            return
        if isinstance(value, dict):
            # Prioritize image-like keys first.
            for k, v in value.items():
                key = str(k).lower()
                if any(h in key for h in _LIKELY_IMAGE_KEY_HINTS):
                    _add_many(_extract_image_urls(v, mode="auto", extra_delimiters=",;|"))
            for v in value.values():
                _walk(v)
            return
        if isinstance(value, (list, tuple, set)):
            for item in value:
                _walk(item)
            return
        if isinstance(value, str):
            _add_many(_extract_image_urls(value, mode="string", extra_delimiters=",;|"))

    _walk(payload)
    likely = [u for u in found if _is_likely_image_url(u)]
    return likely if likely else found


class FieldMapper:
    """Map fields from external API to internal Product model"""
    
    @staticmethod
    def get_nested_value(data: Dict, path: str, default: Any = None) -> Any:
        """
        Get nested value from dict using dot notation
        
        Examples:
            get_nested_value(data, "product.title") -> data["product"]["title"]
            get_nested_value(data, "variants[0].price") -> data["variants"][0]["price"]
            get_nested_value(data, "images[*].src") -> [img["src"] for img in data["images"]]
        """
        try:
            # Handle array notation
            if "[*]" in path:
                parts = path.split("[*]")
                base_path = parts[0]
                value = FieldMapper.get_nested_value(data, base_path, [])
                
                if not isinstance(value, list):
                    return default
                
                # Get remaining path
                if len(parts) > 1 and parts[1]:
                    remaining_path = parts[1].lstrip(".")
                    return [FieldMapper.get_nested_value(item, remaining_path, default) for item in value]
                return value
            
            # Handle index notation
            if "[" in path and "]" in path:
                base_path, rest = path.split("[", 1)
                index, remaining = rest.split("]", 1)
                index = int(index)
                
                value = FieldMapper.get_nested_value(data, base_path, [])
                if not isinstance(value, list) or len(value) <= index:
                    return default
                
                value = value[index]
                if remaining.startswith("."):
                    return FieldMapper.get_nested_value(value, remaining[1:], default)
                return value
            
            # Handle dot notation
            keys = path.split(".")
            value = data
            for key in keys:
                if isinstance(value, dict):
                    value = value.get(key, default)
                else:
                    return default
            
            return value if value is not None else default
            
        except (KeyError, IndexError, ValueError, TypeError):
            return default
    
    @staticmethod
    def map_product(data: Dict, mapping: Dict[str, str]) -> Dict:
        """
        Map external product data to internal format
        
        Args:
            data: External product data
            mapping: Field mapping configuration
        
        Returns:
            Mapped product data
        """
        mapped = {}
        
        for internal_field, external_path in mapping.items():
            value = FieldMapper.get_nested_value(data, external_path)
            
            # Type conversion
            if internal_field == "images" and not isinstance(value, list):
                value = [value] if value else []
            
            mapped[internal_field] = value
        
        return mapped


class ExternalAPIConnector:
    """Connect to external e-commerce APIs"""
    
    def __init__(self, config: Dict):
        """
        Initialize connector
        
        Args:
            config: API configuration from Organization.product_sync_config
        """
        self.config = config
        # Support both old format (endpoints.list) and new format (api_url)
        self.endpoints = config.get("endpoints", {})
        self.api_url = config.get("api_url", self.endpoints.get("list", ""))
        self.auth = config.get("auth", {})
        self.field_mapping = config.get("field_mapping", {})
        self.field_mappings = config.get("field_mappings", [])  # New format
        self.products_path = config.get("products_path", "")
        self.complete_snapshot = True
        self.product_id_path = config.get("product_id_path", "id")
        self.product_name_path = config.get("product_name_path", "name")
        self.product_description_path = config.get("product_description_path", "description")
        # Detail enrichment (optional)
        self.detail_api_url = (config.get("detail_api_url") or "").strip() or self.endpoints.get("detail")
        self.detail_path = (config.get("detail_path") or "").strip()
        self.detail_enabled = bool(config.get("detail_enabled")) and bool(self.detail_api_url)
        self.detail_id_path = (config.get("detail_id_path") or "").strip() or self.product_id_path
        self.detail_timeout_sec = float(config.get("detail_timeout_sec") or 30.0)
        self.detail_retry_max = int(config.get("detail_retry_max") or 3)
        self.detail_rate_limit_rps = float(config.get("detail_rate_limit_rps") or 2.0)
    
    def _get_headers(self) -> Dict[str, str]:
        """Get authentication headers"""
        headers = {}
        
        auth_type = self.auth.get("type")
        if auth_type == "api_key":
            header_name = self.auth.get("header", "Authorization")
            api_key = self.auth.get("value")
            if api_key:
                headers[header_name] = api_key
        elif auth_type == "bearer":
            token = self.auth.get("value")
            if token:
                headers["Authorization"] = f"Bearer {token}"
        
        return headers
    
    def _get_nested_value(self, data: Dict, path: str) -> any:
        """Get nested value from dict using dot notation path"""
        if not path:
            return data
        
        parts = path.split(".")
        value = data
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return None
        return value
    
    async def fetch_products_with_client(
        self,
        client: httpx.AsyncClient,
        updated_since: Optional[str] = None,
    ) -> List[Dict]:
        """
        Fetch products using an existing httpx client (reuse connection for list + details).
        """
        list_endpoint = self.api_url or self.endpoints.get("list")
        if not list_endpoint:
            raise ValueError("Missing API URL in configuration")

        headers = self._get_headers()
        params: Dict[str, Any] = {}
        if updated_since and self.config.get("supports_delta"):
            params["updated_since"] = updated_since

        response = await client.get(list_endpoint, headers=headers, params=params or None)
        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict) and (data.get("success") is False or data.get("error")):
            raise ValueError("API nguồn báo lỗi khi đọc danh mục")

        products = data
        if not isinstance(data, list):
            paths = [self.products_path] if self.products_path else ["products", "data", "items"]
            products = next((value for path in paths
                             if isinstance(value := self._get_nested_value(data, path), list)), None)
        if not isinstance(products, list):
            raise ValueError("API nguồn không trả về danh sách sản phẩm ở đường dẫn đã cấu hình")

        query = {key.lower() for key in parse_qs(urlsplit(list_endpoint).query)}
        paging_params = {"page", "limit", "offset", "skip", "cursor", "per_page", "page_size"}
        self.complete_snapshot = "next" not in response.links and not query.intersection(paging_params)
        if isinstance(data, dict):
            for meta in (data, data.get("pagination"), data.get("meta")):
                if not isinstance(meta, dict):
                    continue
                total = meta.get("total")
                if (any(meta.get(key) for key in ("next", "next_page", "next_cursor", "has_more", "has_next"))
                        or isinstance(total, int) and total > len(products)):
                    self.complete_snapshot = False
        return products

    async def fetch_products(self, updated_since: Optional[str] = None) -> List[Dict]:
        """
        Fetch products from external API. Pagination and ``limit`` belong in
        ``api_url`` query string (or upstream route defaults) — we do not append
        ``page`` / ``limit`` / ``skip``.

        When ``supports_delta`` is True, ``updated_since`` is sent as a query param.
        """
        timeout = httpx.Timeout(30.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            return await self.fetch_products_with_client(client, updated_since)

    def _unwrap_detail_json(self, data: Any) -> Optional[Dict[str, Any]]:
        if not isinstance(data, dict):
            return None
        if self.detail_path:
            inner = self._get_nested_value(data, self.detail_path)
            return inner if isinstance(inner, dict) else None
        return data

    async def fetch_product_detail_http(
        self,
        client: httpx.AsyncClient,
        product_id: str,
        limiter: Optional[SimpleAsyncRateLimiter] = None,
    ) -> Optional[Dict[str, Any]]:
        """GET detail by id; returns unwrapped product dict or None."""
        if not self.detail_api_url:
            return None
        url = str(self.detail_api_url).replace("{id}", str(product_id))
        headers = self._get_headers()
        if limiter:
            await limiter.throttle()
        delay = 0.5
        for attempt in range(self.detail_retry_max + 1):
            try:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                raw = response.json()
                unwrapped = self._unwrap_detail_json(raw)
                if isinstance(unwrapped, dict):
                    return unwrapped
                if isinstance(raw, dict):
                    return raw
                return None
            except httpx.HTTPError as e:
                if attempt >= self.detail_retry_max:
                    logger.warning("Detail fetch failed id=%s: %s", product_id, e)
                    return None
                await asyncio.sleep(delay)
                delay = min(delay * 2.0, 8.0)
        return None
    
    async def fetch_product_detail(self, product_id: str) -> Optional[Dict]:
        """Fetch detailed product data"""
        detail_endpoint = self.detail_api_url or self.endpoints.get("detail")
        if not detail_endpoint:
            return None
        timeout = httpx.Timeout(self.detail_timeout_sec)
        async with httpx.AsyncClient(timeout=timeout) as client:
            return await self.fetch_product_detail_http(client, product_id, None)


class ProductSyncService:
    """Main product sync service"""

    @staticmethod
    async def sync_organization_products(
        db: AsyncSession,
        organization_id: uuid.UUID,
        dry_run: bool = False,
        use_delta: bool = True,
        job_id: Optional[str] = None,
        triggered_by: str = "manual",
    ) -> Dict[str, Any]:
        """
        Sync all products for an organization.

        Args:
            dry_run: When True, preview changes without committing to DB.
            use_delta: When True and org config has ``supports_delta=True``,
                pass ``last_sync_at`` as ``updated_since`` to the external API
                for faster partial/incremental sync.
            job_id: Persist a checkpoint so a worker can resume the same source snapshot.
            triggered_by: metadata for logs (manual / scheduled / queue).

        Returns:
            Stats dict: {"created": N, "updated": N, "errors": N, "deactivated": N, "dry_run": bool}
        """
        # Get organization
        result = await db.execute(
            select(Organization).where(Organization.id == organization_id)
        )
        org = result.scalar_one_or_none()

        if not org or not org.product_sync_config:
            raise ValueError("Organization not found or sync not configured")

        config = org.product_sync_config
        connector = ExternalAPIConnector(config)

        # Determine delta window
        updated_since: Optional[str] = None
        if use_delta and config.get("supports_delta") and config.get("last_sync_at"):
            updated_since = config["last_sync_at"]
            logger.info(f"Delta sync for org {organization_id} since {updated_since}")

        embedding_svc = await get_embedding_service(db, organization_id)

        stats: Dict[str, Any] = {
            "created": 0,
            "updated": 0,
            "errors": 0,
            "deactivated": 0,
            "dry_run": dry_run,
            "triggered_by": triggered_by,
            "detail_fetch_failures": 0,
        }

        redis = None
        checkpoint = {}
        if job_id:
            from app.core.redis import get_redis

            redis = await get_redis()
            raw_cp = await redis.get(f"product_sync:cp:{job_id}")
            if raw_cp:
                try:
                    checkpoint = json.loads(raw_cp)
                except (ValueError, TypeError):
                    pass

        started_at = datetime.now(timezone.utc)
        try:
            timeout = httpx.Timeout(connector.detail_timeout_sec)
            async with httpx.AsyncClient(timeout=timeout) as client:
                products = await connector.fetch_products_with_client(client, updated_since)
                external_ids = [connector._get_nested_value(item, connector.product_id_path) for item in products]
                valid_ids = all(isinstance(value, (str, int)) and not isinstance(value, bool)
                                and value and str(value).strip() for value in external_ids)
                seen_external_ids = {str(value) for value in external_ids if value}
                snapshot = sha256(json.dumps(products, sort_keys=True).encode()).hexdigest() if job_id else None
                start_index = 0
                if snapshot and isinstance(checkpoint, dict) and checkpoint.get("snapshot") == snapshot:
                    index = checkpoint.get("idx")
                    if isinstance(index, int) and 0 <= index <= len(products):
                        start_index = index

                if products:
                    limiter = SimpleAsyncRateLimiter(connector.detail_rate_limit_rps)
                    pending_embeddings: List[Tuple[uuid.UUID, str]] = []
                    for idx, product_data in enumerate(products):
                        if idx < start_index:
                            continue

                        # Emit progress occasionally or on last item
                        if idx % 20 == 0 or idx == len(products) - 1:
                            from app.services.notification_service import sync_notification_manager
                            # We fire-and-forget the async task to avoid blocking the sync loop
                            import asyncio
                            asyncio.create_task(
                                sync_notification_manager.notify_sync_progress(
                                    org_id=str(organization_id),
                                    processed=idx + 1,
                                    total=len(products),
                                    job_id=job_id or "unknown",
                                )
                            )

                        try:
                            list_payload = product_data
                            detail_payload: Optional[Dict[str, Any]] = None
                            ext_id = str(
                                connector._get_nested_value(product_data, connector.product_id_path) or ""
                            )
                            detail_key = str(
                                connector._get_nested_value(product_data, connector.detail_id_path) or ext_id
                            )
                            if connector.detail_enabled and detail_key:
                                detail_payload = await connector.fetch_product_detail_http(
                                    client, detail_key, limiter
                                )
                                if detail_payload is None:
                                    stats["detail_fetch_failures"] += 1
                            merged = deep_merge_product_payload(list_payload, detail_payload)

                            if dry_run:
                                check = await db.execute(
                                    select(Product)
                                    .where(
                                        Product.organization_id == organization_id,
                                        Product.external_id == ext_id,
                                    )
                                    .order_by(Product.updated_at.desc(), Product.id)
                                    .limit(1)
                                )
                                if check.scalar_one_or_none() is None:
                                    stats["created"] += 1
                                else:
                                    stats["updated"] += 1
                            else:
                                sync_result = await ProductSyncService.sync_single_product(
                                    db=db,
                                    organization_id=organization_id,
                                    product_data=merged,
                                    connector=connector,
                                    embedding_service=embedding_svc,
                                    defer_embedding=True,
                                    list_payload=list_payload,
                                    detail_payload=detail_payload,
                                )
                                if sync_result.pending_embedding_text:
                                    pending_embeddings.append(
                                        (sync_result.product_id, sync_result.pending_embedding_text)
                                    )
                                if sync_result.is_new:
                                    stats["created"] += 1
                                else:
                                    stats["updated"] += 1

                                if pending_embeddings and (idx + 1) % SYNC_CHECKPOINT_BATCH == 0:
                                    await ProductSyncService._flush_embedding_batch(
                                        db, embedding_svc, pending_embeddings
                                    )
                                    pending_embeddings.clear()
                                    await db.commit()
                                    if job_id and redis is not None and not stats["errors"]:
                                        await redis.set(
                                            f"product_sync:cp:{job_id}",
                                            json.dumps({"idx": idx + 1, "snapshot": snapshot}),
                                            ex=86400,
                                        )
                        except Exception as e:
                            logger.error(f"Error syncing product: {e}")
                            stats["errors"] += 1

                    if not dry_run and pending_embeddings:
                        await ProductSyncService._flush_embedding_batch(
                            db, embedding_svc, pending_embeddings
                        )
                        await db.commit()
                    elif not dry_run:
                        await db.commit()

                if updated_since is None and connector.complete_snapshot and valid_ids and not stats["errors"]:
                    stats["deactivated"] = await ProductSyncService._deactivate_missing_products(
                        db, organization_id, seen_external_ids, started_at, dry_run=dry_run,
                    )
                if job_id and redis is not None and not stats["errors"]:
                    await redis.delete(f"product_sync:cp:{job_id}")

        except Exception as e:
            logger.error(f"Error fetching products: {e}")
            await db.rollback()
            stats["errors"] += 1

        return stats

    @staticmethod
    async def _deactivate_missing_products(
        db: AsyncSession,
        organization_id: uuid.UUID,
        seen_external_ids: Set[str],
        started_at: datetime,
        *,
        dry_run: bool = False,
    ) -> int:
        """Hide synced products missing from a validated full catalog."""
        conditions = (
            Product.organization_id == organization_id,
            Product.synced_at <= started_at,
            Product.source_removed_at.is_(None),
            Product.deleted_at.is_(None),
            Product.external_id.notin_(seen_external_ids),
        )
        if dry_run:
            return await db.scalar(select(func.count()).select_from(Product).where(*conditions)) or 0
        result = await db.execute(update(Product).where(*conditions)
                                  .values(is_active=False, source_removed_at=started_at))
        await db.commit()
        return result.rowcount
    
    @staticmethod
    async def _flush_embedding_batch(
        db: AsyncSession,
        embedding_service: EmbeddingService,
        items: List[Tuple[uuid.UUID, str]],
    ) -> None:
        """
        Gọi API embedding theo lô: OpenAI/DeepSeek dùng batch (1 request / chunk);
        Gemini từng cái + delay + retry 429. Giảm spike rate limit khi đồng bộ nhiều SP.
        """
        if not items:
            return
        chunk_size = max(1, settings.EMBEDDING_SYNC_CHUNK_SIZE)
        pause = settings.EMBEDDING_SYNC_CHUNK_PAUSE_SEC
        gem_delay = settings.EMBEDDING_SYNC_GEMINI_DELAY_SEC
        provider = embedding_service.provider

        for start in range(0, len(items), chunk_size):
            chunk = items[start : start + chunk_size]
            ids = [c[0] for c in chunk]
            texts = [c[1] for c in chunk]

            try:
                if provider in ("openai", "deepseek", "cloudflare"):
                    vecs = await _async_retry_on_rate_limit(
                        lambda: embedding_service.generate_embeddings_batch(texts)
                    )
                else:
                    vecs = []
                    for j, t in enumerate(texts):
                        if j > 0:
                            await asyncio.sleep(gem_delay)
                        vec = await _async_retry_on_rate_limit(
                            lambda tt=t: embedding_service.generate_embedding(tt)
                        )
                        vecs.append(vec)
            except Exception as e:
                logger.warning(
                    "Embedding batch thất bại (chunk %s–%s), thử từng sản phẩm: %s",
                    start,
                    start + len(chunk) - 1,
                    e,
                )
                for pid, t in zip(ids, texts):
                    try:
                        vec = await _async_retry_on_rate_limit(
                            lambda tt=t: embedding_service.generate_embedding(tt)
                        )
                        await db.execute(
                            update(Product).where(Product.id == pid).values(embedding=vec)
                        )
                    except Exception as e2:
                        logger.warning(
                            "Embedding failed product_id=%s: %s. %s",
                            pid,
                            e2,
                            _embedding_failure_hint(e2),
                        )
                await db.flush()
                if start + chunk_size < len(items) and pause > 0:
                    await asyncio.sleep(pause)
                continue

            for pid, vec in zip(ids, vecs):
                await db.execute(update(Product).where(Product.id == pid).values(embedding=vec))
            await db.flush()
            if start + chunk_size < len(items) and pause > 0:
                await asyncio.sleep(pause)

    @staticmethod
    async def sync_single_product(
        db: AsyncSession,
        organization_id: uuid.UUID,
        product_data: Dict,
        embedding_service: EmbeddingService,
        connector: Optional[ExternalAPIConnector] = None,
        org_config: Optional[Dict] = None,
        defer_embedding: bool = False,
        list_payload: Optional[Dict[str, Any]] = None,
        detail_payload: Optional[Dict[str, Any]] = None,
    ) -> SyncProductResult:
        """Sync a single product using 7-group canonical mapping.

        Can be called from both the pull-sync pipeline (connector already built)
        and the inbound webhook handler (pass org_config; connector built here).

        ``defer_embedding=True`` (pull sync): does not call embedding API here;
        returns ``pending_embedding_text`` for ``_flush_embedding_batch``.

        Returns:
            SyncProductResult(is_new, product_id, pending_embedding_text or None).
        """
        from app.services.grouped_mapping_engine import GroupedMappingEngine
        from app.services.embedding_builder import EmbeddingBuilder
        from app.models.product_category import ProductCategory

        if connector is None:
            if org_config is None:
                raise ValueError("Either connector or org_config must be provided")
            connector = ExternalAPIConnector(org_config)

        config = connector.config

        # --- 1. Extract external_id (always top-level path) ---
        identity_payload = list_payload if list_payload is not None else product_data
        external_id = connector._get_nested_value(identity_payload, connector.product_id_path)
        if not external_id:
            raise ValueError("Product must have an ID")
        source_active = identity_payload.get("catalog_active")

        # --- 2. Map via GroupedMappingEngine (7 canonical groups) ---
        has_grouped_mappings = bool(config.get("mappings"))
        if has_grouped_mappings:
            engine = GroupedMappingEngine.from_org_config(config)
            if list_payload is not None:
                mapped = engine.run_dual(list_payload, detail_payload)
            else:
                mapped = engine.run(product_data)

            name = mapped.search.get("name") or "Unnamed Product"
            description = mapped.search.get("description") or ""
            brand = mapped.search.get("brand")
            thumbnail_url = mapped.media.get("thumbnail")
            raw_images = mapped.media.get("images") or []
            base_price = mapped.pricing.get("base_price")
            avg_rating = mapped.reviews.get("average_rating")
        else:
            # Backward compat: old path-based config
            name = connector._get_nested_value(product_data, connector.product_name_path) or "Unnamed Product"
            description = connector._get_nested_value(product_data, connector.product_description_path) or ""
            brand = None
            thumbnail_url = None
            raw_images = []
            base_price = None
            avg_rating = None

        # --- 3. Extract images (reuse existing robust logic) ---
        if not has_grouped_mappings:
            images_path = config.get("product_images_path", "images")
            raw_images = FieldMapper.get_nested_value(product_data, images_path) or []

        image_extract_mode = config.get("image_url_extract_mode", "auto")
        image_url_delimiters = config.get("image_url_delimiters")
        image_object_url_path = config.get("image_object_url_path")
        image_array_item_url_path = config.get("image_array_item_url_path")
        images = _extract_image_urls(
            raw_images,
            mode=str(image_extract_mode),
            extra_delimiters=str(image_url_delimiters) if image_url_delimiters is not None else None,
            object_url_path=str(image_object_url_path) if image_object_url_path is not None else None,
            array_item_url_path=str(image_array_item_url_path) if image_array_item_url_path is not None else None,
        )
        if not images or not any(_is_likely_image_url(u) for u in images):
            auto_images = _auto_detect_image_urls_from_payload(product_data)
            if auto_images:
                images = auto_images

        # Resolve thumbnail: explicit > first image
        if not thumbnail_url and images:
            thumbnail_url = images[0]

        # --- 4. Category upsert (if grouped mappings) ---
        category_id = None
        if has_grouped_mappings and mapped.category.get("category_name"):
            cat_data = mapped.category
            cat_name = cat_data.get("category_name", "")
            cat_path = cat_data.get("category_path") or cat_name
            source_cat_id = str(cat_data.get("category_id") or cat_name)

            # Safety: coerce to string (guard against dict/list leaking through)
            if isinstance(cat_name, dict):
                cat_name = cat_name.get("name") or cat_name.get("title") or str(cat_name)
            if isinstance(cat_path, dict):
                cat_path = cat_path.get("name") or str(cat_path)
            cat_name = str(cat_name) if cat_name else ""
            cat_path = str(cat_path) if cat_path else cat_name
            source_cat_id = str(source_cat_id)

            # Upsert category
            result = await db.execute(
                select(ProductCategory).where(
                    ProductCategory.organization_id == organization_id,
                    ProductCategory.source_cat_id == source_cat_id,
                )
            )
            category = result.scalar_one_or_none()
            if category:
                category.name = cat_name
                category.full_path = cat_path
            else:
                category = ProductCategory(
                    organization_id=organization_id,
                    source_cat_id=source_cat_id,
                    name=cat_name,
                    full_path=cat_path,
                    description=cat_data.get("category_desc"),
                    raw_data=cat_data,
                )
                db.add(category)
                await db.flush()
            category_id = category.id

        # --- 5. Upsert Product ---
        result = await db.execute(
            select(Product)
            .where(
                Product.organization_id == organization_id,
                Product.external_id == str(external_id),
            )
            .order_by(Product.updated_at.desc(), Product.id)
            .limit(1)
            .with_for_update()
        )
        product = result.scalar_one_or_none()
        is_new = product is None

        if product:
            if product.deleted_at:
                return SyncProductResult(False, product.id, None)
            if product.source_removed_at:
                product.source_removed_at = None
                product.is_active = True
            if isinstance(source_active, bool):
                product.is_active = source_active
            product.name = name
            product.description = description
            product.thumbnail_url = thumbnail_url
            product.brand = brand
            product.base_price = base_price
            product.average_rating = avg_rating
            product.category_id = category_id
            product.images = images
            product.extra_data = product_data
            product.synced_at = datetime.now(timezone.utc)
        else:
            product = Product(
                organization_id=organization_id,
                external_id=str(external_id),
                name=name,
                description=description,
                thumbnail_url=thumbnail_url,
                brand=brand,
                base_price=base_price,
                average_rating=avg_rating,
                category_id=category_id,
                images=images,
                extra_data=product_data,
                is_active=source_active if isinstance(source_active, bool) else True,
                synced_at=datetime.now(timezone.utc),
            )
            db.add(product)

        await db.flush()

        # --- 6. Backward compat: EAV field values (if old config) ---
        if not has_grouped_mappings:
            field_defs = await FieldMappingService.get_field_definitions(db, organization_id)
            if field_defs:
                mapped_values = FieldMappingService.map_external_data(product_data, field_defs)
                if mapped_values:
                    await FieldMappingService.set_product_field_values(
                        db=db,
                        product_id=product.id,
                        field_values=mapped_values,
                        auto_commit=False,
                    )

        # --- 7. Build embedding text ---
        if has_grouped_mappings:
            builder = EmbeddingBuilder()
            embedding_text = builder.build_product_embedding_text(mapped)
        else:
            product_with_fields = await FieldMappingService.get_product_with_fields(db, product.id)
            field_defs = await FieldMappingService.get_field_definitions(db, organization_id)
            if product_with_fields and field_defs:
                embedding_text = FieldMappingService.prepare_embedding_text(product_with_fields, field_defs)
            else:
                embedding_text = embedding_service.prepare_product_text(name=name, description=description)

        pending_text = embedding_text.strip() or None

        if defer_embedding:
            product.embedding = None
            await db.flush()
        else:
            try:
                embedding = await embedding_service.generate_embedding(embedding_text)
                product.embedding = embedding
            except Exception as e:
                product.embedding = None
                logger.warning(
                    "Embedding failed for product external_id=%s org=%s: %s. %s",
                    external_id, organization_id, e, _embedding_failure_hint(e),
                )
            await db.flush()

        # --- 8. Sync variants ---
        if has_grouped_mappings and mapped.variants:
            await ProductSyncService._sync_variants_from_mapped(db, product.id, mapped.variants)
        else:
            variants_data = connector._get_nested_value(product_data, "variants") or []
            await ProductSyncService._sync_variants(db, product.id, variants_data)

        if defer_embedding:
            return SyncProductResult(is_new, product.id, pending_text)
        return SyncProductResult(is_new, product.id, None)

    @staticmethod
    async def _sync_variants(
        db: AsyncSession,
        product_id: uuid.UUID,
        variants_data: List[Dict],
    ):
        """Sync product variants (legacy) — replaces all existing variants."""
        await db.execute(
            delete(ProductVariant).where(ProductVariant.product_id == product_id)
        )
        await db.flush()

        for variant_data in variants_data:
            variant = ProductVariant(
                product_id=product_id,
                sku=variant_data.get("sku"),
                price=str(variant_data.get("price", "")),
                stock=str(variant_data.get("stock", "")),
                attributes=variant_data.get("attributes", {}),
            )
            db.add(variant)

    @staticmethod
    async def _sync_variants_from_mapped(
        db: AsyncSession,
        product_id: uuid.UUID,
        mapped_variants: List[Dict],
    ):
        """Sync product variants from GroupedMappingEngine output."""
        await db.execute(
            delete(ProductVariant).where(ProductVariant.product_id == product_id)
        )
        await db.flush()

        for v_data in mapped_variants:
            price_val = v_data.get("price")
            stock_val = v_data.get("stock")
            variant = ProductVariant(
                product_id=product_id,
                sku=v_data.get("sku"),
                price=str(price_val) if price_val is not None else None,
                stock=str(stock_val) if stock_val is not None else None,
                attributes=v_data.get("attributes", {}),
            )
            db.add(variant)


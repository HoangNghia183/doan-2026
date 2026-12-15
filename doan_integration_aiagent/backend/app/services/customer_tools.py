"""Customer Tools — product lookup tools for the customer chatbot agent.

Provides structured product queries beyond RAG similarity search so the
customer chatbot can answer precise questions about price, stock, and
product details.

Catalog summary (`get_product_summary`) is shared with the admin assistant
(admin_tools) so customer and admin see the same product counts / sync time.
"""
from __future__ import annotations

import logging
import re
import unicodedata
import json
import hashlib
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import select, func, cast, String

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Product, ProductFieldValue, ProductFieldDefinition
from app.models.product import ProductVariant
from app.core.redis import get_redis
from app.services.admin_tools import get_product_summary
from app.services.product_lookup_service import _build_stock_summary, search_products_scored
from app.services.api_key_service import ApiKeyService
from app.services.llm_router import llm_router

logger = logging.getLogger(__name__)
CACHE_TTL_SEARCH_PRODUCTS_SEC = 60

_CATEGORY_ALIAS_MAP: Dict[str, str] = {
    "đồ gỗ": "furniture",
    "do go": "furniture",
    "nội thất": "furniture",
    "noi that": "furniture",
    "furniture": "furniture",
    "điện thoại": "smartphones",
    "dien thoai": "smartphones",
    "phone": "smartphones",
    "smartphone": "smartphones",
    "smartphones": "smartphones",
    "laptop": "laptops",
    "máy tính": "laptops",
    "may tinh": "laptops",
    "tablet": "tablets",
    "áo": "mens-shirts",
    "ao": "mens-shirts",
    "shirt": "mens-shirts",
    "túi": "womens-bags",
    "tui": "womens-bags",
    "bag": "womens-bags",
    "giày": "mens-shoes",
    "giay": "mens-shoes",
    "shoe": "mens-shoes",
}

_FILTER_NORMALIZER_PROMPT = """Bạn là bộ chuẩn hóa filter truy vấn sản phẩm cho chatbot e-commerce.

Mục tiêu:
- Chuẩn hóa câu hỏi người dùng thành JSON filter để query DB an toàn.
- Không giải thích. Chỉ trả về JSON hợp lệ.

Known categories (slug):
{known_categories}

Trả về đúng JSON schema:
{{
  "normalized_query": "string",
  "category": "string|null",
  "is_count_query": true|false,
  "top_k": 1-20
}}

Quy tắc:
- "category" phải là 1 giá trị trong known categories nếu suy ra được; nếu không thì null.
- "is_count_query" = true nếu user hỏi số lượng/bao nhiêu/tổng số.
- "top_k" mặc định 8, giới hạn [1,20].
- Không markdown, không code fence.

User query:
{query}
"""


def _normalize_lookup_token(value: str) -> str:
    """Normalize lookup text: lowercase + remove non-alnum for robust name match."""
    return re.sub(r"[^a-z0-9]+", "", (value or "").strip().lower())


def _normalize_query_text(value: str) -> str:
    """
    Normalize free text for intent heuristics:
    - lowercase
    - strip accents (Vietnamese -> ASCII)
    - collapse non-alnum to spaces
    """
    raw = (value or "").strip().lower()
    no_accent = "".join(
        ch for ch in unicodedata.normalize("NFD", raw) if unicodedata.category(ch) != "Mn"
    )
    return re.sub(r"[^a-z0-9]+", " ", no_accent).strip()


# Chat-style fillers that break substring/ILIKE search if left in the query (e.g. "Bed ấy" vs "bed").
_CHAT_FILLER_WORDS_RE = re.compile(
    r"(?i)\b(ấy|này|nhỉ|nhé|ạ|đó|vậy|đi|đây|cái)\b"
)


def _normalize_widget_product_search_query(q: str) -> str:
    """Strip Vietnamese chat fillers so catalog search matches product text."""
    s = (q or "").strip()
    if not s:
        return s
    cleaned = _CHAT_FILLER_WORDS_RE.sub(" ", s)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned if cleaned else s


def _resolve_category_alias(value: Optional[str]) -> Optional[str]:
    """Normalize user-facing group/category to DB-friendly category value."""
    if not value:
        return None
    raw = value.strip().lower()
    if not raw:
        return None
    return _CATEGORY_ALIAS_MAP.get(raw, raw)


def _clean_category_value(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.startswith('"') and text.endswith('"') and len(text) >= 2:
        text = text[1:-1]
    return text.strip().lower() or None


async def _load_known_categories(db: AsyncSession, organization_id: UUID) -> List[str]:
    from app.models.product_category import ProductCategory
    q = (
        select(ProductCategory.name)
        .where(
            ProductCategory.organization_id == organization_id,
        )
        .distinct()
    )
    rows = (await db.execute(q)).scalars().all()
    categories: List[str] = []
    seen = set()
    for raw in rows:
        c = _clean_category_value(raw)
        if not c or c in seen:
            continue
        seen.add(c)
        categories.append(c)
    return categories


async def _normalize_filter_with_llm(
    db: AsyncSession,
    organization_id: UUID,
    query: str,
    known_categories: List[str],
) -> Dict[str, Any]:
    normalized_query = _normalize_widget_product_search_query(query.strip())
    fallback = {
        "normalized_query": normalized_query,
        "category": None,
        "is_count_query": bool(re.search(r"\b(bao nhieu|bao nhiêu|tong so|tổng số|so luong|số lượng)\b", _normalize_query_text(query))),
        "top_k": 8,
    }
    keys = await ApiKeyService.get_chat_keys_by_priority(
        db=db, organization_id=organization_id, decrypt=True
    )
    if not keys:
        return fallback

    key = keys[0]
    prompt = _FILTER_NORMALIZER_PROMPT.format(
        known_categories=", ".join(known_categories[:120]) or "(none)",
        query=query.strip(),
    )
    try:
        resp = await llm_router.generate(
            model=key.model_name or "gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            api_key=key.key_plain,
            provider=key.provider,
            base_url=key.base_url,
            max_tokens=600,
            temperature=0.0,
        )
        raw = (resp.content or "").strip()
        fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw)
        if fence:
            raw = fence.group(1).strip()
        else:
            obj = re.search(r"\{[\s\S]*\}", raw)
            if obj:
                raw = obj.group(0)
        parsed = json.loads(raw)
        category_raw = _resolve_category_alias(parsed.get("category"))
        category = category_raw if (category_raw and (not known_categories or category_raw in set(known_categories))) else None
        try:
            top_k = int(parsed.get("top_k", 8))
        except Exception:
            top_k = 8
        return {
            "normalized_query": str(parsed.get("normalized_query") or normalized_query).strip() or normalized_query,
            "category": category,
            "is_count_query": bool(parsed.get("is_count_query", fallback["is_count_query"])),
            "top_k": min(max(top_k, 1), 20),
        }
    except Exception as exc:
        logger.debug("LLM filter normalization failed: %s", exc)
        return fallback


def build_customer_query_spec(message: str, intent: Optional[str] = None) -> Dict[str, Any]:
    """
    Build a deterministic query spec from natural language.
    Translator layer can use this spec to select appropriate tool + params.
    """
    text = _normalize_query_text(message)
    product_group: Optional[str] = None

    # Prefer explicit aliases if present in sentence.
    for phrase in sorted(_CATEGORY_ALIAS_MAP.keys(), key=len, reverse=True):
        normalized_phrase = _normalize_query_text(phrase)
        if normalized_phrase and normalized_phrase in text:
            product_group = _CATEGORY_ALIAS_MAP[phrase]
            break

    is_count_query = bool(
        re.search(r"\b(bao nhieu|co bao nhieu|so luong|tong so|may)\b", text)
        and re.search(r"\b(san pham|mat hang)\b", text)
    ) or (intent == "product_count")

    return {
        "intent": intent,
        "original_query": message,
        "normalized_query": _normalize_widget_product_search_query(message),
        "product_group": _resolve_category_alias(product_group),
        "is_count_query": is_count_query,
    }


def _is_top_expensive_query(query: str) -> bool:
    """
    Detect "top expensive products" intent without hardcoding full phrases.

    Rule-based signal:
    - Price keyword appears (gia/price/cost)
    - Superlative/ranking keyword appears (cao nhat/dat nhat/highest/expensive/max)
      OR explicit "top N" pattern.
    """
    q = _normalize_query_text(query)
    if not q:
        return False

    has_price_signal = bool(
        re.search(r"\b(gia|price|cost|priced)\b", q)
    )
    has_rank_signal = bool(
        re.search(
            r"\b(cao nhat|dat nhat|highest|max|expensive|most expensive)\b",
            q,
        )
    )
    has_top_n_signal = bool(re.search(r"\btop\s*\d{1,2}\b", q))

    return has_price_signal and (has_rank_signal or has_top_n_signal)


async def _search_top_expensive_products(
    db: AsyncSession,
    organization_id: UUID,
    top_k: int,
) -> Dict[str, Any]:
    """Return top products sorted by max variant price DESC."""
    max_price_sq = (
        select(
            ProductVariant.product_id.label("product_id"),
            func.max(ProductVariant.price).label("max_price"),
        )
        .group_by(ProductVariant.product_id)
        .subquery()
    )

    query = (
        select(Product, max_price_sq.c.max_price)
        .join(max_price_sq, max_price_sq.c.product_id == Product.id)
        .where(
            Product.organization_id == organization_id,
            Product.is_active == True,  # noqa: E712
            max_price_sq.c.max_price.is_not(None),
        )
        .options(
            selectinload(Product.variants),
            selectinload(Product.field_values).selectinload(ProductFieldValue.field_definition),
        )
        .order_by(max_price_sq.c.max_price.desc())
        .limit(top_k)
    )
    rows = (await db.execute(query)).all()

    products: List[Dict[str, Any]] = []
    for product, max_price in rows:
        fields: Dict[str, Any] = {}
        # Legacy fields
        for fv in (product.field_values or []):
            if fv.field_definition:
                fields[fv.field_definition.field_label] = fv.value
                
        # New core fields
        if product.brand:
            fields["Brand"] = product.brand
        if product.category:
            fields["Category"] = product.category.name

        variants: List[Dict[str, Any]] = []
        for v in (product.variants or []):
            item: Dict[str, Any] = {}
            if v.sku:
                item["sku"] = v.sku
            if v.price is not None:
                item["price"] = v.price
            if v.stock is not None:
                item["stock"] = v.stock
            if v.attributes:
                item["attributes"] = v.attributes
            variants.append(item)

        stock_summary = _build_stock_summary(variants, fields)
        products.append(
            {
                "id": str(product.id),
                "external_id": product.external_id or "",
                "name": product.name or "",
                "description": product.description or "",
                "images": list(product.images) if product.images else [],
                "is_active": product.is_active,
                "synced_at": product.synced_at.isoformat() if product.synced_at else None,
                "exact_match": False,
                "stock_summary": stock_summary,
                "score": 1.0,
                "max_price": float(max_price) if max_price is not None else None,
                "fields": fields,
                "variants": variants,
            }
        )

    return {
        "query": "top_expensive",
        "products": products,
        "total": len(products),
        "exact_match_count": 0,
        "stock_summary": {
            "has_any_stock_data": any(
                bool((p.get("stock_summary") or {}).get("has_stock_data")) for p in products
            ),
            "in_stock_count": sum(
                1 for p in products if (p.get("stock_summary") or {}).get("in_stock") is True
            ),
        },
        "source": "top_expensive",
    }


async def get_product_details(
    db: AsyncSession,
    organization_id: UUID,
    product_name: str = "",
    top_k: int = 1,
) -> Dict[str, Any]:
    """Return full product details (all fields, variants, images) by name search."""
    if not product_name.strip():
        return {"found": False, "error": "Thiếu tên sản phẩm."}

    search_q = _normalize_widget_product_search_query(product_name)
    lookup = await search_products_scored(
        db=db,
        organization_id=organization_id,
        query=search_q,
        top_k=max(1, min(top_k, 10)),
        similarity_threshold=0.45,
    )
    products = lookup.get("products", [])
    if not products:
        return {"found": False, "query": product_name, "products": []}
    return {"found": True, "query": product_name, "products": products, "total": len(products), "source": lookup.get("source")}


async def search_products_by_category(
    db: AsyncSession,
    organization_id: UUID,
    category: str = "",
    limit: int = 5,
) -> Dict[str, Any]:
    """Search products filtered by category field value."""
    if not category.strip():
        return {"error": "Thiếu tên danh mục.", "products": [], "total": 0}

    from app.models.product_category import ProductCategory
    category_value = category.strip()
    query = (
        select(Product)
        .join(ProductCategory, ProductCategory.id == Product.category_id)
        .where(
            Product.organization_id == organization_id,
            Product.is_active == True,  # noqa: E712
            ProductCategory.name.ilike(f"%{category_value}%"),
        )
        .options(
            selectinload(Product.variants),
            selectinload(Product.category),
        )
        .limit(limit)
    )
    result = await db.execute(query)
    products = result.scalars().unique().all()

    out: List[Dict[str, Any]] = []
    for p in products:
        fields = {}
        # Legacy fields
        for fv in (p.field_values or []):
            if fv.field_definition:
                fields[fv.field_definition.field_label] = fv.value
                
        # New core fields
        if p.brand:
            fields["Brand"] = p.brand
        if p.category:
            fields["Category"] = p.category.name

        variants = []
        for v in (p.variants or []):
            vd: Dict[str, Any] = {}
            if v.price:
                vd["price"] = v.price
            if v.stock:
                vd["stock"] = v.stock
            if v.attributes:
                vd["attributes"] = v.attributes
            variants.append(vd)

        out.append({
            "id": str(p.id),
            "name": p.name,
            "images": list(p.images)[:2] if p.images else [],
            "fields": fields,
            "variants": variants,
        })

    return {"category": category, "products": out, "total": len(out)}


async def check_product_stock(
    db: AsyncSession,
    organization_id: UUID,
    product_name: str = "",
) -> Dict[str, Any]:
    """Check stock/availability for a product by name."""
    if not product_name.strip():
        return {"error": "Thiếu tên sản phẩm.", "found": False}

    search_q = _normalize_widget_product_search_query(product_name)
    lookup = await search_products_scored(
        db=db,
        organization_id=organization_id,
        query=search_q,
        top_k=1,
        similarity_threshold=0.45,
    )
    p = (lookup.get("products") or [None])[0]

    if not p:
        return {"found": False, "query": product_name}

    return {
        "found": True,
        "product_name": p.get("name"),
        "score": p.get("score", 0.0),
        "variants_stock": p.get("variants", []),
        "fields": p.get("fields", {}),
    }


async def search_products_catalog(
    db: AsyncSession,
    organization_id: UUID,
    query: str = "",
    top_k: int = 8,
) -> Dict[str, Any]:
    if not (query or "").strip():
        return {"query": "", "products": [], "total": 0, "error": "Thiếu từ khóa tìm kiếm."}

    known_categories = await _load_known_categories(db, organization_id)
    llm_spec = await _normalize_filter_with_llm(
        db=db,
        organization_id=organization_id,
        query=query,
        known_categories=known_categories,
    )

    normalized_query = llm_spec.get("normalized_query") or _normalize_widget_product_search_query(query.strip())
    resolved_category = _resolve_category_alias(llm_spec.get("category"))
    safe_top_k = min(max(int(llm_spec.get("top_k", top_k or 8)), 1), 20)
    cache_payload = f"{normalized_query.lower()}|{resolved_category or ''}|{safe_top_k}"
    cache_hash = hashlib.sha1(cache_payload.encode("utf-8")).hexdigest()
    cache_key = f"chat:org:{organization_id}:tool:search_products_catalog:{cache_hash}"

    redis_client = None
    try:
        redis_client = await get_redis()
        cached_raw = await redis_client.get(cache_key)
        if cached_raw:
            cached_data = json.loads(cached_raw)
            cached_data["cache_hit"] = True
            return cached_data
    except Exception as e:
        logger.debug("Redis cache read failed for search_products_catalog: %s", e)

    if resolved_category:
        cat_result = await search_products_by_category(
            db=db,
            organization_id=organization_id,
            category=resolved_category,
            limit=safe_top_k,
        )
        products = cat_result.get("products") or []
        result = {
            "query": normalized_query,
            "products": products,
            "total": int(cat_result.get("total", 0) or 0),
            "exact_match_count": 0,
            "stock_summary": {
                "has_any_stock_data": any(bool((p.get("stock_summary") or {}).get("has_stock_data")) for p in products),
                "in_stock_count": sum(1 for p in products if (p.get("stock_summary") or {}).get("in_stock") is True),
            },
            "source": "category_filter",
            "category": resolved_category,
            "filter_spec": llm_spec,
        }
    elif _is_top_expensive_query(normalized_query):
        result = await _search_top_expensive_products(
            db=db,
            organization_id=organization_id,
            top_k=safe_top_k,
        )
    else:
        result = await search_products_scored(
            db=db,
            organization_id=organization_id,
            query=normalized_query,
            top_k=safe_top_k,
            similarity_threshold=0.5,
        )
    if "filter_spec" not in result:
        result["filter_spec"] = llm_spec

    try:
        if redis_client is not None:
            await redis_client.setex(cache_key, CACHE_TTL_SEARCH_PRODUCTS_SEC, json.dumps(result, ensure_ascii=False))
    except Exception as e:
        logger.debug("Redis cache write failed for search_products_catalog: %s", e)

    return result


CUSTOMER_TOOLS: Dict[str, Any] = {
    "get_product_summary": {
        "fn": get_product_summary,
        "description": (
            "Tổng hợp danh mục sản phẩm: tổng số, đang hoạt động, tạm ngưng, lần đồng bộ cuối. "
            "Bắt buộc dùng khi khách hỏi có bao nhiêu sản phẩm, số lượng SP, SP đang hoạt động, tổng tồn kho danh mục. "
            "Khi khách hỏi theo NHÓM/DANH MỤC cụ thể (vd 'nhóm Máy tính') truyền params: {\"product_group\": \"tên nhóm\"}. "
            "Khi hỏi chung không cần product_group."
        ),
        "parameters": {
            "product_group": {
                "type": "string",
                "description": "Tên nhóm/danh mục nếu khách hỏi theo nhóm; bỏ trống nếu hỏi tổng toàn cửa hàng",
            },
        },
        "required": [],
    },
    "get_product_details": {
        "fn": get_product_details,
        "description": (
            "Lấy thông tin chi tiết sản phẩm (giá, hình ảnh, thuộc tính, tồn kho) theo tên. "
            "Dùng khi khách hỏi cụ thể về 1 sản phẩm."
        ),
        "parameters": {
            "product_name": {"type": "string", "description": "Tên sản phẩm cần tra cứu"},
            "top_k": {"type": "integer", "description": "Số sản phẩm trả về (mặc định 1)"},
        },
        "required": ["product_name"],
    },
    "search_products_catalog": {
        "fn": search_products_catalog,
        "description": (
            "Tool tra cứu sản phẩm thống nhất theo từ khóa/mô tả/tên model. "
            "Trả danh sách sản phẩm đã sắp xếp theo score liên quan giảm dần."
        ),
        "parameters": {
            "query": {"type": "string", "description": "Từ khóa hoặc mô tả sản phẩm cần tìm"},
            "top_k": {"type": "integer", "description": "Số sản phẩm tối đa (mặc định 8)"},
        },
        "required": ["query"],
    },
    "search_products_by_category": {
        "fn": search_products_by_category,
        "description": (
            "Tìm sản phẩm theo danh mục/nhóm sản phẩm. "
            "Dùng khi khách hỏi về 1 loại sản phẩm (VD: điện thoại, laptop, áo)."
        ),
        "parameters": {
            "category": {"type": "string", "description": "Tên danh mục sản phẩm"},
            "limit": {"type": "integer", "description": "Số sản phẩm tối đa (mặc định 5)"},
        },
        "required": ["category"],
    },
    "check_product_stock": {
        "fn": check_product_stock,
        "description": (
            "Kiểm tra tồn kho/tình trạng còn hàng của sản phẩm. "
            "Dùng khi khách hỏi sản phẩm còn hàng không, còn bao nhiêu."
        ),
        "parameters": {
            "product_name": {"type": "string", "description": "Tên sản phẩm cần kiểm tra"},
        },
        "required": ["product_name"],
    },
}

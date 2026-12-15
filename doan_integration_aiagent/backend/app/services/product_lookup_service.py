from __future__ import annotations

from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.embedding import get_embedding_service
from app.services.rag_engine import RAGEngine


def _normalize_text_token(value: str) -> str:
    return "".join(ch for ch in (value or "").strip().lower() if ch.isalnum())


def _build_stock_summary(variants: List[Dict[str, Any]], fields: Dict[str, Any]) -> Dict[str, Any]:
    total_stock: Optional[float] = 0.0
    seen_stock = False
    for item in variants:
        stock = item.get("stock")
        if stock is None:
            continue
        try:
            total_stock += float(stock)
            seen_stock = True
        except (TypeError, ValueError):
            continue

    field_stock = fields.get("Stock Quantity") or fields.get("stock_quantity")
    if field_stock is not None:
        try:
            parsed = float(field_stock)
            if seen_stock:
                total_stock = max(total_stock or 0.0, parsed)
            else:
                total_stock = parsed
                seen_stock = True
        except (TypeError, ValueError):
            pass

    if not seen_stock:
        return {"has_stock_data": False, "total_stock": None, "in_stock": None}

    return {
        "has_stock_data": True,
        "total_stock": int(total_stock) if float(total_stock).is_integer() else round(float(total_stock), 2),
        "in_stock": bool((total_stock or 0) > 0),
    }


async def search_products_scored(
    db: AsyncSession,
    organization_id: UUID,
    query: str,
    top_k: int = 8,
    similarity_threshold: float = 0.5,
) -> Dict[str, Any]:
    """Unified product lookup used by customer/admin/API search."""
    q = (query or "").strip()
    if not q:
        return {"query": "", "products": [], "total": 0, "source": "unified_lookup"}

    embedding_service = await get_embedding_service(db, organization_id)
    results = await RAGEngine.search_products(
        db=db,
        organization_id=organization_id,
        query=q,
        top_k=min(max(top_k, 1), 30),
        similarity_threshold=similarity_threshold,
        embedding_service=embedding_service,
    )

    # Load org canonical mappings for full 7-group extraction
    from app.models import Organization
    from app.services.grouped_mapping_engine import GroupedMappingEngine

    org_result = await db.execute(
        select(Organization).where(Organization.id == organization_id)
    )
    org = org_result.scalar_one_or_none()
    org_mappings = None
    engine = None
    if org and org.product_sync_config:
        org_mappings = org.product_sync_config.get("mappings")
        if org_mappings:
            engine = GroupedMappingEngine(org_mappings)

    products: List[Dict[str, Any]] = []
    q_norm = _normalize_text_token(q)
    for r in results:
        images = list(r.images) if r.images else []
        fields: Dict[str, Any] = {}
        for fv in (r.field_values or []):
            if getattr(fv, "field_definition", None):
                fields[fv.field_definition.field_label] = fv.value
        
        if getattr(r.product, "brand", None):
            fields["Brand"] = r.product.brand
        if getattr(r.product, "category", None):
            fields["Category"] = r.product.category.name

        # Enrich fields from canonical mapping (reviews, pricing, detail, etc.)
        extra_data = r.product.extra_data or {}
        if engine and extra_data:
            mapped = engine.run(extra_data)
            # Pricing
            if mapped.pricing.get("sale_price") is not None:
                fields["Giá KM"] = mapped.pricing["sale_price"]
            if mapped.pricing.get("discount") is not None:
                fields["Giảm giá"] = f"{mapped.pricing['discount']}%"
            if mapped.pricing.get("stock") is not None:
                fields["Tồn kho"] = mapped.pricing["stock"]
            if mapped.pricing.get("availability"):
                fields["Tình trạng"] = mapped.pricing["availability"]
            if mapped.pricing.get("min_order_qty") is not None:
                fields["SL tối thiểu"] = mapped.pricing["min_order_qty"]
            # Detail
            if isinstance(mapped.detail.get("specs"), dict):
                fields.update(mapped.detail["specs"])
            if mapped.detail.get("warranty"):
                fields["Bảo hành"] = mapped.detail["warranty"]
            if mapped.detail.get("shipping"):
                fields["Vận chuyển"] = mapped.detail["shipping"]
            if mapped.detail.get("return_policy"):
                fields["Đổi trả"] = mapped.detail["return_policy"]
            if mapped.detail.get("weight") is not None:
                fields["Cân nặng"] = mapped.detail["weight"]
            if mapped.detail.get("dimensions"):
                dims = mapped.detail["dimensions"]
                if isinstance(dims, dict):
                    fields["Kích thước"] = " x ".join(str(v) for v in dims.values())
                else:
                    fields["Kích thước"] = dims
            # Reviews
            if mapped.reviews.get("average_rating") is not None:
                fields["Đánh giá"] = f"{mapped.reviews['average_rating']}/5"
            review_items = mapped.reviews.get("items")
            if isinstance(review_items, list) and review_items:
                fields["Nhận xét"] = [
                    {
                        "rating": ri.get("rating"),
                        "comment": (ri.get("comment") or "")[:120],
                    }
                    for ri in review_items[:5]
                ]
            # Tags
            tags = mapped.search.get("tags")
            if isinstance(tags, list) and tags:
                fields["Tags"] = tags
            # Custom Fields
            if mapped.custom_fields:
                for cf in mapped.custom_fields:
                    fields[cf["caption"]] = cf["value"]

        variants = []
        for v in (getattr(r.product, "variants", None) or []):
            item: Dict[str, Any] = {}
            if v.sku:
                item["sku"] = v.sku
            if v.price:
                item["price"] = v.price
            if v.stock:
                item["stock"] = v.stock
            if v.attributes:
                item["attributes"] = v.attributes
            variants.append(item)
        name_norm = _normalize_text_token(r.name or "")
        exact_match = bool(q_norm) and (q_norm == name_norm or q_norm in name_norm)
        stock_summary = _build_stock_summary(variants, fields)
        products.append(
            {
                "id": str(r.id),
                "external_id": getattr(r.product, "external_id", "") or "",
                "name": r.name or "",
                "description": r.description or "",
                "thumbnail_url": getattr(r.product, "thumbnail_url", None),
                "brand": getattr(r.product, "brand", None),
                "base_price": float(r.product.base_price) if getattr(r.product, "base_price", None) is not None else None,
                "average_rating": float(r.product.average_rating) if getattr(r.product, "average_rating", None) is not None else None,
                "images": images,
                "is_active": getattr(r.product, "is_active", True),
                "synced_at": (
                    r.product.synced_at.isoformat()
                    if getattr(r.product, "synced_at", None)
                    else None
                ),
                "exact_match": exact_match,
                "stock_summary": stock_summary,
                "score": round(float(r.similarity), 4),
                "fields": fields,
                "variants": variants,
            }
        )

    products.sort(key=lambda p: p.get("score", 0.0), reverse=True)
    return {
        "query": q,
        "products": products,
        "total": len(products),
        "exact_match_count": sum(1 for p in products if p.get("exact_match")),
        "stock_summary": {
            "has_any_stock_data": any(bool((p.get("stock_summary") or {}).get("has_stock_data")) for p in products),
            "in_stock_count": sum(1 for p in products if (p.get("stock_summary") or {}).get("in_stock") is True),
        },
        "source": "unified_lookup",
    }



"""Dynamic Retriever — 3-tier RAG retrieval based on QueryPlan.

Searches products, variants, and categories in parallel based on
which data groups the QueryPlan indicates are needed.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.product import Product, ProductVariant
from app.models.product_category import ProductCategory
from app.services.embedding import EmbeddingService
from app.services.query_planner import QueryPlan

logger = logging.getLogger(__name__)


@dataclass
class RetrieveContext:
    """Result of dynamic retrieval."""
    products: List[Dict[str, Any]] = field(default_factory=list)
    categories: List[Dict[str, Any]] = field(default_factory=list)
    query_plan: Optional[QueryPlan] = None
    total_results: int = 0


class DynamicRetriever:
    """Retrieve product data from 3 tiers based on QueryPlan."""

    def __init__(self, db: AsyncSession, org_id: UUID, embedding_service: EmbeddingService):
        self.db = db
        self.org_id = org_id
        self.embedding_service = embedding_service

    async def retrieve(
        self,
        plan: QueryPlan,
        top_k: int = 8,
        similarity_threshold: float = 0.5,
    ) -> RetrieveContext:
        """Retrieve data from products, variants, categories based on plan."""
        query_embedding = await self.embedding_service.generate_embedding(plan.search_query)

        # Run tasks in parallel based on plan needs
        tasks = []
        task_names = []

        # Always fetch products
        tasks.append(self._fetch_products(query_embedding, plan, top_k, similarity_threshold))
        task_names.append("products")

        # Optionally fetch categories
        if plan.need_category:
            tasks.append(self._fetch_categories(query_embedding, top_k=5))
            task_names.append("categories")

        results = await asyncio.gather(*tasks, return_exceptions=True)

        context = RetrieveContext(query_plan=plan)

        for name, result in zip(task_names, results):
            if isinstance(result, Exception):
                logger.warning("DynamicRetriever %s failed: %s", name, result)
                continue
            if name == "products":
                context.products = result
            elif name == "categories":
                context.categories = result

        context.total_results = len(context.products) + len(context.categories)
        return context

    async def _fetch_products(
        self,
        query_embedding: List[float],
        plan: QueryPlan,
        top_k: int,
        similarity_threshold: float,
    ) -> List[Dict[str, Any]]:
        """Fetch products with optional price/category filters."""
        embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

        # Build WHERE clauses
        conditions = [
            "p.organization_id = :org_id",
            "p.is_active = true",
            "p.embedding IS NOT NULL",
            f"1 - (p.embedding <=> :embedding) >= :threshold",
        ]
        params: Dict[str, Any] = {
            "org_id": self.org_id,
            "embedding": embedding_str,
            "threshold": similarity_threshold,
            "top_k": top_k,
        }

        # Price filters
        if "max_price" in plan.filters:
            conditions.append("p.base_price <= :max_price")
            params["max_price"] = plan.filters["max_price"]
        if "min_price" in plan.filters:
            conditions.append("p.base_price >= :min_price")
            params["min_price"] = plan.filters["min_price"]

        where_clause = " AND ".join(conditions)

        # Build select columns based on needs
        select_cols = [
            "p.id", "p.external_id", "p.name", "p.description",
            "p.thumbnail_url", "p.brand", "p.images",
            "p.base_price", "p.average_rating", "p.category_id",
            "p.extra_data",
            f"1 - (p.embedding <=> :embedding) as similarity",
        ]

        sql = text(f"""
            SELECT {', '.join(select_cols)}
            FROM products p
            WHERE {where_clause}
            ORDER BY similarity DESC
            LIMIT :top_k
        """)

        result = await self.db.execute(sql, params)
        rows = result.fetchall()

        products = []
        for row in rows:
            product_dict = {
                "id": str(row.id),
                "external_id": row.external_id or "",
                "name": row.name or "",
                "description": row.description or "",
                "thumbnail_url": row.thumbnail_url,
                "brand": row.brand,
                "images": row.images or [],
                "base_price": float(row.base_price) if row.base_price else None,
                "average_rating": float(row.average_rating) if row.average_rating else None,
                "similarity": round(float(row.similarity), 4),
            }

            # Fetch category info if needed
            if plan.need_category and row.category_id:
                cat_result = await self.db.execute(
                    select(ProductCategory).where(ProductCategory.id == row.category_id)
                )
                cat = cat_result.scalar_one_or_none()
                if cat:
                    product_dict["category"] = {
                        "name": cat.name,
                        "full_path": cat.full_path,
                    }

            # Fetch variants if needed
            if plan.need_variants or plan.need_pricing:
                var_result = await self.db.execute(
                    select(ProductVariant).where(ProductVariant.product_id == row.id)
                )
                variants = var_result.scalars().all()
                product_dict["variants"] = [
                    {
                        "sku": v.sku,
                        "price": v.price,
                        "stock": v.stock,
                        "attributes": v.attributes or {},
                    }
                    for v in variants
                ]

            # Enrich from extra_data based on plan needs
            extra = row.extra_data or {}
            if plan.need_detail:
                product_dict["detail"] = {
                    k: extra.get(k)
                    for k in ("warranty", "warrantyInformation", "shipping",
                              "shippingInformation", "return_policy", "returnPolicy")
                    if extra.get(k)
                }
            if plan.need_reviews:
                product_dict["reviews"] = {
                    "average_rating": product_dict.get("average_rating"),
                    "items": extra.get("reviews", []),
                }

            products.append(product_dict)

        return products

    async def _fetch_categories(
        self,
        query_embedding: List[float],
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """Fetch categories matching the query."""
        embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

        sql = text("""
            SELECT id, name, full_path, description,
                   1 - (embedding <=> :embedding) as similarity
            FROM product_categories
            WHERE organization_id = :org_id
              AND embedding IS NOT NULL
            ORDER BY similarity DESC
            LIMIT :top_k
        """)

        result = await self.db.execute(sql, {
            "org_id": self.org_id,
            "embedding": embedding_str,
            "top_k": top_k,
        })

        return [
            {
                "id": str(row.id),
                "name": row.name,
                "full_path": row.full_path,
                "description": row.description,
                "similarity": round(float(row.similarity), 4),
            }
            for row in result.fetchall()
        ]


def format_dynamic_context_for_prompt(context: RetrieveContext) -> str:
    """Format retrieval results for LLM prompt."""
    parts = []

    if context.categories:
        cat_lines = []
        for cat in context.categories:
            cat_lines.append(f"- {cat['full_path'] or cat['name']}")
        parts.append("📂 Danh mục liên quan:\n" + "\n".join(cat_lines))

    if context.products:
        for i, p in enumerate(context.products, 1):
            lines = [f"🛍️ [{i}] {p['name']}"]
            if p.get("brand"):
                lines.append(f"   Thương hiệu: {p['brand']}")
            if p.get("category"):
                lines.append(f"   Danh mục: {p['category'].get('full_path', '')}")
            if p.get("base_price"):
                lines.append(f"   Giá: {p['base_price']:,.0f}đ")
            if p.get("average_rating"):
                lines.append(f"   Đánh giá: {p['average_rating']}/5")
            if p.get("thumbnail_url"):
                lines.append(f"   Ảnh: {p['thumbnail_url']}")

            # Variants
            variants = p.get("variants", [])
            if variants:
                var_lines = []
                for v in variants[:5]:
                    v_parts = []
                    if v.get("sku"):
                        v_parts.append(f"SKU: {v['sku']}")
                    if v.get("price"):
                        v_parts.append(f"Giá: {v['price']}")
                    if v.get("stock"):
                        v_parts.append(f"Kho: {v['stock']}")
                    attrs = v.get("attributes", {})
                    if attrs:
                        v_parts.append(", ".join(f"{k}: {val}" for k, val in attrs.items()))
                    if v_parts:
                        var_lines.append(f"   - {' | '.join(v_parts)}")
                if var_lines:
                    lines.append("   Phiên bản:")
                    lines.extend(var_lines)

            # Detail
            detail = p.get("detail", {})
            if detail:
                for key, val in detail.items():
                    lines.append(f"   {key}: {val}")

            # Reviews
            reviews = p.get("reviews", {})
            if reviews and reviews.get("items"):
                lines.append(f"   Đánh giá ({len(reviews['items'])} nhận xét):")
                for rev in reviews["items"][:3]:
                    if isinstance(rev, dict):
                        rating = rev.get("rating", "")
                        comment = rev.get("comment", "")[:100]
                        lines.append(f"     ⭐{rating} - {comment}")

            parts.append("\n".join(lines))

    return "\n\n".join(parts) if parts else "Không tìm thấy sản phẩm phù hợp."

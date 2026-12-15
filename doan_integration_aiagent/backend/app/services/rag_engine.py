"""RAG Engine Service - Retrieval-Augmented Generation using pgvector

Metadata-enriched RAG (Level 1):
  - Zero additional infrastructure — uses existing PostgreSQL + pgvector
  - Optional category_filter / tags_filter added as SQL WHERE subqueries
  - Field values loaded via a single IN query after vector search (no N+1)
  - format_products_for_prompt uses FieldMappingService.build_ai_context()
    so LLM receives structured, well-formatted product context
"""
from collections import defaultdict
from typing import List, Dict, Optional
import re
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text, bindparam, or_, not_, case, func
from sqlalchemy.orm import selectinload
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy import String
import uuid

from app.constants.kb_tags import CUSTOMER_KB_EXCLUDE_TAGS
from app.models import Product, KBDocument, Organization
from app.models.product import ProductVariant
from app.services.embedding import get_embedding_service, EmbeddingService
from app.services.grouped_mapping_engine import GroupedMappingEngine

# Score gán cho kết quả khớp từ khóa (name/description), thấp hơn điểm vector tốt để ưu tiên semantic
_TEXT_KEYWORD_SIMILARITY = 0.82


def _ilike_pattern(q: str) -> str:
    """Escape % _ \\ cho ILIKE và bọc %...%."""
    s = q.strip()
    if not s:
        return "%"
    escaped = s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _normalize_query_for_like(q: str) -> str:
    return re.sub(r"\s+", " ", (q or "").strip().lower())


class RAGResult:
    """RAG retrieval result, including eager-loaded field_values."""

    def __init__(self, product: Product, similarity: float, field_values: Optional[List] = None):
        self.product = product
        self.similarity = similarity
        self.id = product.id
        self.name = product.name
        self.description = product.description
        self.images = product.images
        self.metadata = product.extra_data  # raw payload — kept for backward compat
        self.field_values = []  # Legacy EAV — always empty after migration


class RAGEngine:
    """Retrieval-Augmented Generation engine"""

    @staticmethod
    async def search_products(
        db: AsyncSession,
        organization_id: uuid.UUID,
        query: str,
        top_k: int = 5,
        similarity_threshold: float = 0.45,
        embedding_service: Optional[EmbeddingService] = None,
        category_filter: Optional[str] = None,
        tags_filter: Optional[List[str]] = None,
    ) -> List[RAGResult]:
        """
        Search products using vector similarity + optional metadata filters.
        If vector hits are fewer than ``top_k`` (or none), supplements with
        keyword match on ``name`` / ``description`` (ILIKE) so products without
        embeddings still appear — e.g. admin product list search.

        Metadata-enriched RAG (Level 1):
          category_filter — filters to products whose 'category' field value matches
          tags_filter     — filters to products whose 'tags' field value contains any of the tags

        Args:
            db: Database session
            organization_id: Organization ID
            query: Search query text
            top_k: Number of results to return
            similarity_threshold: Minimum cosine similarity score (0–1)
            embedding_service: Optional pre-initialized service
            category_filter: Optional category string to restrict results
            tags_filter: Optional list of tag strings (OR match)

        Returns:
            List of RAGResult ordered by similarity descending
        """
        if embedding_service is None:
            embedding_service = await get_embedding_service(db, organization_id)

        # Build SQL with optional filters (direct columns instead of EAV subqueries)
        extra_where = ""

        params: Dict = {
            "org_id": str(organization_id),
            "threshold": similarity_threshold,
            "limit": top_k,
        }

        if category_filter:
            # Direct column filter via category join (no EAV subquery)
            extra_where += """
                AND EXISTS (
                    SELECT 1 FROM product_categories pc
                    WHERE pc.id = p.category_id
                      AND (pc.name ILIKE :category_filter OR pc.full_path ILIKE :category_filter)
                )"""
            params["category_filter"] = f"%{category_filter}%"

        if tags_filter:
            # Tags fallback: check EAV or extra_data
            extra_where += """
                AND (
                    EXISTS (
                        SELECT 1 FROM product_field_values pfv
                        JOIN product_field_definitions pfd ON pfv.field_definition_id = pfd.id
                        WHERE pfv.product_id = p.id
                          AND pfd.field_key = 'tags'
                          AND pfv.value::jsonb ?| ARRAY[:tags_filter_array]
                    )
                    OR p.extra_data::jsonb -> 'tags' ?| ARRAY[:tags_filter_array]
                )"""
            params["tags_filter_array"] = tags_filter

        query_embedding = await embedding_service.generate_embedding(query)
        params["query_embedding"] = str(query_embedding)

        sql = text(f"""
            SELECT
                p.id,
                p.external_id,
                p.name,
                p.description,
                p.thumbnail_url,
                p.brand,
                p.base_price,
                p.average_rating,
                p.category_id,
                p.images,
                p.extra_data,
                p.is_active,
                p.synced_at,
                1 - (p.embedding <=> :query_embedding) AS similarity
            FROM products p
            WHERE p.organization_id = :org_id
              AND p.embedding IS NOT NULL
              AND p.is_active = true
              AND 1 - (p.embedding <=> :query_embedding) > :threshold
              {extra_where}
            ORDER BY p.embedding <=> :query_embedding
            LIMIT :limit
        """)

        result = await db.execute(sql, params)
        rows = result.fetchall()

        # Fallback: tìm theo tên/mô tả (ILIKE) khi thiếu vector, điểm thấp, hoặc chưa đủ top_k —
        # trang Sản phẩm cần thấy "iphone" dù embedding NULL / chưa sync vector.
        text_products: List[Product] = []
        text_rank_by_id: Dict[uuid.UUID, float] = {}
        q_strip = query.strip()
        if q_strip and category_filter is None and tags_filter is None:
            q_norm = _normalize_query_for_like(q_strip)
            pattern = _ilike_pattern(q_strip)
            pattern_norm = _ilike_pattern(q_norm)
            exact_norm = q_norm
            # Ưu tiên kết quả lexical (khớp tên/mô tả) trước semantic-only để tránh
            # query cụ thể như "iphone 13" bị trộn với laptop/điện thoại hãng khác.
            rank_expr = case(
                (func.lower(Product.name) == exact_norm, 0.995),
                (func.lower(Product.name).ilike(pattern_norm, escape="\\"), 0.97),
                (func.lower(Product.description).ilike(pattern_norm, escape="\\"), 0.9),
                else_=_TEXT_KEYWORD_SIMILARITY,
            ).label("text_rank")
            stmt = (
                select(Product, rank_expr)
                .where(
                    Product.organization_id == organization_id,
                    Product.is_active == True,
                    or_(
                        Product.name.ilike(pattern, escape="\\"),
                        Product.description.ilike(pattern, escape="\\"),
                    ),
                )
                .order_by(rank_expr.desc(), Product.name.asc())
                .limit(top_k)
            )
            tr = await db.execute(stmt)
            text_rows = tr.all()
            text_products = [tp[0] for tp in text_rows]
            text_rank_by_id = {tp[0].id: float(tp[1] or _TEXT_KEYWORD_SIMILARITY) for tp in text_rows}

        if not rows and not text_products:
            return []

        # Load field_values for all returned products in a single IN query (no N+1)
        selected_row_ids: List[uuid.UUID] = []
        selected_text_ids: List[uuid.UUID] = []

        for p in text_products:
            if p.id not in selected_text_ids:
                selected_text_ids.append(p.id)
            if len(selected_text_ids) >= top_k:
                break

        if len(selected_text_ids) < top_k:
            seen_text = set(selected_text_ids)
            for row in rows:
                if row.id in seen_text:
                    continue
                selected_row_ids.append(row.id)
                if len(selected_text_ids) + len(selected_row_ids) >= top_k:
                    break

        product_ids = selected_row_ids + selected_text_ids
        if not product_ids:
            return []

        # Load variants for all returned products in a single IN query
        variant_result = await db.execute(
            select(ProductVariant).where(ProductVariant.product_id.in_(product_ids))
        )
        variants_by_product: Dict[uuid.UUID, List[ProductVariant]] = defaultdict(list)
        for v in variant_result.scalars():
            variants_by_product[v.product_id].append(v)

        # Build RAGResult objects with field_values and variants attached
        results = []
        selected_row_set = set(selected_row_ids)
        for row in rows:
            if row.id not in selected_row_set:
                continue
            fv_list = []
            product = Product(
                id=row.id,
                external_id=row.external_id,
                name=row.name,
                description=row.description,
                thumbnail_url=getattr(row, 'thumbnail_url', None),
                brand=getattr(row, 'brand', None),
                base_price=getattr(row, 'base_price', None),
                average_rating=getattr(row, 'average_rating', None),
                category_id=getattr(row, 'category_id', None),
                images=row.images or [],
                extra_data=row.extra_data or {},
                is_active=row.is_active,
                synced_at=row.synced_at,
            )
            product.variants = variants_by_product.get(row.id, [])
            results.append(
                RAGResult(
                    product=product,
                    similarity=row.similarity,
                    field_values=fv_list,
                )
            )

        selected_text_set = set(selected_text_ids)
        for p in text_products:
            if p.id not in selected_text_set:
                continue
            fv_list = []
            # Avoid mutating ORM-managed instance from async session (can trigger lazy-load/MissingGreenlet).
            product = Product(
                id=p.id,
                external_id=p.external_id,
                name=p.name,
                description=p.description,
                thumbnail_url=getattr(p, 'thumbnail_url', None),
                brand=getattr(p, 'brand', None),
                base_price=getattr(p, 'base_price', None),
                average_rating=getattr(p, 'average_rating', None),
                category_id=getattr(p, 'category_id', None),
                images=p.images or [],
                extra_data=p.extra_data or {},
                is_active=p.is_active,
                synced_at=p.synced_at,
            )
            product.variants = variants_by_product.get(p.id, [])
            results.append(
                RAGResult(
                    product=product,
                    similarity=text_rank_by_id.get(p.id, _TEXT_KEYWORD_SIMILARITY),
                    field_values=fv_list,
                )
            )

        results.sort(key=lambda r: float(r.similarity), reverse=True)
        return results

    @staticmethod
    async def search_knowledge_base(
        db: AsyncSession,
        organization_id: uuid.UUID,
        query: str,
        top_k: int = 3,
        similarity_threshold: float = 0.45,
        embedding_service: Optional[EmbeddingService] = None,
        tags_filter: Optional[List[str]] = None,
        exclude_tags: Optional[List[str]] = None,
    ) -> List[Dict]:
        """
        Search knowledge base documents using vector similarity.

        Args:
            tags_filter: Optional list of tags — only return docs that have
                         at least one of these tags (OR match, PostgreSQL ARRAY overlap).
            exclude_tags: If set, exclude documents whose tags overlap this set (e.g. staff-only KB).

        Returns:
            List of dicts with title, content, similarity
        """
        if embedding_service is None:
            embedding_service = await get_embedding_service(db, organization_id)

        query_embedding = await embedding_service.generate_embedding(query)

        tags_clause = ""
        exclude_clause = ""
        params: Dict = {
            "query_embedding": str(query_embedding),
            "org_id": str(organization_id),
            "threshold": similarity_threshold,
            "limit": top_k,
        }

        if tags_filter:
            # PostgreSQL array overlap: bind list as ARRAY(varchar) so asyncpg sends correct type
            tags_clause = "AND tags && :tags_list"
            params["tags_list"] = tags_filter

        if exclude_tags:
            exclude_clause = "AND NOT (tags && :exclude_tags_list)"
            params["exclude_tags_list"] = exclude_tags

        sql = text(f"""
            SELECT
                id,
                title,
                content,
                source_url,
                tags,
                1 - (embedding <=> :query_embedding) AS similarity
            FROM kb_documents
            WHERE organization_id = :org_id
              AND is_active = true
              AND embedding IS NOT NULL
              AND 1 - (embedding <=> :query_embedding) > :threshold
              {tags_clause}
              {exclude_clause}
            ORDER BY embedding <=> :query_embedding
            LIMIT :limit
        """)
        if tags_filter:
            sql = sql.bindparams(bindparam("tags_list", type_=ARRAY(String)))
        if exclude_tags:
            sql = sql.bindparams(bindparam("exclude_tags_list", type_=ARRAY(String)))

        result = await db.execute(sql, params)

        rows = result.fetchall()

        return [
            {
                "id": str(row.id),
                "title": row.title,
                "content": row.content,
                "source_url": row.source_url,
                "tags": list(row.tags) if row.tags else [],
                "similarity": row.similarity,
            }
            for row in rows
        ]

    @staticmethod
    def format_products_for_prompt(
        results: List[RAGResult],
        mappings: Optional[Dict] = None,
    ) -> str:
        """
        Format product search results for LLM prompt injection.

        Uses GroupedMappingEngine (when mappings provided) to include
        all 7 canonical groups: search, category, variants, pricing,
        detail, reviews, media.
        """
        if not results:
            return "Không tìm thấy sản phẩm nào phù hợp."

        engine = GroupedMappingEngine(mappings) if mappings else None

        formatted_products = []
        for i, result in enumerate(results, 1):
            product = result.product
            extra_data = product.extra_data or {}
            mapped = engine.run(extra_data) if engine and extra_data else None

            lines = [f"**Tên sản phẩm**: {result.name}"]

            # --- Group 1: Search ---
            brand = (mapped.search.get("brand") if mapped else None) or getattr(product, 'brand', None)
            if brand:
                lines.append(f"**Thương hiệu**: {brand}")

            if mapped:
                tags = mapped.search.get("tags")
                if isinstance(tags, list) and tags:
                    lines.append(f"**Tags**: {', '.join(str(t) for t in tags)}")

            # --- Group 2: Category ---
            if mapped:
                cat_path = mapped.category.get("category_path") or mapped.category.get("category_name")
                if cat_path:
                    lines.append(f"**Danh mục**: {cat_path}")

            # --- Group 4: Pricing ---
            price = (mapped.pricing.get("base_price") if mapped else None) or getattr(product, 'base_price', None)
            if price is not None:
                try:
                    lines.append(f"**Giá**: {float(price):,.0f} VNĐ")
                except (ValueError, TypeError):
                    lines.append(f"**Giá**: {price}")

            if mapped:
                sale_price = mapped.pricing.get("sale_price")
                if sale_price is not None:
                    try:
                        lines.append(f"**Giá KM**: {float(sale_price):,.0f} VNĐ")
                    except (ValueError, TypeError):
                        lines.append(f"**Giá KM**: {sale_price}")
                discount = mapped.pricing.get("discount")
                if discount is not None:
                    lines.append(f"**Giảm giá**: {discount}%")
                stock = mapped.pricing.get("stock")
                if stock is not None:
                    lines.append(f"**Tồn kho**: {stock}")
                availability = mapped.pricing.get("availability")
                if availability:
                    lines.append(f"**Tình trạng**: {availability}")
                min_order = mapped.pricing.get("min_order_qty")
                if min_order is not None:
                    lines.append(f"**SL tối thiểu**: {min_order}")

            # --- Group 6: Reviews ---
            rating = (mapped.reviews.get("average_rating") if mapped else None) or getattr(product, 'average_rating', None)
            if rating is not None:
                lines.append(f"**Đánh giá**: {rating}/5")

            # --- Description ---
            if result.description:
                desc = result.description[:300] + "..." if len(result.description) > 300 else result.description
                lines.append(f"**Mô tả**: {desc}")

            # --- Group 5: Detail ---
            if mapped:
                for dkey, dlabel in (
                    ("warranty", "Bảo hành"),
                    ("shipping", "Vận chuyển"),
                    ("return_policy", "Đổi trả"),
                ):
                    val = mapped.detail.get(dkey)
                    if val:
                        lines.append(f"**{dlabel}**: {val}")

                specs = mapped.detail.get("specs")
                if specs:
                    if isinstance(specs, dict):
                        lines.append(f"**Thông số**: {', '.join(f'{k}: {v}' for k, v in specs.items())}")
                    else:
                        lines.append(f"**Thông số**: {specs}")

                weight = mapped.detail.get("weight")
                if weight is not None:
                    lines.append(f"**Cân nặng**: {weight}")

                dims = mapped.detail.get("dimensions")
                if dims:
                    if isinstance(dims, dict):
                        lines.append(f"**Kích thước**: {' x '.join(str(v) for v in dims.values())}")
                    else:
                        lines.append(f"**Kích thước**: {dims}")

            # --- Custom Fields ---
            if mapped and mapped.custom_fields:
                for cf in mapped.custom_fields:
                    val = cf['value']
                    if isinstance(val, list):
                        val = ", ".join(str(v) for v in val if v is not None)
                    lines.append(f"**{cf['caption']}**: {val}")

            # --- Reviews items ---
            if mapped:
                review_items = mapped.reviews.get("items")
                if isinstance(review_items, list) and review_items:
                    for ri, r in enumerate(review_items[:3], 1):
                        r_comment = r.get("comment", "")
                        if r_comment:
                            r_rating = r.get("rating", "")
                            prefix = f"{r_rating}★ " if r_rating else ""
                            lines.append(f"**Nhận xét {ri}**: {prefix}{r_comment[:80]}")

            ai_ctx = "\n".join(lines)
            extra_lines: list[str] = []

            # --- Group 7: Media ---
            thumb = (mapped.media.get("thumbnail") if mapped else None) or getattr(product, 'thumbnail_url', None)
            if thumb:
                extra_lines.append(f"**Ảnh đại diện**: ![{result.name}]({thumb})")

            # --- Group 3: Variants ---
            if hasattr(product, 'variants') and product.variants:
                for vi, v in enumerate(product.variants, 1):
                    parts = []
                    if v.sku:
                        parts.append(f"SKU: {v.sku}")
                    if v.price:
                        try:
                            parts.append(f"Giá: {float(v.price):,.0f} VNĐ")
                        except (ValueError, TypeError):
                            parts.append(f"Giá: {v.price}")
                    if v.stock:
                        parts.append(f"Kho: {v.stock}")
                    if v.attributes:
                        attr_str = ", ".join(f"{k}: {val}" for k, val in v.attributes.items())
                        parts.append(attr_str)
                    if parts:
                        extra_lines.append(f"**Phân loại {vi}**: {' | '.join(parts)}")

            if result.images:
                img_parts = [f"![{result.name}]({url})" for url in result.images[:3]]
                extra_lines.append(f"**Hình ảnh**: {' '.join(img_parts)}")

            full_ctx = ai_ctx
            if extra_lines:
                full_ctx += "\n" + "\n".join(extra_lines)

            formatted_products.append(
                f"{i}. {full_ctx}\n   (Độ liên quan: {result.similarity:.2%})"
            )

        return "\n\n".join(formatted_products)

    @staticmethod
    async def retrieve_context(
        db: AsyncSession,
        organization_id: uuid.UUID,
        query: str,
        include_products: bool = True,
        include_kb: bool = True,
        embedding_service: Optional[EmbeddingService] = None,
        category_filter: Optional[str] = None,
        tags_filter: Optional[List[str]] = None,
        kb_top_k: int = 4,
        kb_similarity_threshold: float = 0.45,
        kb_exclude_tags: Optional[List[str]] = None,
        kb_tags_filter: Optional[List[str]] = None,
    ) -> Dict[str, any]:
        """
        Retrieve all relevant context for RAG.

        Returns:
            {
                "products": List[RAGResult],
                "products_formatted": str,
                "kb_documents": List[Dict],
                "kb_formatted": str,
            }
        """
        context: Dict = {
            "products": [],
            "products_formatted": "",
            "kb_documents": [],
            "kb_formatted": "",
        }

        if embedding_service is None:
            embedding_service = await get_embedding_service(db, organization_id)

        # Load org canonical mappings for full 7-group formatting
        org_mappings: Optional[Dict] = None
        if include_products:
            org_result = await db.execute(
                select(Organization).where(Organization.id == organization_id)
            )
            org = org_result.scalar_one_or_none()
            if org and org.product_sync_config:
                org_mappings = org.product_sync_config.get("mappings")

        if include_products:
            products = await RAGEngine.search_products(
                db,
                organization_id,
                query,
                embedding_service=embedding_service,
                category_filter=category_filter,
                tags_filter=tags_filter,
            )
            context["products"] = products
            context["products_formatted"] = RAGEngine.format_products_for_prompt(
                products, mappings=org_mappings,
            )

        if include_kb:
            # Default: exclude staff-only KB from mixed retrieval (customer chatbot).
            _kb_ex: Optional[List[str]]
            if kb_exclude_tags is None:
                _kb_ex = list(CUSTOMER_KB_EXCLUDE_TAGS)
            elif len(kb_exclude_tags) == 0:
                _kb_ex = None
            else:
                _kb_ex = kb_exclude_tags

            kb_docs = await RAGEngine.search_knowledge_base(
                db,
                organization_id,
                query,
                top_k=kb_top_k,
                similarity_threshold=kb_similarity_threshold,
                embedding_service=embedding_service,
                tags_filter=kb_tags_filter if kb_tags_filter is not None else tags_filter,
                exclude_tags=_kb_ex,
            )
            context["kb_documents"] = kb_docs

            if kb_docs:
                kb_formatted = []
                for doc in kb_docs:
                    kb_formatted.append(f"**{doc['title']}**\n{doc['content'][:300]}...")
                context["kb_formatted"] = "\n\n".join(kb_formatted)

        return context

"""Embedding Builder — 3-tier embedding text generation.

Builds optimized text for vector embedding at three levels:
1. Product level: name + brand + description + tags + category
2. Variant level: product context + attributes + price + stock
3. Category level: full_path + description
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.services.grouped_mapping_engine import MappedProduct


class EmbeddingBuilder:
    """Build embedding text for products, variants, and categories."""

    def build_product_embedding_text(self, product: MappedProduct) -> str:
        """Build embedding text for a product — used for semantic search."""
        s = product.search
        c = product.category
        p = product.pricing
        r = product.reviews

        parts = []

        name = s.get("name", "")
        if name:
            parts.append(f"Tên: {name}")

        brand = s.get("brand", "")
        if brand:
            parts.append(f"Thương hiệu: {brand}")

        cat_path = c.get("category_path") or c.get("category_name", "")
        if cat_path:
            parts.append(f"Danh mục: {cat_path}")

        description = s.get("description", "")
        if description:
            # Truncate long descriptions to keep embedding focused
            desc = description[:500] if len(description) > 500 else description
            parts.append(f"Mô tả: {desc}")

        tags = s.get("tags")
        if isinstance(tags, list) and tags:
            parts.append(f"Tags: {', '.join(str(t) for t in tags)}")

        price = p.get("base_price")
        if price is not None:
            parts.append(f"Giá: {price}")

        rating = r.get("average_rating")
        if rating is not None:
            parts.append(f"Đánh giá: {rating}/5")
            
        # Add details for semantic richness
        d = product.detail
        specs = d.get("specs")
        if specs:
            if isinstance(specs, dict):
                parts.append(f"Thông số: {', '.join(f'{k}: {v}' for k, v in specs.items())}")
            else:
                parts.append(f"Thông số: {specs}")
                
        # Embed custom fields so AI can search by them
        if hasattr(product, 'custom_fields') and product.custom_fields:
            for cf in product.custom_fields:
                val = cf.get("value")
                if isinstance(val, list):
                    val = ", ".join(str(v) for v in val if v is not None)
                parts.append(f"{cf['caption']}: {val}")

        return "\n".join(parts)

    def build_variant_embedding_text(
        self, product: MappedProduct, variant: Dict[str, Any]
    ) -> str:
        """Build embedding text for a variant — includes product context."""
        s = product.search
        c = product.category
        p = product.pricing

        parts = []

        name = s.get("name", "")
        brand = s.get("brand", "")
        product_desc = f"{name}"
        if brand:
            product_desc += f" ({brand})"
        parts.append(f"Sản phẩm: {product_desc}")

        cat_path = c.get("category_path") or c.get("category_name", "")
        if cat_path:
            parts.append(f"Danh mục: {cat_path}")

        # Variant-specific info
        attrs = variant.get("attributes", {})
        if isinstance(attrs, dict) and attrs:
            attr_str = ", ".join(f"{k}: {v}" for k, v in attrs.items())
            parts.append(f"Phiên bản: {attr_str}")
        else:
            parts.append("Phiên bản: Mặc định")

        price = variant.get("price") or p.get("base_price")
        if price is not None:
            parts.append(f"Giá: {price}")

        stock = variant.get("stock") or p.get("stock")
        if stock is not None:
            try:
                stock_val = float(stock)
                avail = "Còn hàng" if stock_val > 0 else "Hết hàng"
            except (TypeError, ValueError):
                avail = str(stock)
            parts.append(f"Tình trạng: {avail}")

        sku = variant.get("sku")
        if sku:
            parts.append(f"SKU: {sku}")

        return "\n".join(parts)

    def build_category_embedding_text(self, category: Dict[str, Any]) -> str:
        """Build embedding text for a category."""
        parts = []

        full_path = category.get("full_path") or category.get("category_path") or category.get("name", "")
        if full_path:
            parts.append(f"Danh mục: {full_path}")

        desc = category.get("description") or category.get("category_desc", "")
        if desc:
            parts.append(f"Mô tả: {desc}")

        return "\n".join(parts)

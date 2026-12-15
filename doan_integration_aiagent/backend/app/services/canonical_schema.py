"""Canonical product schema — 7 fixed groups.

These groups NEVER change. All external sources map into this schema.
Used by GroupedMappingEngine, EmbeddingBuilder, DynamicRetriever.
"""
from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class CanonicalField:
    """A single field within a canonical group."""
    key: str
    description: str
    required: bool
    data_type: str  # string, number, array, object


# ── 7 canonical groups ────────────────────────────────────────────────
CANONICAL_GROUPS: Dict[str, List[CanonicalField]] = {
    # Group 1: Search / Embedding — used to build product embedding
    "search": [
        CanonicalField("name", "Tên sản phẩm", True, "string"),
        CanonicalField("description", "Mô tả sản phẩm", True, "string"),
        CanonicalField("brand", "Thương hiệu", False, "string"),
        CanonicalField("tags", "Tags / từ khóa", False, "array"),
    ],
    # Group 2: Category — classification & hierarchy
    "category": [
        CanonicalField("category_id", "ID danh mục", False, "string"),
        CanonicalField("category_name", "Tên danh mục", True, "string"),
        CanonicalField("category_path", "Đường dẫn đầy đủ (A > B > C)", False, "string"),
        CanonicalField("category_desc", "Mô tả danh mục", False, "string"),
    ],
    # Group 3: Variants — SKUs, colors, sizes
    "variants": [
        CanonicalField("variant_sku", "SKU biến thể", False, "string"),
        CanonicalField("variant_attributes", "Thuộc tính biến thể", False, "object"),
        CanonicalField("variant_price", "Giá biến thể", False, "number"),
        CanonicalField("variant_stock", "Tồn kho biến thể", False, "number"),
    ],
    # Group 4: Pricing — base price, discounts, stock
    "pricing": [
        CanonicalField("base_price", "Giá gốc", True, "number"),
        CanonicalField("sale_price", "Giá khuyến mãi", False, "number"),
        CanonicalField("discount", "Phần trăm giảm giá", False, "number"),
        CanonicalField("stock", "Tồn kho", False, "number"),
        CanonicalField("availability", "Trạng thái còn hàng", False, "string"),
        CanonicalField("min_order_qty", "Số lượng đặt tối thiểu", False, "number"),
    ],
    # Group 5: Detail — warranty, shipping, specs
    "detail": [
        CanonicalField("warranty", "Thông tin bảo hành", False, "string"),
        CanonicalField("shipping", "Thông tin vận chuyển", False, "string"),
        CanonicalField("return_policy", "Chính sách đổi trả", False, "string"),
        CanonicalField("specs", "Thông số kỹ thuật", False, "object"),
        CanonicalField("weight", "Trọng lượng", False, "number"),
        CanonicalField("dimensions", "Kích thước", False, "object"),
    ],
    # Group 6: Reviews — ratings & feedback
    "reviews": [
        CanonicalField("reviews", "Danh sách đánh giá", False, "array"),
        CanonicalField("average_rating", "Điểm đánh giá trung bình", False, "number"),
    ],
    # Group 7: Media — images & thumbnails
    "media": [
        CanonicalField("thumbnail", "Ảnh đại diện", False, "string"),
        CanonicalField("images", "Danh sách ảnh", False, "array"),
    ],
}

GROUP_NAMES = list(CANONICAL_GROUPS.keys())

# Category extraction strategies
CATEGORY_STRATEGIES = ("flat_string", "nested_object", "breadcrumb_array")

# Variant extraction strategies
VARIANT_STRATEGIES = ("from_product", "from_array")


def get_required_fields(group_name: str) -> List[CanonicalField]:
    """Return required fields for a specific group."""
    return [f for f in CANONICAL_GROUPS.get(group_name, []) if f.required]


def get_all_field_keys() -> Dict[str, List[str]]:
    """Return all field keys organized by group."""
    return {
        group: [f.key for f in fields]
        for group, fields in CANONICAL_GROUPS.items()
    }


def get_group_schema_for_prompt() -> str:
    """Build a human-readable schema description for AI suggest-mapping prompts."""
    lines = []
    for group_name, fields in CANONICAL_GROUPS.items():
        field_strs = []
        for f in fields:
            req = " (bắt buộc)" if f.required else ""
            field_strs.append(f"    {f.key}: {f.description} [{f.data_type}]{req}")
        lines.append(f"- {group_name}:\n" + "\n".join(field_strs))
    return "\n".join(lines)

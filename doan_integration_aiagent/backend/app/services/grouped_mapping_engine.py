"""Grouped Mapping Engine — replaces FieldMapper + FieldMappingService.

Maps raw JSON product data from external API into 7 canonical groups
using JMESPath expressions configured by admin via UI.

Supports 3 category strategies: flat_string, nested_object, breadcrumb_array
Supports 2 variant strategies: from_product, from_array
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import jmespath

logger = logging.getLogger(__name__)


def deep_merge_product_payload(base: Dict[str, Any], override: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Deep-merge two product dicts; override wins on conflict. Lists/scalars replace."""
    if not base and not override:
        return {}
    if not override:
        return dict(base)
    if not base:
        return dict(override)
    out = dict(base)
    for k, v in override.items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = deep_merge_product_payload(out[k], v)
        else:
            out[k] = v
    return out


@dataclass
class MappedProduct:
    """Output after mapping — 7 canonical groups."""
    search: Dict[str, Any] = field(default_factory=dict)
    category: Dict[str, Any] = field(default_factory=dict)
    variants: List[Dict[str, Any]] = field(default_factory=list)
    pricing: Dict[str, Any] = field(default_factory=dict)
    detail: Dict[str, Any] = field(default_factory=dict)
    reviews: Dict[str, Any] = field(default_factory=dict)
    media: Dict[str, Any] = field(default_factory=dict)
    custom_fields: List[Dict[str, Any]] = field(default_factory=list)
    _raw: Dict[str, Any] = field(default_factory=dict)


def _safe_jmespath(expression: str, data: Any) -> Any:
    """JMESPath search with fallback to dot-notation for simple paths."""
    if not expression or not data:
        return None
    try:
        return jmespath.search(expression, data)
    except jmespath.exceptions.JMESPathError:
        # Fallback: simple dot-notation
        current = data
        for key in expression.split("."):
            key = key.strip()
            if not key:
                continue
            if isinstance(current, dict):
                current = current.get(key)
            elif isinstance(current, list):
                try:
                    current = current[int(key)]
                except (ValueError, IndexError):
                    return None
            else:
                return None
        return current


class GroupedMappingEngine:
    """Map raw JSON to 7 canonical groups using admin-configured JMESPath mappings."""

    def __init__(self, mappings: Dict[str, Any], mappings_detail: Optional[Dict[str, Any]] = None):
        self.mappings = mappings or {}
        self.mappings_detail = mappings_detail or {}

    @classmethod
    def from_org_config(cls, product_sync_config: Dict[str, Any]) -> "GroupedMappingEngine":
        """Create engine from Organization.product_sync_config."""
        return cls(
            mappings=product_sync_config.get("mappings", {}),
            mappings_detail=product_sync_config.get("mappings_detail") or {},
        )

    def run(self, raw: Dict[str, Any]) -> MappedProduct:
        """Map raw product data to canonical groups."""
        return MappedProduct(
            search=self._extract_group(raw, self.mappings.get("search", {})),
            category=self._extract_category(raw, self.mappings.get("category", {})),
            variants=self._extract_variants(raw, self.mappings.get("variants", {})),
            pricing=self._extract_group(raw, self.mappings.get("pricing", {})),
            detail=self._extract_group(raw, self.mappings.get("detail", {})),
            reviews=self._extract_reviews(raw, self.mappings.get("reviews", {})),
            media=self._extract_group(raw, self.mappings.get("media", {})),
            custom_fields=self._extract_custom_fields(raw, self.mappings.get("custom_fields", [])),
            _raw=raw,
        )

    def run_dual(
        self,
        list_raw: Dict[str, Any],
        detail_raw: Optional[Dict[str, Any]],
    ) -> MappedProduct:
        """Merge list+ detail, run mapping; overlay fields from mappings_detail evaluated on detail only."""
        merged = deep_merge_product_payload(list_raw, detail_raw)
        mapped = self.run(merged)
        if not detail_raw or not self.mappings_detail:
            return mapped
        md = self.mappings_detail
        # Overlay simple groups
        for group in ("search", "pricing", "detail", "reviews", "media"):
            gspec = md.get(group)
            if not isinstance(gspec, dict):
                continue
            target = getattr(mapped, group)
            for key, expr in gspec.items():
                if key in ("strategy",) or (
                    key.endswith("_path") and key not in ("array_path", "object_path")
                ):
                    continue
                if not expr:
                    continue
                val = _safe_jmespath(str(expr), detail_raw)
                if val is not None and val != "":
                    target[key] = val
        # Re-extract category/variants from merged if detail-only overrides exist for category
        cat_ov = md.get("category") if isinstance(md.get("category"), dict) else None
        if cat_ov:
            merged_cat = dict(self.mappings.get("category", {}))
            for k, v in cat_ov.items():
                if v:
                    merged_cat[k] = v
            mapped.category = self._extract_category(merged, merged_cat)
        var_ov = md.get("variants") if isinstance(md.get("variants"), dict) else None
        if var_ov:
            merged_var = dict(self.mappings.get("variants", {}))
            for k, v in var_ov.items():
                if v:
                    merged_var[k] = v
            mapped.variants = self._extract_variants(merged, merged_var)
        cf_ov = md.get("custom_fields")
        if isinstance(cf_ov, list) and cf_ov and detail_raw:
            extra = self._extract_custom_fields(detail_raw, cf_ov)
            seen = {c.get("caption") for c in mapped.custom_fields if isinstance(c, dict)}
            for item in extra:
                cap = item.get("caption") if isinstance(item, dict) else None
                if cap and cap not in seen:
                    mapped.custom_fields.append(item)
        return mapped

    # ── Generic group extractor ────────────────────────────────────────
    def _extract_group(self, raw: Dict, mapping: Dict[str, str]) -> Dict[str, Any]:
        """Extract key-value pairs using JMESPath expressions."""
        result = {}
        for canonical_field, jmespath_expr in mapping.items():
            # Skip meta-keys
            if canonical_field.startswith("strategy") or canonical_field.endswith("_path"):
                if canonical_field not in ("array_path", "object_path"):
                    continue
                # array_path / object_path are processed by specialized extractors
                continue
            if not jmespath_expr:
                continue
            value = _safe_jmespath(str(jmespath_expr), raw)
            if value is not None:
                result[canonical_field] = value
        return result

    # ── Category extractor (3 strategies) ──────────────────────────────
    def _extract_category(self, raw: Dict, config: Dict[str, Any]) -> Dict[str, Any]:
        """Extract category with strategy support."""
        strategy = config.get("strategy", "flat_string")

        if strategy == "flat_string":
            cat_expr = config.get("category_name", "")
            value = _safe_jmespath(cat_expr, raw) if cat_expr else None
            # Auto-unwrap: if the value resolved to a dict, extract the name
            if isinstance(value, dict):
                name = value.get("name") or value.get("title") or str(value)
                return {
                    "category_id": value.get("id"),
                    "category_name": name,
                    "category_path": name,
                    "parent_id": value.get("parentId") or value.get("parent_id"),
                }
            if isinstance(value, list):
                # Might be a list of names or objects; take last as leaf
                if value and isinstance(value[0], dict):
                    names = [v.get("name", "") for v in value if isinstance(v, dict)]
                    return {
                        "category_id": value[-1].get("id") if value else None,
                        "category_name": names[-1] if names else None,
                        "category_path": " > ".join(filter(None, names)),
                    }
                else:
                    flat = [str(v) for v in value if v]
                    return {
                        "category_name": flat[-1] if flat else None,
                        "category_path": " > ".join(flat),
                    }
            return {
                "category_name": value,
                "category_path": value,
            }

        elif strategy == "nested_object":
            obj_path = config.get("object_path", "")
            obj = _safe_jmespath(obj_path, raw) if obj_path else None
            if not isinstance(obj, dict):
                obj = {}
            name_field = config.get("name_field", "name")
            id_field = config.get("id_field", "id")
            parent_field = config.get("parent_field", "parentId")
            return {
                "category_id": obj.get(id_field),
                "category_name": obj.get(name_field),
                "category_path": None,  # resolved later from parent chain
                "parent_id": obj.get(parent_field),
            }

        elif strategy == "breadcrumb_array":
            arr_path = config.get("array_path", "")
            items = _safe_jmespath(arr_path, raw) if arr_path else None
            if not isinstance(items, list):
                items = []
            name_field = config.get("name_field", "name")
            names = [item.get(name_field) for item in items if isinstance(item, dict)]
            return {
                "category_id": items[-1].get("id") if items else None,
                "category_name": names[-1] if names else None,
                "category_path": " > ".join(filter(None, names)),
            }

        # Fallback
        return {}

    # ── Variant extractor (2 strategies) ───────────────────────────────
    def _extract_variants(self, raw: Dict, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract product variants with strategy support."""
        strategy = config.get("strategy", "from_product")

        if strategy == "from_product":
            variant = {}
            for key in ("sku", "price", "stock"):
                expr = config.get(key, "")
                if expr:
                    variant[key] = _safe_jmespath(str(expr), raw)
            variant["attributes"] = {}
            attrs_expr = config.get("attributes", "")
            if attrs_expr:
                attrs = _safe_jmespath(str(attrs_expr), raw)
                if isinstance(attrs, dict):
                    variant["attributes"] = attrs
            return [variant] if any(v for v in variant.values() if v is not None) else []

        elif strategy == "from_array":
            arr_path = config.get("array_path", "")
            array_data = _safe_jmespath(arr_path, raw) if arr_path else None
            if not isinstance(array_data, list):
                return []
            variants = []
            for v_item in array_data:
                if not isinstance(v_item, dict):
                    continue
                variant = {}
                for key in ("sku", "price", "stock"):
                    field_name = config.get(key, key)
                    if field_name:
                        variant[key] = v_item.get(field_name)
                attrs_key = config.get("attributes", "attributes")
                variant["attributes"] = v_item.get(attrs_key, {}) if attrs_key else {}
                variants.append(variant)
            return variants

        return []

    # ── Reviews extractor ──────────────────────────────────────────────
    def _extract_reviews(self, raw: Dict, config: Dict[str, Any]) -> Dict[str, Any]:
        """Extract reviews and average rating."""
        result: Dict[str, Any] = {}

        # Average rating
        rating_expr = config.get("average_rating", "")
        if rating_expr:
            result["average_rating"] = _safe_jmespath(str(rating_expr), raw)

        # Review items
        reviews_expr = config.get("reviews", "")
        if reviews_expr:
            reviews_raw = _safe_jmespath(str(reviews_expr), raw)
            if isinstance(reviews_raw, list):
                result["items"] = [
                    {
                        "rating": r.get("rating") if isinstance(r, dict) else None,
                        "comment": r.get("comment") or r.get("body") or r.get("text", "")
                        if isinstance(r, dict) else str(r),
                    }
                    for r in reviews_raw
                ]
            else:
                result["items"] = []
        return result

    # ── Custom fields extractor ────────────────────────────────────────
    def _extract_custom_fields(self, raw: Dict, config_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract user-defined custom fields. Config is a list of {caption, field}."""
        result = []
        if not isinstance(config_list, list):
            return result
        for item in config_list:
            if not isinstance(item, dict):
                continue
            caption = item.get("caption", "").strip()
            field_expr = item.get("field", "").strip()
            if not caption or not field_expr:
                continue
            value = _safe_jmespath(field_expr, raw)
            if value is not None:
                result.append({
                    "caption": caption,
                    "field": field_expr,
                    "value": value
                })
        return result


def build_default_mappings_for_sample(sample: Dict[str, Any]) -> Dict[str, Any]:
    """Build a naive default mapping from sample product JSON keys.

    Used as starting point before AI suggest-mapping.
    Detects nested category objects and camelCase field names automatically.
    """
    keys = set(sample.keys()) if isinstance(sample, dict) else set()

    def _pick(candidates: List[str]) -> str:
        for c in candidates:
            if c in keys:
                return c
        return ""

    # ── Category strategy detection ────────────────────────────────────
    cat_key = _pick(["category", "categories", "product_type", "type"])
    cat_value = sample.get(cat_key) if cat_key else None

    if isinstance(cat_value, dict):
        # Nested object — e.g. { id, name, parentId }
        cat_config: Dict[str, Any] = {
            "strategy": "nested_object",
            "category_name": "",
            "object_path": cat_key,
            "name_field": "name",
            "id_field": "id",
            "parent_field": _pick_from_dict(cat_value, ["parentId", "parent_id", "parent"]),
        }
    elif isinstance(cat_value, list) and cat_value and isinstance(cat_value[0], dict):
        # Breadcrumb array — e.g. [{ name: "A" }, { name: "B" }]
        cat_config = {
            "strategy": "breadcrumb_array",
            "category_name": "",
            "array_path": cat_key,
            "name_field": "name",
            "id_field": "id",
        }
    else:
        # Flat string — e.g. "Electronics"
        cat_config = {
            "strategy": "flat_string",
            "category_name": cat_key,
        }

    return {
        "search": {
            "name": _pick(["name", "title", "product_name"]),
            "description": _pick(["description", "desc", "body_html"]),
            "brand": _pick(["brand", "vendor", "manufacturer"]),
            "tags": _pick(["tags", "keywords"]),
        },
        "category": cat_config,
        "variants": {
            "strategy": "from_product" if "variants" not in keys else "from_array",
            "array_path": "variants" if "variants" in keys else "",
            "sku": _pick(["sku", "barcode", "id"]),
            "attributes": _pick(["variant_attributes"]),
            "price": _pick(["price", "base_price", "basePrice"]),
            "stock": _pick(["stock", "stock_quantity", "inventory_quantity", "stockQuantity"]),
        },
        "pricing": {
            "base_price": _pick(["price", "base_price", "basePrice"]),
            "sale_price": _pick(["sale_price", "salePrice", "compare_at_price", "compareAtPrice"]),
            "discount": _pick(["discount", "discountPercentage", "discount_percentage"]),
            "stock": _pick(["stock", "stock_quantity", "stockQuantity"]),
            "availability": _pick(["availability", "availabilityStatus", "availability_status"]),
            "min_order_qty": _pick(["minimumOrderQuantity", "min_order_qty", "minOrderQty"]),
        },
        "detail": {
            "warranty": _pick(["warranty", "warrantyInformation", "warranty_info"]),
            "shipping": _pick(["shipping", "shippingInformation", "shipping_info"]),
            "return_policy": _pick(["return_policy", "returnPolicy"]),
            "specs": _pick(["specifications", "specs"]),
            "product_url": _pick(["url", "product_url"]),
        },
        "reviews": {
            "reviews": _pick(["reviews"]),
            "average_rating": _pick(["rating", "average_rating", "averageRating"]),
        },
        "media": {
            "thumbnail": _pick(["thumbnail", "thumbnailUrl", "thumbnail_url", "image", "featured_image"]),
            "images": _pick(["images", "photos", "gallery"]),
        },
    }


def _pick_from_dict(d: Dict[str, Any], candidates: List[str]) -> str:
    """Pick the first matching key from a dict."""
    for c in candidates:
        if c in d:
            return c
    return ""


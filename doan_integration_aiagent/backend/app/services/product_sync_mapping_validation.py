"""Product sync mapping readiness validation and resolution preview."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from app.services.grouped_mapping_engine import (
    _safe_jmespath,
    deep_merge_product_payload,
)


def validate_mapping_readiness(config: Dict[str, Any]) -> Tuple[bool, List[str], List[str]]:
    """
    Structural checks before allowing sync.

    Returns:
        (is_ready, missing_requirements, warnings)
    """
    missing: List[str] = []
    warnings: List[str] = []

    pid = (config.get("product_id_path") or "").strip()
    if not pid:
        missing.append("product_id_path")

    mappings = config.get("mappings") or {}
    md = config.get("mappings_detail") or {}
    md_search = md.get("search") if isinstance(md.get("search"), dict) else {}
    md_pricing = md.get("pricing") if isinstance(md.get("pricing"), dict) else {}
    md_variants = md.get("variants") if isinstance(md.get("variants"), dict) else {}
    md_media = md.get("media") if isinstance(md.get("media"), dict) else {}

    def _s(v: Any) -> str:
        return (v or "").strip() if isinstance(v, str) else ""

    if mappings:
        search = mappings.get("search") or {}
        name_expr = _s(search.get("name")) or _s(md_search.get("name"))
        if not name_expr:
            missing.append("mappings.search.name")

        pricing = mappings.get("pricing") or {}
        variants = mappings.get("variants") or {}
        p_base = _s(pricing.get("base_price")) or _s(md_pricing.get("base_price"))
        v_price = _s(variants.get("price")) or _s(md_variants.get("price"))
        has_price = bool(p_base or v_price)
        if not has_price:
            missing.append("pricing.base_price hoặc variants.price")

        media = mappings.get("media") or {}
        thumb = _s(media.get("thumbnail")) or _s(md_media.get("thumbnail"))
        imgs = _s(media.get("images")) or _s(md_media.get("images"))
        if not thumb and not imgs:
            missing.append("media.thumbnail hoặc media.images")

        if not config.get("api_url"):
            missing.append("api_url")
    else:
        if not (config.get("product_name_path") or "").strip():
            missing.append("product_name_path (legacy mode)")
        if not config.get("api_url"):
            missing.append("api_url")

    detail_on = bool(config.get("detail_enabled")) and bool((config.get("detail_api_url") or "").strip())
    if config.get("detail_enabled") and not (config.get("detail_api_url") or "").strip():
        warnings.append("detail_enabled nhưng thiếu detail_api_url — sẽ chỉ dùng list payload")

    if detail_on and not mappings:
        warnings.append("detail_enabled thường đi kèm canonical mappings để tận dụng description/variants")

    return (len(missing) == 0, missing, warnings)


def build_mapping_resolution_preview(
    *,
    list_sample: Optional[Dict[str, Any]],
    detail_sample: Optional[Dict[str, Any]],
    config: Dict[str, Any],
) -> Dict[str, Any]:
    """
    For each canonical field in simple groups show whether value resolves from detail, list, or merged.
    """
    merged = deep_merge_product_payload(list_sample or {}, detail_sample) if list_sample else (detail_sample or {})
    mappings = config.get("mappings") or {}
    md = config.get("mappings_detail") or {}

    preview: Dict[str, Any] = {}

    def _source_for(expr: str, l_raw: Any, d_raw: Any, m_raw: Any) -> str:
        if not expr:
            return "missing"
        if d_raw is not None and _safe_jmespath(expr, d_raw) not in (None, ""):
            return "detail"
        if l_raw is not None and _safe_jmespath(expr, l_raw) not in (None, ""):
            return "list"
        if _safe_jmespath(expr, m_raw) not in (None, ""):
            return "merged"
        return "missing"

    for group in ("search", "pricing", "detail", "reviews", "media"):
        gmap = mappings.get(group) if isinstance(mappings.get(group), dict) else {}
        gdmap = md.get(group) if isinstance(md.get(group), dict) else {}
        keys = set(gmap.keys()) | set(gdmap.keys())
        fields: Dict[str, Any] = {}
        for k in sorted(keys):
            if k in ("strategy",) or k.endswith("_path") and k not in ("array_path", "object_path"):
                continue
            expr_d = (gdmap.get(k) or "").strip() if isinstance(gdmap.get(k), str) else gdmap.get(k)
            expr_l = (gmap.get(k) or "").strip() if isinstance(gmap.get(k), str) else gmap.get(k)
            src = "missing"
            if expr_d and detail_sample is not None:
                v = _safe_jmespath(str(expr_d), detail_sample)
                if v not in (None, ""):
                    src = "detail"
            if src == "missing" and expr_l and list_sample is not None:
                v = _safe_jmespath(str(expr_l), list_sample)
                if v not in (None, ""):
                    src = "list"
            if src == "missing" and (expr_d or expr_l):
                src = _source_for(str(expr_d or expr_l), list_sample, detail_sample, merged)
            fields[k] = {"source": src, "list_expr": expr_l or "", "detail_expr": expr_d or ""}
        if fields:
            preview[group] = fields

    return preview


def compute_mapping_validation_snapshot(
    config: Dict[str, Any],
    list_sample: Optional[Dict[str, Any]] = None,
    detail_sample: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Persistable snapshot for UI (stored in org product_sync_config)."""
    ready, missing, warnings = validate_mapping_readiness(config)
    preview = build_mapping_resolution_preview(
        list_sample=list_sample,
        detail_sample=detail_sample,
        config=config,
    )
    return {
        "mapping_ready": ready,
        "missing_requirements": missing,
        "warnings": warnings,
        "mapping_resolution_preview": preview,
    }

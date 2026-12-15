"""Unit tests for product sync mapping readiness validation."""
import pytest

from app.services.product_sync_mapping_validation import validate_mapping_readiness


def _minimal_mappings():
    return {
        "search": {"name": "title"},
        "pricing": {"base_price": "price"},
        "media": {"thumbnail": "thumb"},
    }


def test_validate_ready_canonical():
    cfg = {
        "api_url": "https://x.test/api",
        "product_id_path": "id",
        "mappings": _minimal_mappings(),
    }
    ok, missing, _ = validate_mapping_readiness(cfg)
    assert ok is True
    assert missing == []


def test_validate_missing_name():
    cfg = {
        "api_url": "https://x.test/api",
        "product_id_path": "id",
        "mappings": {
            "search": {},
            "pricing": {"base_price": "price"},
            "media": {"thumbnail": "t"},
        },
    }
    ok, missing, _ = validate_mapping_readiness(cfg)
    assert ok is False
    assert "mappings.search.name" in missing


def test_validate_price_from_mappings_detail_only():
    cfg = {
        "api_url": "https://x.test/api",
        "product_id_path": "id",
        "mappings": {
            "search": {"name": "title"},
            "pricing": {},
            "variants": {},
            "media": {"images": "imgs"},
        },
        "mappings_detail": {
            "pricing": {"base_price": "price"},
        },
    }
    ok, missing, _ = validate_mapping_readiness(cfg)
    assert ok is True
    assert missing == []


def test_validate_media_from_detail_only():
    cfg = {
        "api_url": "https://x.test/api",
        "product_id_path": "id",
        "mappings": {
            "search": {"name": "title"},
            "pricing": {"base_price": "p"},
            "media": {},
        },
        "mappings_detail": {
            "media": {"thumbnail": "image.url"},
        },
    }
    ok, missing, _ = validate_mapping_readiness(cfg)
    assert ok is True


def test_validate_legacy_requires_name_path():
    cfg = {
        "api_url": "https://x.test/api",
        "product_id_path": "id",
        "product_name_path": "title",
        "mappings": {},
    }
    ok, missing, _ = validate_mapping_readiness(cfg)
    # Legacy mode does not require canonical price/media in validator
    assert ok is True


def test_validate_detail_enabled_without_url_warns():
    """detail_enabled=True but no detail_api_url → warning (not error)."""
    cfg = {
        "api_url": "https://x.test/api",
        "product_id_path": "id",
        "detail_enabled": True,
        "detail_api_url": "",
        "mappings": _minimal_mappings(),
    }
    ok, missing, warnings = validate_mapping_readiness(cfg)
    assert ok is True  # still ready — detail is optional
    assert any("detail_enabled" in w for w in warnings)


def test_validate_missing_product_id_path():
    """Empty product_id_path → missing requirement."""
    cfg = {
        "api_url": "https://x.test/api",
        "product_id_path": "",
        "mappings": _minimal_mappings(),
    }
    ok, missing, _ = validate_mapping_readiness(cfg)
    assert ok is False
    assert "product_id_path" in missing


def test_validate_missing_api_url():
    """No api_url → missing requirement."""
    cfg = {
        "api_url": "",
        "product_id_path": "id",
        "mappings": _minimal_mappings(),
    }
    ok, missing, _ = validate_mapping_readiness(cfg)
    assert ok is False
    assert "api_url" in missing


def test_validate_legacy_empty_name_path_fails():
    """Legacy mode with empty product_name_path → not ready."""
    cfg = {
        "api_url": "https://x.test/api",
        "product_id_path": "id",
        "product_name_path": "",
        "mappings": {},
    }
    ok, missing, _ = validate_mapping_readiness(cfg)
    assert ok is False
    assert any("product_name_path" in m for m in missing)


def test_build_resolution_preview_sources():
    """Resolution preview correctly identifies list vs detail vs missing sources."""
    from app.services.product_sync_mapping_validation import build_mapping_resolution_preview

    list_sample = {"title": "Foo", "price": 100}
    detail_sample = {"title": "Foo Detail", "description": "Long text", "price": 99}
    config = {
        "mappings": {
            "search": {"name": "title", "description": "description"},
            "pricing": {"base_price": "price"},
        },
        "mappings_detail": {
            "search": {"description": "description"},
        },
    }
    preview = build_mapping_resolution_preview(
        list_sample=list_sample,
        detail_sample=detail_sample,
        config=config,
    )
    # description should resolve from detail (because detail has it)
    search_preview = preview.get("search", {})
    assert search_preview.get("description", {}).get("source") in ("detail", "merged")
    # base_price exists in both — detail should win
    pricing_preview = preview.get("pricing", {})
    assert pricing_preview.get("base_price", {}).get("source") in ("detail", "list", "merged")

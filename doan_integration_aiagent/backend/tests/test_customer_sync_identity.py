from types import SimpleNamespace
from unittest.mock import AsyncMock
import base64
import hashlib
import hmac
import time

import pytest
from fastapi import HTTPException

from app.services.customer_sync import map_customers
from app.services.storefront_identity import authorize_storefront


def test_customer_mapping_requires_unique_ids():
    config = {
        "customers_path": "data.accounts",
        "mappings": {"external_id": "number", "name": "profile.name", "updated_at": "modified"},
    }
    source = {"number": 20, "profile": {"name": "Khách demo"}, "modified": "2026-12-04T09:00:00+07:00"}
    result = map_customers({"data": {"accounts": [source]}}, config)
    assert result == [{
        "external_id": "20", "name": "Khách demo", "updated_at": "2026-12-04T02:00:00+00:00",
        "email": None, "phone": None,
    }]
    with pytest.raises(HTTPException) as duplicate:
        map_customers({"data": {"accounts": [source, source]}}, config)
    assert duplicate.value.status_code == 422


def test_customer_sync_maps_address_book_and_rejects_multiple_defaults():
    config = {"customers_path": "customers", "mappings": {"external_id": "id"}}
    first = {"id": 1, "name": "Hà", "phone": "+84901001005", "province_code": "1", "ward_code": "70",
             "address_detail": "57B Đinh Tiên Hoàng", "address": "57B Đinh Tiên Hoàng, Phường Hoàn Kiếm, Hà Nội",
             "is_default": True}
    source = {"id": "mach-customer-1", "addresses": [first, {**first, "id": 2, "is_default": False}]}
    assert map_customers({"customers": [source]}, config)[0]["addresses"] == source["addresses"]
    assert map_customers({"customers": [{**source, "addresses": []}]}, config)[0]["addresses"] == []
    with pytest.raises(HTTPException) as error:
        map_customers({"customers": [{**source, "addresses": [first, {**first, "id": 2}]}]}, config)
    assert error.value.status_code == 422


@pytest.mark.asyncio
async def test_storefront_proof_binds_customer_tenant_and_expiry():
    guest = "storefront:mach-customer-10"
    slug = "demo"
    key = "shop-secret-for-test"
    name = "Khách demo"
    encoded = base64.urlsafe_b64encode(name.encode()).decode().rstrip("=")
    expiry = str(int(time.time()) + 45)
    payload = "\n".join(("storefront-widget-v1", slug, guest, expiry, encoded))
    signature = hmac.new(key.encode(), payload.encode(), hashlib.sha256).hexdigest()
    proof = ".".join((expiry, encoded, signature))
    shared_config = {"auth": {"type": "bearer", "value": key}}
    db = SimpleNamespace(get=AsyncMock(return_value=SimpleNamespace(
        slug=slug, product_sync_config=shared_config, settings={"storefront_checkout": True},
    )))

    assert await authorize_storefront(db, "first", guest, proof) == name
    assert await authorize_storefront(db, "first", "anonymous-client-id", None) is None
    for other_guest, other_proof in (
        (guest, None),
        ("storefront:mach-customer-11", proof),
        (guest, "1." + encoded + "." + signature),
    ):
        with pytest.raises(HTTPException) as denied:
            await authorize_storefront(db, "first", other_guest, other_proof)
        assert denied.value.status_code == 403
    db.get.return_value.slug = "second"
    with pytest.raises(HTTPException) as denied:
        await authorize_storefront(db, "second", guest, proof)
    assert denied.value.status_code == 403

"""Tenant-scoped import of customer accounts from a shop."""
import json
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx
import jmespath
from fastapi import HTTPException
from sqlalchemy import func, select

from app.config import settings
from app.models.customer import Customer

STATE_KEY = "customer_sync"
MAX_BYTES = 5 * 1024 * 1024
MAX_CUSTOMERS = 10000


async def lock_customer_identity(db, org_id):
    """Serialize customer identity creation across imports, orders and widget starts."""
    await db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended("customer:" + str(org_id), 0))))


async def external_customer(db, org_id, external_id):
    await lock_customer_identity(db, org_id)
    customer = await db.scalar(
        select(Customer).where(Customer.organization_id == org_id, Customer.external_id == external_id)
        .order_by(Customer.created_at, Customer.id).limit(1)
    )
    if customer:
        return customer, False
    customer = Customer(organization_id=org_id, external_id=external_id)
    db.add(customer)
    await db.flush()
    return customer, True


def validate_source(url):
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise HTTPException(400, "URL nguồn không hợp lệ.") from None
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None or parts.fragment:
        raise HTTPException(400, "Nhập URL HTTP hoặc HTTPS hợp lệ, không kèm thông tin đăng nhập.")
    default_port = 443 if parts.scheme == "https" else 80
    origin = f"{parts.scheme}://{parts.hostname}" + (f":{port}" if port and port != default_port else "")
    demo_origins = ("http://host.docker.internal:3100", "http://host.docker.internal:3200")
    if origin not in settings.CUSTOMER_SYNC_ALLOWED_ORIGINS or (
        origin in demo_origins and (parts.path != "/integration/customers" or parts.query)
    ):
        raise HTTPException(400, "Nguồn này chưa nằm trong CUSTOMER_SYNC_ALLOWED_ORIGINS hoặc sai đường dẫn API demo.")


def map_addresses(value, row_index):
    if not isinstance(value, list) or len(value) > 20:
        raise HTTPException(422, f"Dòng {row_index}: danh sách địa chỉ không hợp lệ.")
    limits = {"name": 100, "phone": 35, "province_code": 10, "ward_code": 10, "address_detail": 200, "address": 350}
    addresses = []
    identifiers = set()
    for row in value:
        if (
            not isinstance(row, dict) or type(row.get("id")) is not int or row["id"] <= 0
            or row["id"] in identifiers or type(row.get("is_default")) is not bool
            or any(not isinstance(row.get(key), str) or not row[key].strip() or len(row[key]) > size for key, size in limits.items())
        ):
            raise HTTPException(422, f"Dòng {row_index}: địa chỉ không hợp lệ.")
        identifiers.add(row["id"])
        addresses.append({"id": row["id"], "is_default": row["is_default"], **{key: row[key] for key in limits}})
    if addresses and sum(row["is_default"] for row in addresses) != 1:
        raise HTTPException(422, f"Dòng {row_index}: khách hàng phải có một địa chỉ mặc định.")
    return addresses


def map_customers(payload, config):
    def extract(expression, value):
        return jmespath.search(expression, value) if expression else None

    try:
        rows = extract(config["customers_path"], payload) if config["customers_path"] else payload
        if not isinstance(rows, list) or len(rows) > MAX_CUSTOMERS:
            raise HTTPException(422, "Đường dẫn danh sách không hợp lệ hoặc nguồn vượt giới hạn bản ghi.")
        mapped = []
        seen = set()
        limits = {"external_id": 255, "name": 255, "email": 255, "phone": 50, "updated_at": 64}
        for index, row in enumerate(rows, 1):
            item = {}
            for field, maximum in limits.items():
                value = extract(config["mappings"].get(field), row)
                if field == "external_id" and type(value) is int:
                    value = str(value)
                if value is not None and (not isinstance(value, str) or len(value) > maximum):
                    raise HTTPException(422, f"Dòng {index}: trường {field} không hợp lệ.")
                item[field] = value.strip() or None if isinstance(value, str) else None
            external_id = item["external_id"]
            if not external_id or external_id in seen:
                raise HTTPException(422, f"Dòng {index}: thiếu mã khách hàng hoặc mã bị trùng.")
            if item["updated_at"]:
                try:
                    time = datetime.fromisoformat(item["updated_at"])
                    if time.tzinfo is None:
                        raise ValueError()
                    item["updated_at"] = time.astimezone(timezone.utc).isoformat()
                except ValueError:
                    raise HTTPException(422, f"Dòng {index}: thời điểm cập nhật không hợp lệ.") from None
            address_rows = extract(config["mappings"].get("addresses", "addresses"), row)
            if address_rows is not None:
                item["addresses"] = map_addresses(address_rows, index)
            seen.add(external_id)
            mapped.append(item)
        return mapped
    except jmespath.exceptions.JMESPathError:
        raise HTTPException(422, "Biểu thức ánh xạ JSON không hợp lệ.") from None


async def fetch_customers(config, token):
    url = config["api_url"]
    validate_source(url)
    if not token:
        raise HTTPException(400, "Nhập Bearer token của nguồn khách hàng.")
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=False, trust_env=False) as client:
            async with client.stream("GET", url, headers={"Authorization": "Bearer " + token}) as response:
                if not response.is_success:
                    raise HTTPException(502, f"API khách hàng trả HTTP {response.status_code}.")
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > MAX_BYTES:
                        raise HTTPException(502, "Phản hồi API khách hàng vượt giới hạn kích thước.")
                    body.extend(chunk)
        return map_customers(json.loads(body), config)
    except (httpx.HTTPError, ValueError, RecursionError):
        raise HTTPException(502, "Không đọc được JSON từ API khách hàng.") from None


async def import_customers(db, org_id, rows):
    counts = {"created": 0, "updated": 0, "unchanged": 0, "total": len(rows)}
    for item in rows:
        customer, created = await external_customer(db, org_id, item["external_id"])
        fields = ("name", "email", "phone")
        previous = (customer.extra_data or {}).get(STATE_KEY) or {}
        if item["updated_at"] and previous.get("updated_at") and (
            datetime.fromisoformat(item["updated_at"]) < datetime.fromisoformat(previous["updated_at"])
        ):
            counts["unchanged"] += 1
            continue
        source = {**previous, "updated_at": item["updated_at"]}
        if "addresses" in item:
            source["addresses"] = item["addresses"]
        unchanged = all(getattr(customer, field) == item[field] for field in fields) and (
            (customer.extra_data or {}).get(STATE_KEY) == source
        )
        if unchanged and not created:
            counts["unchanged"] += 1
            continue
        for field in fields:
            setattr(customer, field, item[field])
        customer.extra_data = {**(customer.extra_data or {}), STATE_KEY: source}
        counts["created" if created else "updated"] += 1
    return counts

"""Send authorized tenant operations to the corresponding demo shop."""

import os

import httpx
from fastapi import HTTPException
from app.models.organization import Organization


DEMO_SHOPS = {
    "mach-mobile-demo": (3100, "MACH_MOBILE_WRITE_TOKEN"),
    "nep-studio-demo": (3200, "NEP_STUDIO_WRITE_TOKEN"),
}


async def get_shop_organization(db, org_id):
    org = await db.get(Organization, org_id) if org_id else None
    if not org:
        raise HTTPException(404, "Không tìm thấy tenant.")
    return org


def shop_connection(slug: str):
    shop = DEMO_SHOPS.get(slug)
    if shop is None:
        return None
    port, env_key = shop
    token = os.environ.get(env_key, "")
    return (f"http://host.docker.internal:{port}/integration/manage", token) if len(token) >= 32 else None


async def shop_request(slug: str, path: str, method: str, *, headers=None, body=None):
    connection = shop_connection(slug)
    if connection is None:
        raise HTTPException(409, "Tenant chưa cấu hình quyền ghi tại shop.")
    origin, token = connection
    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=False, trust_env=False) as client:
            response = await client.request(
                method, origin + path,
                headers={**(headers or {}), "Authorization": f"Bearer {token}"},
                json=body,
            )
    except httpx.RequestError as exc:
        raise HTTPException(503, "Chưa xác nhận được kết quả từ shop. Hãy thử lại với cùng mã yêu cầu.") from exc
    if response.status_code in {400, 404, 409, 422}:
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        detail = payload.get("error") if isinstance(payload, dict) else None
        raise HTTPException(response.status_code, detail if isinstance(detail, str) else "Shop từ chối thao tác.")
    if not response.is_success:
        raise HTTPException(502, "Shop chưa xác nhận thao tác. Kiểm tra cấu hình quyền ghi.")
    try:
        return response.json()
    except ValueError as exc:
        raise HTTPException(502, "Shop trả kết quả không hợp lệ.") from exc

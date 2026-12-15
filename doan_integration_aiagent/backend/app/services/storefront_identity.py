"""Verify the account assertion forwarded by the storefront's authenticated proxy."""
import base64
import binascii
import hashlib
import hmac
import re
import time

from fastapi import HTTPException

from app.models.organization import Organization

PREFIX = "storefront:"
PROOF_HEADER = "x-storefront-proof"
GUEST_PATTERN = r"(?:[0-9a-fA-F-]{36}|storefront:[A-Za-z0-9-]{1,80})"


def is_storefront(guest_id):
    return bool(guest_id and guest_id.startswith(PREFIX))


async def authorize_storefront(db, org_id, guest_id, proof):
    if not is_storefront(guest_id):
        return None
    denied = HTTPException(403, "Cần xác thực phiên tài khoản tại cửa hàng.")
    if not proof or len(proof) > 1200 or not re.fullmatch(GUEST_PATTERN, guest_id):
        raise denied
    expiry, separator, suffix = proof.partition(".")
    encoded_name, dot, signature = suffix.partition(".")
    if not separator or not dot or not expiry.isascii() or not expiry.isdigit() or len(expiry) > 12:
        raise denied
    now = int(time.time())
    if not now <= int(expiry) <= now + 120:
        raise denied
    org = await db.get(Organization, org_id)
    auth = ((org.product_sync_config or {}).get("auth") or {}) if org else {}
    key = auth.get("value")
    if not org or not (org.settings or {}).get("storefront_checkout") or auth.get("type") != "bearer" or not key:
        raise denied
    payload = "\n".join(("storefront-widget-v1", org.slug, guest_id, expiry, encoded_name))
    expected = hmac.new(key.encode(), payload.encode(), hashlib.sha256).hexdigest()
    if not signature.isascii() or not hmac.compare_digest(signature, expected):
        raise denied
    try:
        name = base64.urlsafe_b64decode(encoded_name + "=" * (-len(encoded_name) % 4)).decode()
    except (ValueError, UnicodeError, binascii.Error):
        raise denied from None
    if not name or len(name) > 100:
        raise denied
    return name

"""Facebook Messenger: signature verification and outbound Send API."""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import re
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.security import api_key_encryption
from app.models import Conversation
from app.models.channel_connection import ChannelConnection, ChannelType

logger = logging.getLogger(__name__)

_FB_MAX_TEXT = 2000
_MAX_MESSENGER_IMAGES = 10
_FB_OUTSIDE_WINDOW_CODE = 10
_FB_OUTSIDE_WINDOW_SUBCODE = 2018278
_FB_HUMAN_AGENT_TAG = "HUMAN_AGENT"

_MD_IMG = re.compile(r"!\[[^\]]*\]\(([^)]+)\)", re.IGNORECASE)
_RE_CLOUDINARY = re.compile(
    r"https?://res\.cloudinary\.com/[^\s\)\]<>\"']+",
    re.IGNORECASE,
)
_RE_IMG_EXT = re.compile(
    r"https?://[^\s\)\]<>\"']+\.(?:jpg|jpeg|png|gif|webp)(?:\?[^\s\)\]<>\"']*)?",
    re.IGNORECASE,
)


def remove_markdown_images(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)


def extract_image_urls_for_messenger(content: str) -> List[str]:
    """Ordered unique HTTPS image URLs: markdown images, Cloudinary, then extension URLs."""
    seen: set[str] = set()
    out: List[str] = []
    raw = content or ""

    for m in _MD_IMG.finditer(raw):
        u = m.group(1).strip().strip('"').strip("'")
        if u.startswith("http") and u not in seen:
            seen.add(u)
            out.append(u)
        if len(out) >= _MAX_MESSENGER_IMAGES:
            return out

    for rx in (_RE_CLOUDINARY, _RE_IMG_EXT):
        for m in rx.finditer(raw):
            u = m.group(0).rstrip(").,;")
            if u.startswith("http") and u not in seen:
                seen.add(u)
                out.append(u)
            if len(out) >= _MAX_MESSENGER_IMAGES:
                return out

    return out


async def fetch_messenger_user_profile(
    page_access_token: str,
    psid: str,
) -> Dict[str, Any]:
    """
    Messenger User Profile: GET /{psid}?fields=... with Page access token.
    See: https://developers.facebook.com/docs/messenger-platform/identity/user-profile
    """
    ver = settings.FACEBOOK_GRAPH_API_VERSION
    url = f"https://graph.facebook.com/{ver}/{psid}"
    params = {
        "fields": "first_name,last_name,name,profile_pic",
        "access_token": page_access_token,
    }
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(url, params=params)
    if r.status_code >= 400:
        logger.warning(
            "Messenger user profile failed psid=%s status=%s body=%s",
            psid,
            r.status_code,
            r.text[:400],
        )
        return {}
    try:
        return r.json()
    except Exception as e:
        logger.warning("Messenger user profile JSON error: %s", e)
        return {}


def messenger_display_name(data: Dict[str, Any]) -> Optional[str]:
    n = (data.get("name") or "").strip()
    if n:
        return n
    fn = (data.get("first_name") or "").strip()
    ln = (data.get("last_name") or "").strip()
    parts = [x for x in (fn, ln) if x]
    return " ".join(parts) if parts else None


def messenger_profile_pic_url(data: Dict[str, Any]) -> Optional[str]:
    pic = data.get("profile_pic")
    if isinstance(pic, str) and pic.startswith("http"):
        return pic
    if isinstance(pic, dict):
        return pic.get("data", {}).get("url") or pic.get("url")
    return None


def verify_x_hub_signature_256(
    raw_body: bytes,
    signature_header: Optional[str],
    app_secret: str,
) -> bool:
    """
    Validate Meta webhook `X-Hub-Signature-256: sha256=<hex>`.
    """
    if not signature_header or not app_secret:
        return False
    header = signature_header.strip()
    if not header.startswith("sha256="):
        return False
    expected_hex = header[7:].strip()
    try:
        expected = bytes.fromhex(expected_hex)
    except ValueError:
        return False
    mac = hmac.new(
        app_secret.encode("utf-8"),
        msg=raw_body,
        digestmod=hashlib.sha256,
    ).digest()
    return hmac.compare_digest(mac, expected)


def strip_markdown_for_messenger(text: str) -> str:
    """Best-effort plain text for Messenger (no full markdown support)."""
    if not text:
        return ""
    s = text
    s = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"```[\s\S]*?```", " ", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]+)\*", r"\1", s)
    s = re.sub(r"__([^_]+)__", r"\1", s)
    s = re.sub(r"_([^_]+)_", r"\1", s)
    return s.strip()


def text_for_messenger_after_images(content: str, image_urls: List[str]) -> str:
    """Plain text for Messenger: drop markdown images and duplicate standalone image URLs."""
    s = remove_markdown_images(content or "")
    for u in sorted(set(image_urls), key=len, reverse=True):
        s = s.replace(u, " ")
    s = re.sub(r"\s+", " ", s).strip()
    return strip_markdown_for_messenger(s)


def decrypt_app_secret(conn: ChannelConnection) -> Optional[str]:
    raw = conn.app_secret_encrypted
    if not raw:
        return None
    try:
        return api_key_encryption.decrypt(raw)
    except Exception as e:
        logger.warning("Failed to decrypt channel app secret: %s", e)
        return None


def decrypt_page_access_token(conn: ChannelConnection) -> Optional[str]:
    raw = conn.access_token_encrypted
    if not raw:
        return None
    try:
        return api_key_encryption.decrypt(raw)
    except Exception as e:
        logger.warning("Failed to decrypt page access token: %s", e)
        return None


def _extract_messenger_error_payload(body_text: str) -> Dict[str, Any]:
    if not body_text:
        return {}
    try:
        payload = json.loads(body_text)
    except Exception:
        return {}
    if isinstance(payload, dict):
        err = payload.get("error")
        if isinstance(err, dict):
            return err
    return {}


def _is_outside_allowed_window_error(status_code: int, body_text: str) -> bool:
    if status_code != 400:
        return False
    err = _extract_messenger_error_payload(body_text)
    code = err.get("code")
    subcode = err.get("error_subcode")
    return (
        code == _FB_OUTSIDE_WINDOW_CODE
        and subcode == _FB_OUTSIDE_WINDOW_SUBCODE
    )


async def send_text_message_plain(
    page_access_token: str,
    recipient_psid: str,
    plain: str,
    *,
    messaging_type: str = "RESPONSE",
    tag: Optional[str] = None,
) -> None:
    """POST /me/messages with already-stripped text."""
    if not plain:
        return
    if len(plain) > _FB_MAX_TEXT:
        plain = plain[: _FB_MAX_TEXT - 1] + "…"

    ver = settings.FACEBOOK_GRAPH_API_VERSION
    url = f"https://graph.facebook.com/{ver}/me/messages"
    payload = {
        "recipient": {"id": recipient_psid},
        "messaging_type": messaging_type,
        "message": {"text": plain},
    }
    if tag and messaging_type == "MESSAGE_TAG":
        payload["tag"] = tag
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.post(
            url,
            params={"access_token": page_access_token},
            json=payload,
        )
    if r.status_code >= 400:
        if (
            messaging_type == "RESPONSE"
            and _is_outside_allowed_window_error(r.status_code, r.text)
        ):
            logger.info(
                "Messenger RESPONSE outside 24h window; retrying with MESSAGE_TAG=%s",
                _FB_HUMAN_AGENT_TAG,
            )
            await send_text_message_plain(
                page_access_token,
                recipient_psid,
                plain,
                messaging_type="MESSAGE_TAG",
                tag=_FB_HUMAN_AGENT_TAG,
            )
            return
        logger.error(
            "Messenger send failed: %s %s",
            r.status_code,
            r.text[:500],
        )
        raise RuntimeError(f"Messenger API error: {r.status_code} {r.text[:200]}")


async def send_text_message(
    page_access_token: str,
    recipient_psid: str,
    text: str,
) -> None:
    """POST /me/messages (Page-scoped token)."""
    plain = strip_markdown_for_messenger(text)
    await send_text_message_plain(page_access_token, recipient_psid, plain)


async def send_image_message(
    page_access_token: str,
    recipient_psid: str,
    image_url: str,
    *,
    messaging_type: str = "RESPONSE",
    tag: Optional[str] = None,
) -> None:
    """Send a single image attachment (HTTPS URL must be publicly reachable)."""
    url = (image_url or "").strip()
    if not url.startswith("http"):
        return

    ver = settings.FACEBOOK_GRAPH_API_VERSION
    api_url = f"https://graph.facebook.com/{ver}/me/messages"
    payload = {
        "recipient": {"id": recipient_psid},
        "messaging_type": messaging_type,
        "message": {
            "attachment": {
                "type": "image",
                "payload": {"url": url, "is_reusable": True},
            }
        },
    }
    if tag and messaging_type == "MESSAGE_TAG":
        payload["tag"] = tag
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            api_url,
            params={"access_token": page_access_token},
            json=payload,
        )
    if r.status_code >= 400:
        if (
            messaging_type == "RESPONSE"
            and _is_outside_allowed_window_error(r.status_code, r.text)
        ):
            logger.info(
                "Messenger image RESPONSE outside 24h window; retrying with MESSAGE_TAG=%s",
                _FB_HUMAN_AGENT_TAG,
            )
            await send_image_message(
                page_access_token,
                recipient_psid,
                url,
                messaging_type="MESSAGE_TAG",
                tag=_FB_HUMAN_AGENT_TAG,
            )
            return
        logger.error(
            "Messenger image send failed: %s %s",
            r.status_code,
            r.text[:500],
        )
        raise RuntimeError(f"Messenger API error: {r.status_code} {r.text[:200]}")


async def send_messenger_message_bundle(
    page_access_token: str,
    recipient_psid: str,
    raw_content: str,
) -> None:
    """Send plain text (if any) then image attachments for markdown / Cloudinary / .jpg URLs."""
    urls = extract_image_urls_for_messenger(raw_content)
    plain = text_for_messenger_after_images(raw_content, urls)
    if plain:
        await send_text_message_plain(page_access_token, recipient_psid, plain)
    for u in urls:
        try:
            await send_image_message(page_access_token, recipient_psid, u)
        except Exception as e:
            logger.warning("Messenger image send skipped/failed url=%s err=%s", u[:80], e)


def parse_guest_psid(guest_id: Optional[str]) -> Optional[str]:
    if not guest_id or not guest_id.startswith("fb:"):
        return None
    return guest_id[3:] if len(guest_id) > 3 else None


async def try_send_facebook_outbound(
    db: AsyncSession,
    conversation: Conversation,
    text: str,
) -> None:
    """Deliver a staff/dashboard message to Messenger when the thread is Facebook."""
    if conversation.channel != "facebook":
        return
    psid = parse_guest_psid(conversation.guest_id)
    page_id = (conversation.extra_data or {}).get("facebook_page_id")
    if not psid or not page_id:
        return
    r = await db.execute(
        select(ChannelConnection).where(
            ChannelConnection.organization_id == conversation.organization_id,
            ChannelConnection.channel == ChannelType.FACEBOOK,
            ChannelConnection.channel_external_id == str(page_id),
        )
    )
    conn = r.scalar_one_or_none()
    if not conn:
        return
    token = decrypt_page_access_token(conn)
    if not token:
        return
    try:
        await send_messenger_message_bundle(token, psid, text)
    except Exception as e:
        logger.warning("Facebook outbound failed: %s", e)

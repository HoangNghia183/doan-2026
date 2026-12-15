"""Map Facebook Messenger webhook `messaging[]` items to inbound text + dedupe ids."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_MAX_EXT_ID = 255


@dataclass
class FacebookInboundNormalized:
    """One user-originated webhook item ready for persistence / AI."""

    text: str
    dedupe_id: str
    skip_ai: bool
    immediate: bool
    """If True, do not enqueue Redis debounce (postback, reaction)."""


def _truncate_mid(s: str) -> str:
    s = (s or "").strip()
    if len(s) <= _MAX_EXT_ID:
        return s
    return s[: _MAX_EXT_ID - 1] + "…"


def _lines_for_attachment(att: Dict[str, Any]) -> List[str]:
    t = (att.get("type") or "").lower()
    payload = att.get("payload") if isinstance(att.get("payload"), dict) else {}
    url = payload.get("url")
    if t == "image":
        if url:
            return [f"[Ảnh] {url}"]
        sid = payload.get("sticker_id")
        if sid is not None:
            return [f"[Sticker] sticker_id={sid}"]
        return ["[Ảnh / hình đính kèm — không lấy được URL]"]
    if t == "video":
        return [f"[Video] {url or '(không có URL)'}"]
    if t == "audio":
        return [f"[Ghi âm] {url or '(không có URL)'}"]
    if t == "file":
        name = payload.get("name") or payload.get("filename")
        extra = f" ({name})" if name else ""
        return [f"[Tệp đính kèm]{extra} {url or ''}".strip()]
    if t == "location":
        coords = payload.get("coordinates") if isinstance(payload.get("coordinates"), dict) else {}
        lat = coords.get("lat") if coords else payload.get("lat")
        lng = coords.get("long") if coords else payload.get("long")
        if lat is not None and lng is not None:
            return [f"[Vị trí] lat={lat}, long={lng}"]
        return ["[Vị trí] (không có tọa độ)"]
    if t in ("template", "fallback"):
        return [f"[Đính kèm {t}] {url or payload}"]
    return [f"[Đính kèm {t or 'unknown'}] {url or payload}"]


def normalize_facebook_messaging_event(
    event: Dict[str, Any],
    psid: str,
) -> Optional[FacebookInboundNormalized]:
    """
    Convert one `entry.messaging[]` object into text for the conversation.

    Returns None if this envelope should be ignored (no user-visible content).
    """
    ts = event.get("timestamp")
    ts_str = str(ts) if ts is not None else "0"

    if event.get("postback") is not None:
        pb = event["postback"] if isinstance(event["postback"], dict) else {}
        title = (pb.get("title") or "").strip()
        payload = (pb.get("payload") or "").strip()
        ref = pb.get("referral")
        lines: List[str] = ["[Khách bấm nút / Postback]"]
        if title:
            lines.append(f"Nhãn: {title}")
        if payload:
            lines.append(f"Payload: {payload}")
        if ref:
            lines.append(f"Referral: {ref}")
        text = "\n".join(lines)
        mid = pb.get("mid") or f"fb_pb_{ts_str}_{psid}"
        return FacebookInboundNormalized(
            text=text,
            dedupe_id=_truncate_mid(str(mid)),
            skip_ai=False,
            immediate=True,
        )

    if event.get("reaction") is not None:
        rx = event["reaction"] if isinstance(event["reaction"], dict) else {}
        action = (rx.get("action") or "").lower() or "react"
        emoji = (rx.get("emoji") or "").strip()
        rname = (rx.get("reaction") or "other").strip()
        orig_mid = (rx.get("mid") or "").strip()
        parts = [f"[Cảm xúc / reaction] {action}: {rname}"]
        if emoji:
            parts.append(f"Emoji: {emoji}")
        if orig_mid:
            parts.append(f"Tin gốc (mid): {orig_mid}")
        text = "\n".join(parts)
        eid = f"fb_react_{ts_str}_{psid}_{orig_mid}_{action}_{rname}"
        return FacebookInboundNormalized(
            text=text,
            dedupe_id=_truncate_mid(eid),
            skip_ai=True,
            immediate=True,
        )

    msg = event.get("message")
    if not isinstance(msg, dict):
        return None

    if msg.get("is_echo"):
        return None

    mid = (msg.get("mid") or "").strip()
    parts: List[str] = []

    mtext = (msg.get("text") or "").strip()
    if mtext:
        parts.append(mtext)

    qr = msg.get("quick_reply") if isinstance(msg.get("quick_reply"), dict) else {}
    qrp = (qr.get("payload") or "").strip()
    if qrp:
        parts.append(f"[Trả lời nhanh] {qrp}")

    attachments = msg.get("attachments") or []
    if isinstance(attachments, list):
        for att in attachments:
            if isinstance(att, dict):
                parts.extend(_lines_for_attachment(att))

    if not parts:
        logger.debug("Facebook inbound: empty message object mid=%s", mid or "?")
        return None

    merged = "\n".join(parts)
    dedupe = mid if mid else f"fb_msg_{ts_str}_{psid}"
    return FacebookInboundNormalized(
        text=merged,
        dedupe_id=_truncate_mid(dedupe),
        skip_ai=False,
        immediate=False,
    )

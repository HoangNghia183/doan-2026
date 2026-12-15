"""
Contact confirmation: place_order + phone_support intents only.
Requires full name + detailed address + phone; user confirms in chat -> upsert Contact.
"""
from __future__ import annotations

import asyncio
import re
import json
import unicodedata
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.models.conversation import Conversation
from app.models.message import MessageSender
from app.services.contact_extraction_service import (
    build_conversation_context_for_extraction,
    extract_contacts_from_message,
    extract_phones,
    extract_contacts_with_llm,
)

CONTACT_CONFIRM_KEY = "contact_confirm"
SOURCE_USER_CONFIRMED = "user_confirmed_in_chat"

TriggerIntent = Literal["place_order", "phone_support"]

CONTACT_CONFIRM_ANALYZER_PROMPT = """Bạn là bộ phân tích cho flow xác nhận liên hệ của chatbot bán hàng.
Nhiệm vụ: trong CUNG MỘT lần phân tích, vừa gắn nhãn ý định vừa trích xuất thông tin liên hệ nếu có.

Chỉ chọn 1 label:
- place_order: khách đã thể hiện ý định đặt mua/chốt đơn rõ ràng (muốn đặt, chốt, mua ngay, đặt giúp).
- phone_support: khách yêu cầu được gọi lại/tư vấn qua điện thoại rõ ràng.
- none: còn lại (hỏi giá, hỏi thông tin sản phẩm, hỏi ship, tham khảo, chưa chốt mua/gọi).

Quy tắc quan trọng:
- Nếu khách gửi một dòng có họ tên + số điện thoại + địa chỉ (kể cả chỉ tên tỉnh/thành), coi là để lại liên hệ: label phone_support và trích xuất đủ contact.
- Nếu chỉ hỏi thông tin (giá, còn hàng, ship về đâu, chính sách) thì phải là "none".
- Nếu câu có địa danh nhưng rõ ràng chỉ đang hỏi tham khảo (có dấu hỏi, "giá", "ship về") và không kèm họ tên/SĐT thì là "none".
- Không suy diễn quá mức.
- Ưu tiên trích xuất từ nội dung người dùng hiện tại, ngữ cảnh chỉ để giảm nhầm lẫn.

Trả về JSON duy nhất theo format:
{{
  "label":"place_order|phone_support|none",
  "confidence":0.0-1.0,
  "reason":"ngan gon",
  "contact":{{
    "name": string|null,
    "phone": string|null,
    "email": string|null,
    "address": string|null
  }}
}}

Ngữ cảnh hội thoại gần đây:
{conversation_context}

Tin nhắn khách hàng hiện tại:
{message}
"""

_PLACE_ORDER_PATTERNS = (
    "đặt hàng",
    "dat hang",
    "mua hàng",
    "mua hang",
    "chốt đơn",
    "chot don",
    "checkout",
    "thanh toán",
    "thanh toan",
    "place order",
    "đặt mua",
    "dat mua",
    "order giúp",
    "order giup",
    "gửi hàng cho",
    "gui hang cho",
    "ship cho",
    "mua ngay",
    "mua giúp",
)

_PHONE_SUPPORT_PATTERNS = (
    "gọi lại",
    "goi lai",
    "gọi cho tôi",
    "goi cho toi",
    "call me",
    "gọi điện",
    "goi dien",
    "hotline",
    "tư vấn qua điện thoại",
    "tu van qua dien thoai",
    "liên hệ qua điện thoại",
    "lien he qua dien thoai",
    "nhờ gọi",
    "nho goi",
    "gọi cho em",
    "gọi mình",
    "để lại số",
    "de lai so",
)

_YES_RE = re.compile(
    r"^(đúng|dung|chính xác|chinh xac|xác nhận|xac nhan|ok|okay|yes|ừ|u|vâng|vang|chốt|chot|confirm|đồng ý|dong y)\b",
    re.IGNORECASE,
)
_NO_RE = re.compile(
    r"^(không|khong|sai|chưa|chua|đổi|doi|sửa|sua|no|change|wrong)\b",
    re.IGNORECASE,
)

PLUS_PHONE_RE = re.compile(r"\+\d[\d\s().-]{5,18}\d")

# Chỉ tên tỉnh/thành — không đủ để giao hàng / liên hệ
_VAGUE_ADDRESS_ONLY = frozenset(
    {
        "ha noi",
        "hanoi",
        "hà nội",
        "tp hcm",
        "tp. hcm",
        "ho chi minh",
        "hồ chí minh",
        "ho chi minh city",
        "da nang",
        "đà nẵng",
        "can tho",
        "cần thơ",
        "hai phong",
        "hải phòng",
        "hue",
        "huế",
        "nha trang",
        "viet nam",
        "việt nam",
        "vn",
    }
)

_NAME_HEURISTIC_RES = (
    re.compile(r"(?:^|[\n.])\s*(?:họ\s*và\s*tên|họ\s*tên|tên)\s*[:\-]?\s*(.+?)(?:\n|$)", re.IGNORECASE),
    re.compile(r"^\s*tên\s+(.+)$", re.IGNORECASE),
    re.compile(
        r"(?:^|\s)(?:tôi|mình|em)\s+(?:tên|là)\s+(.+?)(?:[.,;]|$)", re.IGNORECASE
    ),
)

_INQUIRY_ONLY_PATTERNS = (
    "giá",
    "gia",
    "bao nhiêu",
    "bao nhieu",
    "được không",
    "duoc khong",
    "có ship",
    "co ship",
    "ship về",
    "ship ve",
    "giao về",
    "giao ve",
)

_NAME_REFUSAL_PATTERNS = (
    "không muốn cung cấp tên",
    "khong muon cung cap ten",
    "không tiện cung cấp tên",
    "khong tien cung cap ten",
    "không muốn cho tên",
    "khong muon cho ten",
    "không cần tên",
    "khong can ten",
    "khỏi cần tên",
    "khoi can ten",
    "no name",
    "without name",
)


def _is_structured_contact_line_message(message: str) -> bool:
    """
    One-line contact submission: name + phone + (optional) location, without keywords
    like 'đặt hàng' / 'gọi lại'. These must still enter the analyzer + extraction flow.
    """
    text = (message or "").strip()
    if len(text) < 12:
        return False
    low = text.lower()
    if _is_inquiry_only_message(low):
        return False
    phones = extract_phones(text)
    if not phones:
        return False
    parts = re.split(r"\s+", text)
    if len(parts) < 3:
        return False
    return True


def _should_run_ai_contact_classifier(message_lower: str) -> bool:
    """
    Only run analyzer LLM when message contains intent-like cues.
    Prevents unnecessary blocking for normal product lookup turns.
    """
    text = (message_lower or "").strip()
    if not text:
        return False
    if _is_structured_contact_line_message(text):
        return True

    cue_phrases = (
        _PLACE_ORDER_PATTERNS
        + _PHONE_SUPPORT_PATTERNS
        + (
            "đặt",
            "dat",
            "mua",
            "chốt",
            "chot",
            "order",
            "checkout",
            "gọi",
            "goi",
            "hotline",
            "liên hệ",
            "lien he",
            "tư vấn",
            "tu van",
            "số điện thoại",
            "so dien thoai",
        )
    )
    return any(_contains_trigger_phrase(text, p) for p in cue_phrases)


def _coerce_trigger_for_structured_line(
    label: Optional[TriggerIntent],
    draft: DraftContact,
    message_text: str,
) -> Optional[TriggerIntent]:
    """If analyzer returns none but message is clearly a contact line, start phone_support flow."""
    if label in ("place_order", "phone_support"):
        return label
    if not _is_structured_contact_line_message(message_text):
        return label
    d = draft.as_dict()
    if d.get("phone") or extract_international_phones(message_text):
        return "phone_support"
    return label


def classify_contact_trigger(message_lower: str) -> Optional[TriggerIntent]:
    if _is_inquiry_only_message(message_lower):
        return None

    if any(_contains_trigger_phrase(message_lower, p) for p in _PLACE_ORDER_PATTERNS):
        return "place_order"
    if any(_contains_trigger_phrase(message_lower, p) for p in _PHONE_SUPPORT_PATTERNS):
        return "phone_support"
    return None


def _parse_contact_trigger_label(raw: str) -> Optional[TriggerIntent]:
    text = (raw or "").strip()
    if not text:
        return None
    try:
        if text.startswith("```"):
            m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
            if m:
                text = m.group(1).strip()
        if text and not text.startswith("{"):
            m = re.search(r"\{[\s\S]*\}", text)
            if m:
                text = m.group(0)
        payload = json.loads(text)
        label = str(payload.get("label", "")).strip().lower()
    except Exception:
        return None

    if label in ("place_order", "phone_support"):
        return label  # type: ignore[return-value]
    return None


def _parse_contact_analyzer_payload(raw: str) -> tuple[Optional[TriggerIntent], Dict[str, Any]]:
    text = (raw or "").strip()
    if not text:
        return None, {}
    try:
        if text.startswith("```"):
            m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
            if m:
                text = m.group(1).strip()
        if text and not text.startswith("{"):
            m = re.search(r"\{[\s\S]*\}", text)
            if m:
                text = m.group(0)
        payload = json.loads(text)
    except Exception:
        return None, {}

    label_raw = str(payload.get("label", "")).strip().lower()
    label: Optional[TriggerIntent]
    if label_raw in ("place_order", "phone_support"):
        label = label_raw  # type: ignore[assignment]
    else:
        label = None
    contact = payload.get("contact")
    return label, (contact if isinstance(contact, dict) else {})


def _draft_from_analyzer_contact(ai_contact: Dict[str, Any], text_blob: str) -> DraftContact:
    phones = extract_international_phones(text_blob)
    emails = extract_contacts_from_message(text_blob).get("emails") or []

    phone = None
    if phones:
        phone = phones[-1]
    elif ai_contact.get("phone"):
        p = normalize_phone_display(str(ai_contact.get("phone")))
        if is_plausible_international_phone(p):
            phone = p

    email = emails[-1] if emails else (ai_contact.get("email") if ai_contact.get("email") else None)
    name = ai_contact.get("name") if ai_contact.get("name") else None
    address = ai_contact.get("address") if ai_contact.get("address") else None
    return DraftContact(
        name=str(name).strip() if name else None,
        phone=phone,
        address=str(address).strip() if address else None,
        email=str(email).strip() if email else None,
    )


async def detect_contact_trigger_with_ai(
    db: AsyncSession,
    organization_id: uuid.UUID,
    message_content: str,
    conversation_context: Optional[str] = None,
) -> tuple[Optional[TriggerIntent], DraftContact]:
    from app.services.api_key_service import ApiKeyService
    from app.services.llm_router import llm_router

    fallback_trigger = classify_contact_trigger(message_content.lower().strip())
    fallback_draft = _draft_from_analyzer_contact({}, message_content)
    if fallback_trigger is None and not _should_run_ai_contact_classifier(message_content.lower().strip()):
        return None, fallback_draft

    keys = await ApiKeyService.get_chat_keys_by_priority(
        db=db, organization_id=organization_id, decrypt=True
    )
    if not keys:
        fb = fallback_draft
        coerced = _coerce_trigger_for_structured_line(fallback_trigger, fb, message_content)
        if coerced:
            return coerced, fb
        return fallback_trigger, fallback_draft

    key = keys[0]
    prompt = CONTACT_CONFIRM_ANALYZER_PROMPT.format(
        message=message_content.strip(),
        conversation_context=(conversation_context or "(không có)"),
    )
    try:
        resp = await asyncio.wait_for(
            llm_router.generate(
                model=key.model_name or "gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                api_key=key.key_plain,
                provider=key.provider,
                base_url=key.base_url,
                max_tokens=220,
                temperature=0.0,
            ),
            timeout=6.0,
        )
        label, ai_contact = _parse_contact_analyzer_payload(resp.content)
        draft = _draft_from_analyzer_contact(ai_contact, message_content)
        label = _coerce_trigger_for_structured_line(label, draft, message_content)
        return label, draft
    except Exception:
        fb = fallback_draft
        coerced = _coerce_trigger_for_structured_line(fallback_trigger, fb, message_content)
        if coerced:
            return coerced, fb
        return fallback_trigger, fallback_draft


def _contains_trigger_phrase(message: str, phrase: str) -> bool:
    """
    Match trigger phrases with token boundaries for ASCII words.
    Prevent false positives such as "iphone13" matching "phone".
    """
    if not phrase:
        return False

    if " " in phrase:
        return phrase in message

    if phrase.isascii():
        return re.search(rf"(?<![A-Za-z0-9]){re.escape(phrase)}(?![A-Za-z0-9])", message) is not None

    return phrase in message


def _is_inquiry_only_message(message: str) -> bool:
    """
    Suppress contact-confirm trigger for informational product/shipping questions.
    Example: "giá iphone 13 và ship về Hà Nội được không?"
    """
    if not message:
        return False

    has_question = "?" in message
    has_inquiry_phrase = any(p in message for p in _INQUIRY_ONLY_PATTERNS)
    has_commit_phrase = any(
        p in message
        for p in (
            "đặt hàng",
            "dat hang",
            "chốt đơn",
            "chot don",
            "mua ngay",
            "mua giúp",
            "mua giup",
            "order giúp",
            "order giup",
            "gọi lại",
            "goi lai",
            "call me",
            "hotline",
        )
    )
    return (has_question or has_inquiry_phrase) and not has_commit_phrase


def _is_name_refusal_message(message: str) -> bool:
    text = (message or "").strip().lower()
    if not text:
        return False
    return any(p in text for p in _NAME_REFUSAL_PATTERNS)


def _looks_like_contact_update_or_confirmation(message: str) -> bool:
    text = (message or "").strip()
    low = text.lower()
    if not text:
        return False
    if _YES_RE.search(text) or _NO_RE.search(text):
        return True
    if _is_name_refusal_message(text):
        return True
    if _extract_name_heuristic(text):
        return True
    if extract_international_phones(text):
        return True
    if "@" in text:
        return True
    contact_keywords = (
        "địa chỉ", "dia chi", "sđt", "sdt", "số điện thoại", "so dien thoai",
        "phone", "họ tên", "ho ten", "tên tôi", "ten toi",
    )
    return any(k in low for k in contact_keywords)


def _digit_count(s: str) -> int:
    return sum(c.isdigit() for c in s)


def normalize_phone_display(raw: str) -> str:
    s = raw.strip()
    if not s:
        return ""
    if s.startswith("+"):
        rest = re.sub(r"\D", "", s[1:])
        return f"+{rest}" if rest else ""
    digits = re.sub(r"\D", "", s)
    return digits


def is_plausible_international_phone(raw: str) -> bool:
    norm = normalize_phone_display(raw)
    n = _digit_count(norm)
    return 8 <= n <= 19


def extract_international_phones(text: str) -> List[str]:
    seen: set[str] = set()
    out: List[str] = []
    for m in PLUS_PHONE_RE.finditer(text):
        n = normalize_phone_display(m.group(0))
        if is_plausible_international_phone(n) and n not in seen:
            seen.add(n)
            out.append(n)
    base = extract_contacts_from_message(text)
    for p in base.get("phones") or []:
        n = normalize_phone_display(p)
        if is_plausible_international_phone(n) and n not in seen:
            seen.add(n)
            out.append(n)
    return out


def _normalize_addr_key(addr: str) -> str:
    s = unicodedata.normalize("NFKD", addr.strip().lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[\s,.;]+", " ", s).strip()
    return s


def is_address_detailed(addr: Optional[str]) -> bool:
    """Cần địa chỉ đủ chi tiết — không chỉ tên tỉnh/thành."""
    if not addr or not str(addr).strip():
        return False
    s = str(addr).strip()
    key = _normalize_addr_key(s)
    if key in _VAGUE_ADDRESS_ONLY:
        return False
    if len(s) < 12:
        # Cho phép ngắn hơn nếu có số nhà / đường (có chữ số)
        return bool(re.search(r"\d", s) and len(s) >= 8)
    return True


def is_name_ok(name: Optional[str]) -> bool:
    if not name or not str(name).strip():
        return False
    s = str(name).strip()
    return len(s) >= 2


def _extract_name_heuristic(text: str) -> Optional[str]:
    t = text.strip()
    for rx in _NAME_HEURISTIC_RES:
        m = rx.search(t)
        if m:
            name = m.group(1).strip().strip(".,;")
            if 2 <= len(name) <= 200:
                return name
    return None


@dataclass
class DraftContact:
    name: Optional[str]
    phone: Optional[str]
    address: Optional[str]
    email: Optional[str]

    def as_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "phone": self.phone,
            "address": self.address,
            "email": self.email,
        }


def _get_extra(conv: Conversation) -> Dict[str, Any]:
    raw = getattr(conv, "extra_data", None)
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return dict(raw)
    return {}


def _set_contact_state(conv: Conversation, state: Optional[Dict[str, Any]]) -> None:
    ed = _get_extra(conv)
    if state is None:
        ed.pop(CONTACT_CONFIRM_KEY, None)
    else:
        ed[CONTACT_CONFIRM_KEY] = state
    conv.extra_data = ed
    # ensure persistence
    from sqlalchemy.orm.attributes import flag_modified

    flag_modified(conv, "extra_data")


def _get_state(conv: Conversation) -> Optional[Dict[str, Any]]:
    ed = _get_extra(conv)
    s = ed.get(CONTACT_CONFIRM_KEY)
    return s if isinstance(s, dict) else None


async def _extract_draft_fields(
    db: AsyncSession,
    organization_id: uuid.UUID,
    text_blob: str,
    conversation_context: Optional[str],
) -> DraftContact:
    phones = extract_international_phones(text_blob)
    emails = extract_contacts_from_message(text_blob).get("emails") or []
    llm: Dict[str, Any] = {"name": None, "phone": None, "email": None, "address": None}
    try:
        from app.services.api_key_service import ApiKeyService
        from app.services.llm_router import llm_router

        keys = await ApiKeyService.get_chat_keys_by_priority(
            db=db, organization_id=organization_id, decrypt=True
        )
        if keys:
            k = keys[0]
            llm = await extract_contacts_with_llm(
                message=text_blob,
                llm_router=llm_router,
                api_key=k.key_plain,
                model=k.model_name or "gpt-4o-mini",
                provider=k.provider,
                base_url=k.base_url,
                conversation_context=conversation_context,
            )
    except Exception:
        pass
    phone = None
    if phones:
        phone = phones[-1]
    elif llm.get("phone"):
        p = normalize_phone_display(str(llm["phone"]))
        if is_plausible_international_phone(p):
            phone = p
    return DraftContact(
        name=llm.get("name"),
        phone=phone,
        address=llm.get("address"),
        email=(emails[-1] if emails else llm.get("email")),
    )


def _merge_draft(prev: Optional[Dict[str, Any]], new: DraftContact) -> Dict[str, Any]:
    d = dict(prev or {})
    for k in ("name", "phone", "address", "email"):
        v = getattr(new, k)
        if v and str(v).strip():
            d[k] = str(v).strip()
    return d


def _draft_complete(d: Dict[str, Any], allow_missing_name: bool = False) -> bool:
    p = d.get("phone")
    a = d.get("address")
    n = (d.get("name") or "").strip()
    return bool(
        p
        and is_plausible_international_phone(str(p))
        and (allow_missing_name or is_name_ok(n))
        and is_address_detailed(str(a) if a else None)
    )


def _missing_field_reply(lang: str, draft: Dict[str, Any], allow_missing_name: bool = False) -> str:
    if not allow_missing_name and not is_name_ok((draft.get("name") or "").strip()):
        return _text(lang, "need_name")
    if not is_address_detailed(draft.get("address")):
        return _text(lang, "need_address_detail")
    p = draft.get("phone")
    if not p or not is_plausible_international_phone(str(p)):
        return _text(lang, "need_phone")
    return _text(lang, "need_info")


def _labels_en() -> Dict[str, str]:
    return {
        "need_info": (
            "Please send your **full name**, **phone number** (any country), and a **detailed address** "
            "(street number, street, district/city — not only the province name) in one or more messages."
        ),
        "need_name": "Please send your **full name** (first and last name).",
        "need_address_detail": (
            "Your address is still too general. Please send a **detailed address**: "
            "building/street number, street, ward/district, city (not only the city name)."
        ),
        "need_phone": "Please send a valid **phone number** (any country format).",
        "confirm": (
            "Please confirm your details:\n"
            "- Name: {name}\n"
            "- Phone: {phone}\n"
            "- Address: {address}\n\n"
            "Reply **Yes** if correct, or **No** to change. You can also send a corrected name or address in a new message — I will show this summary again."
        ),
        "saved": "Thank you. Your contact details have been saved.",
        "cancelled": "Understood. Send your details when you're ready.",
        "clarify": (
            "Reply **Yes** to confirm the summary above, **No** to start over, "
            "or send your **name / phone / detailed address** to update."
        ),
    }


def _labels_vi() -> Dict[str, str]:
    return {
        "need_info": (
            "Để shop liên hệ, anh/chị vui lòng gửi **họ và tên đầy đủ**, **số điện thoại** (mọi quốc gia), "
            "và **địa chỉ chi tiết** (số nhà, đường, phường/quận, TP — không chỉ ghi một mình tên tỉnh/thành)."
        ),
        "need_name": "Shop cần **họ và tên đầy đủ** của anh/chị. Anh/chị vui lòng gửi lại giúp em ạ.",
        "need_address_detail": (
            "Địa chỉ hiện tại **chưa đủ chi tiết** để giao hàng / liên hệ. "
            "Anh/chị vui lòng gửi **số nhà, đường, phường/xã, quận/huyện, thành phố** (không chỉ ví dụ “Hà Nội” hoặc tên một thành phố)."
        ),
        "need_phone": "Anh/chị vui lòng gửi **số điện thoại** hợp lệ (mọi nước) ạ.",
        "confirm": (
            "Em xin xác nhận lại thông tin:\n"
            "- Họ tên: {name}\n"
            "- Điện thoại: {phone}\n"
            "- Địa chỉ: {address}\n\n"
            "Anh/chị **gõ Đúng** hoặc **OK** nếu chính xác; **Sai** hoặc **Không** để nhập lại. "
            "Nếu thiếu hoặc sai phần nào, anh/chị có thể **gửi bổ sung tên / SĐT / địa chỉ** — em sẽ cập nhật và hỏi lại."
        ),
        "saved": "Dạ em đã lưu thông tin liên hệ của anh/chị. Cảm ơn anh/chị ạ.",
        "cancelled": "Dạ vậy khi nào anh/chị sẵn sàng, vui lòng gửi lại họ tên, số điện thoại và địa chỉ chi tiết ạ.",
        "clarify": (
            "Anh/chị trả lời **Đúng** để xác nhận bản trên, **Sai** để nhập lại, "
            "hoặc gửi **tên / SĐT / địa chỉ chi tiết** để em cập nhật ạ."
        ),
    }


def _text(lang: str, key: str, **fmt) -> str:
    L = _labels_en() if lang.startswith("en") else _labels_vi()
    return L[key].format(**fmt)


async def upsert_user_confirmed_contact(
    db: AsyncSession,
    organization_id: uuid.UUID,
    conversation_id: uuid.UUID,
    draft: Dict[str, Any],
    *,
    source: str = SOURCE_USER_CONFIRMED,
) -> None:
    q = await db.execute(
        select(Contact).where(
            Contact.organization_id == organization_id,
            Contact.conversation_id == conversation_id,
            Contact.source == source,
        )
    )
    row = q.scalars().first()
    name = (draft.get("name") or "").strip() or None
    phone = normalize_phone_display(str(draft.get("phone") or ""))
    address = (draft.get("address") or "").strip() or None
    email = (draft.get("email") or "").strip() or None
    if row:
        row.name = name or row.name
        row.phone = phone or row.phone
        row.address = address or row.address
        row.email = email or row.email
        row.is_verified = True
        row.source = source
        row.verified_by = None
        db.add(row)
    else:
        c = Contact(
            organization_id=organization_id,
            conversation_id=conversation_id,
            name=name,
            phone=phone,
            address=address,
            email=email,
            source=source,
            is_verified=True,
            verified_by=None,
        )
        db.add(c)


async def handle_contact_confirmation_message(
    db: AsyncSession,
    organization_id: uuid.UUID,
    conversation: Conversation,
    message_content: str,
    history: List[Any],
    detected_language: Optional[str],
    intent_hint: Optional[str] = None,
) -> Optional[str]:
    """
    Return assistant reply when this turn is handled by contact confirmation; else None.
    Mutates conversation.extra_data; caller commits.
    """
    lang = (detected_language or "vi").lower()
    conv = conversation
    state = _get_state(conv)

    # ── Intent-based gate: if LLM already classified the message as something
    # other than contact-related, release control immediately. ──
    _CONTACT_INTENTS = {"place_order", "phone_support", None}

    if state and state.get("phase") == "awaiting_confirm":
        draft_prev = dict(state.get("draft") or {})
        allow_missing_name = bool(state.get("allow_missing_name", False))
        stripped = message_content.strip()

        # If intent pipeline says user wants something else → release
        if intent_hint not in _CONTACT_INTENTS:
            _set_contact_state(conv, None)
            db.add(conv)
            return None

        ctx = build_conversation_context_for_extraction(history)
        blob = f"{message_content}\n[Bản nháp hiện tại: {draft_prev}]"
        new_draft = await _extract_draft_fields(db, organization_id, blob, ctx)
        merged = _merge_draft(draft_prev, new_draft)
        hn = _extract_name_heuristic(message_content)
        if hn:
            if not merged.get("name") or len(str(merged.get("name", "")).strip()) < len(hn):
                merged["name"] = hn

        # Ưu tiên: khách gửi thêm tên / SĐT / địa chỉ (không chỉ Đúng/Sai)
        if _is_name_refusal_message(stripped):
            allow_missing_name = True

        if not _YES_RE.search(stripped) and not _NO_RE.search(stripped):
            if _draft_complete(merged, allow_missing_name=allow_missing_name):
                _set_contact_state(
                    conv,
                    {
                        "phase": "awaiting_confirm",
                        "intent": state.get("intent"),
                        "draft": merged,
                        "allow_missing_name": allow_missing_name,
                    },
                )
                db.add(conv)
                return _text(
                    lang,
                    "confirm",
                    name=merged.get("name") or ("Không cung cấp tên" if allow_missing_name and not lang.startswith("en") else "Not provided"),
                    phone=merged.get("phone", "—"),
                    address=merged.get("address", "—"),
                )
            _set_contact_state(
                conv,
                {
                    "phase": "collecting",
                    "intent": state.get("intent"),
                    "draft": merged,
                    "allow_missing_name": allow_missing_name,
                },
            )
            db.add(conv)
            return _missing_field_reply(lang, merged, allow_missing_name=allow_missing_name)

        if _YES_RE.search(stripped):
            if not _draft_complete(merged, allow_missing_name=allow_missing_name):
                _set_contact_state(
                    conv,
                    {
                        "phase": "collecting",
                        "intent": state.get("intent"),
                        "draft": merged,
                        "allow_missing_name": allow_missing_name,
                    },
                )
                db.add(conv)
                return _missing_field_reply(lang, merged, allow_missing_name=allow_missing_name)
            await upsert_user_confirmed_contact(db, organization_id, conv.id, merged)
            _set_contact_state(conv, None)
            db.add(conv)
            return _text(lang, "saved")
        if _NO_RE.search(stripped):
            _set_contact_state(
                conv,
                {
                    "phase": "collecting",
                    "intent": state.get("intent"),
                    "draft": {},
                    "allow_missing_name": allow_missing_name,
                },
            )
            db.add(conv)
            return _text(lang, "cancelled")
        db.add(conv)
        return _text(lang, "clarify")

    if state and state.get("phase") == "collecting":
        allow_missing_name = bool(state.get("allow_missing_name", False))
        stripped = message_content.strip()

        # If intent pipeline says user wants something else → release
        if intent_hint not in _CONTACT_INTENTS:
            _set_contact_state(conv, None)
            db.add(conv)
            return None

        ctx = build_conversation_context_for_extraction(history)
        blob = "\n".join(
            m.content
            for m in history[-12:]
            if getattr(m, "sender", None) == MessageSender.CUSTOMER
        )
        blob = f"{blob}\n{message_content}".strip()
        new_draft = await _extract_draft_fields(db, organization_id, blob, ctx)
        draft = _merge_draft(state.get("draft"), new_draft)
        hn = _extract_name_heuristic(message_content)
        if hn and (not draft.get("name") or len(str(draft.get("name", "")).strip()) < len(hn)):
            draft["name"] = hn
        if _is_name_refusal_message(message_content):
            allow_missing_name = True

        if _draft_complete(draft, allow_missing_name=allow_missing_name):
            _set_contact_state(
                conv,
                {
                    "phase": "awaiting_confirm",
                    "intent": state.get("intent"),
                    "draft": draft,
                    "allow_missing_name": allow_missing_name,
                },
            )
            db.add(conv)
            return _text(
                lang,
                "confirm",
                name=draft.get("name") or ("Không cung cấp tên" if allow_missing_name and not lang.startswith("en") else "Not provided"),
                phone=draft.get("phone", "—"),
                address=draft.get("address", "—"),
            )
        _set_contact_state(
            conv,
            {
                "phase": "collecting",
                "intent": state.get("intent"),
                "draft": draft,
                "allow_missing_name": allow_missing_name,
            },
        )
        db.add(conv)
        return _missing_field_reply(lang, draft, allow_missing_name=allow_missing_name)

    ctx = build_conversation_context_for_extraction(history)
    # Unified policy gate from intent pipeline (for new conversation state only).
    if not state and intent_hint in {"greeting", "promotion_query", "complaint"}:
        return None

    trig, ai_draft = await detect_contact_trigger_with_ai(
        db=db,
        organization_id=organization_id,
        message_content=message_content,
        conversation_context=ctx,
    )
    if not trig:
        return None

    blob = "\n".join(
        m.content
        for m in history[-12:]
        if getattr(m, "sender", None) == MessageSender.CUSTOMER
    )
    blob = f"{blob}\n{message_content}".strip()
    draft = _merge_draft({}, ai_draft)
    if trig and not _draft_complete(draft):
        enriched = await _extract_draft_fields(db, organization_id, blob, ctx)
        draft = _merge_draft(draft, enriched)
    hn = _extract_name_heuristic(message_content)
    if hn and (not draft.get("name") or len(str(draft.get("name", "")).strip()) < len(hn)):
        draft["name"] = hn

    allow_missing_name = _is_name_refusal_message(message_content)
    if _draft_complete(draft, allow_missing_name=allow_missing_name):
        _set_contact_state(
            conv,
            {
                "phase": "awaiting_confirm",
                "intent": trig,
                "draft": draft,
                "allow_missing_name": allow_missing_name,
            },
        )
        db.add(conv)
        return _text(
            lang,
            "confirm",
            name=draft.get("name") or ("Không cung cấp tên" if allow_missing_name and not lang.startswith("en") else "Not provided"),
            phone=draft.get("phone", "—"),
            address=draft.get("address", "—"),
        )

    _set_contact_state(
        conv,
        {
            "phase": "collecting",
            "intent": trig,
            "draft": draft,
            "allow_missing_name": allow_missing_name,
        },
    )
    db.add(conv)
    return _missing_field_reply(lang, draft, allow_missing_name=allow_missing_name)

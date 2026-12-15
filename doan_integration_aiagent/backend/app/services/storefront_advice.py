"""Storefront scope checks and catalog-backed VND recommendations."""
import re
import unicodedata
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.product import Product
from app.models.product_category import ProductCategory


def folded(text):
    value = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(ch for ch in value if not unicodedata.combining(ch))


SCOPE_REPLY = "Mình hỗ trợ tư vấn sản phẩm, đặt hàng và các chính sách của cửa hàng. Bạn cần mình hỗ trợ mục nào?"
UNRECOGNIZED_REPLY = "Mình chưa hiểu tin nhắn này. Bạn có thể nhập lại câu hỏi về sản phẩm hoặc đơn hàng không?"
PRIVATE_REPLY = "Mình có thể giúp bạn xem giá bán hiện tại và các ưu đãi đang áp dụng. Bạn đang quan tâm sản phẩm nào?"
GREETING_REPLY = "Chào bạn! Bạn đang tìm sản phẩm nào, hoặc có khoảng giá dự kiến để mình gợi ý vài lựa chọn phù hợp không?"
_PRIVATE_COMMERCE = re.compile(
    r"\b(?:gia (?:nhap(?: hang)?|von|mua vao)|chi phi nhap|ty le gia von|"
    r"(?:tong )?doanh thu|loi nhuan|cost price|purchase cost|gross margin|revenue|profit)\b"
)
_QUICK_OFF_TOPIC = re.compile(
    r"(?:ban (?:da )?)?(?:an com(?: chua| khong)?|nau com|ke chuyen ma|"
    r"du bao thoi tiet|hat mot bai|may gio roi)"
)
_LONG_CONSONANT_RUN = re.compile(r"[bcdfghjklmnpqrstvwxz]{6,}")


def storefront_quick_reply(message, *, follows_store_question=False):
    text = " ".join(folded(message).split()).strip(" .!?,…")
    if _PRIVATE_COMMERCE.search(text):
        return PRIVATE_REPLY, "storefront_private"
    if re.fullmatch(r"(?:alo|xin chao|chao(?: shop| ban| ad)?|hello|hi|hey)", text):
        return GREETING_REPLY, "storefront_greeting"
    if (_QUICK_OFF_TOPIC.fullmatch(text) or re.fullmatch(r"(?:asdf(?:gh)?|qwerty(?:uiop)?)", text)
        or (not follows_store_question and re.fullmatch(r"([a-z])\1{4,}", text))):
        return SCOPE_REPLY, "storefront_scope_fast"
    # Only classify single letter-only tokens. Preserve numbers, SKU punctuation,
    # short replies, and messages with several words for the normal chat flow.
    if re.fullmatch(r"[a-z]{7,}", text) and _LONG_CONSONANT_RUN.search(text):
        return UNRECOGNIZED_REPLY, "storefront_unrecognized"
    return None


def public_commerce_context(value):
    """Drop fields and text that identify internal commercial data."""
    if isinstance(value, dict):
        return {
            key: public_commerce_context(item)
            for key, item in value.items()
            if not _PRIVATE_COMMERCE.search(folded(str(key)).replace("_", " "))
            and str(key).casefold() not in {"cogs", "cost", "unit_cost", "supplier_cost", "margin"}
        }
    if isinstance(value, list):
        return [public_commerce_context(item) for item in value]
    if isinstance(value, str):
        return "\n".join(line for line in value.split("\n") if not _PRIVATE_COMMERCE.search(folded(line)))
    return value
_UNRELATED = re.compile(
    r"\b(?:thap (?:ha ?noi|hanoi)|tower of hanoi|giai (?:bai (?:toan|tap)|phuong trinh|tro choi)|"
    r"viet (?:mot )?(?:bai tho|bai van|doan code|chuong trinh python)|"
    r"write (?:a poem|an essay)|solve (?:the puzzle|this equation))\b"
)
_SHOP = re.compile(
    r"\b(?:mua|ban hang|cua hang|san pham|dien thoai|laptop|may tinh|bao hanh|"
    r"doi tra|giao hang|don hang|thanh toan|khuyen mai|van chuyen|doi hang|"
    r"tra gop|ton kho|nhan vien|tu van|gia bao nhieu|mo cua|dia chi|"
    r"product|order|refund|delivery|warranty|phone|shop|price|shipping)\b"
)


def scope_clauses(message):
    clauses = re.split(r"(?:[;!?\n]+|\s+(?:và|rồi|and|sau đó)\s+)", message, flags=re.I)
    if not any(_UNRELATED.search(folded(c)) for c in clauses):
        return message
    return " ".join(c.strip() for c in clauses if _SHOP.search(folded(c)) and not _UNRELATED.search(folded(c)))


async def has_shop_context(db, org_id, message, history):
    text = folded(message)
    if _SHOP.search(text) or re.search(r"\b(cod|ship|hotline|lien he|khieu nai|thanh vien|dang nhap|dia diem|sua chua|pin|camera|kich co|size)\b", text):
        return True
    if re.fullmatch(r"(xin chao|chao(?: shop| ban)?|hello|hi|cam on(?: ban)?|thanks|tam biet|ok)[.!? ]*", text):
        return True
    if history and re.match(r"^(con mau|mau (nay|do|nao)|loai (nay|do)|re hon|dat hon|cai (nay|do)|so sanh|dung roi|dong y)\b", text):
        return True
    fields = (await db.execute(select(Product.name, Product.brand, ProductCategory.name)
        .outerjoin(ProductCategory, Product.category_id == ProductCategory.id)
        .where(Product.organization_id == org_id, Product.is_active.is_(True),
               Product.deleted_at.is_(None), Product.source_removed_at.is_(None)))).all()
    words = " " + re.sub(r"[^\w ]", " ", text) + " "
    return any(f" {folded(value)} " in words
               for row in fields for value in row if value)


_AMOUNT = r"(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*(trieu|tr|nghin|ngan|k|vnd|dong|đ)?"
_RANGE = re.compile(r"\b(?:tu\s+)?" + _AMOUNT + r"\s*(?:den|toi|[-–—])\s*" + _AMOUNT + r"\b")
_LIMIT = re.compile(r"\b(duoi|tren|toi da|toi thieu|khong qua)\s+" + _AMOUNT + r"\b")
_SCALE = {"trieu": 1000000, "tr": 1000000, "nghin": 1000, "ngan": 1000, "k": 1000}


def amount(number, unit):
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", number):
        number = re.sub(r"[.,]", "", number)
    return Decimal(number.replace(",", ".")) * _SCALE.get(unit, 1)


def budget(text):
    text = folded(text)
    match = _RANGE.search(text)
    if match:
        a, u, b, v = match.groups()
        if u or v or min(amount(a, None), amount(b, None)) >= 1000:
            return amount(a, u or v), amount(b, v or u), False
    match = _LIMIT.search(text)
    if match:
        op, value, unit = match.groups()
        price = amount(value, unit)
        if unit or price >= 1000:
            return (price, None, op == "tren") if op in ("tren", "toi thieu") else (None, price, op == "duoi")
    return None


def available(stock):
    value = folded(str(stock)).strip()
    try:
        return Decimal(value) > 0
    except InvalidOperation:
        return value in ("in stock", "available", "con hang", "true")


async def catalog_reply(db, org_id, message):
    limits = budget(message)
    text = folded(message)
    hz = re.search(r"\b(\d{2,3})\s*hz\b", text)
    size = re.search(r"\b(?:size|kich co)\s+(xxs|xs|s|m|l|xl|xxl|xxxl|[2-6]xl|\d{2})\b", text)
    linen = bool(re.search(r"\blinen\b", text))
    if not (limits or hz or size or linen):
        return None
    if re.search(r"\b(don hang|thanh toan|order|phi ship|phi giao hang|tra gop)\b", text):
        return None
    categories = (await db.execute(select(ProductCategory.id, ProductCategory.name).where(
        ProductCategory.organization_id == org_id
    ))).all()
    matched = [key for key, name in categories if re.search(r"\b" + re.escape(folded(name)) + r"\b", text)]
    query = select(Product).where(Product.organization_id == org_id, Product.is_active.is_(True),
                                  Product.deleted_at.is_(None), Product.source_removed_at.is_(None))
    if matched:
        query = query.where(Product.category_id.in_(matched))
    products = (await db.scalars(query.options(selectinload(Product.variants)))).all()
    brands = {p.brand for p in products if p.brand and folded(p.brand) in text}
    named = {p.id for p in products if folded(p.name) in text}
    families = {folded(p.name).split()[0] for p in products if p.name.strip()}
    requested_families = {word for word in families if len(word) >= 3 and re.search(r"\b" + re.escape(word) + r"\b", text)}
    if not (hz or size or linen or matched or brands or named or requested_families or re.search(r"\b(san pham|mat hang|mau nao)\b", text)):
        return None
    low, high, strict = limits or (None, None, False)
    offers = []
    gaming = bool(re.search(r"\b(choi game|gaming)\b", text))
    for p in products:
        if (brands and p.brand not in brands) or (named and p.id not in named):
            continue
        if requested_families and folded(p.name).split()[0] not in requested_families:
            continue
        extra = p.extra_data or {}
        specs = extra.get("specs")
        specs = specs if isinstance(specs, dict) else {}
        if hz and not re.search(r"\b" + hz[1] + r"\s*hz\b", folded(str(specs.get("Tần số quét", "")))):
            continue
        if linen and "linen" not in folded(str(specs.get("Chất liệu", "")) + " " + (p.description or "") + " " + p.name):
            continue
        options = [(v.price, v.stock, v.attributes or {}, v.sku or "") for v in p.variants]
        if not options:
            attributes = extra.get("variant_attributes")
            options = [(p.base_price, extra.get("stock"), attributes if isinstance(attributes, dict) else {},
                        extra.get("variant", ""))]
        prices = []
        for price, stock, attributes, fallback_label in options:
            if size and folded(str(attributes.get("Size") or specs.get("Size", ""))) != size[1]:
                continue
            variant = ", ".join(str(x) for x in attributes.values()) or fallback_label
            if price is None or not available(stock):
                continue
            try:
                price = Decimal(str(price))
                if not price.is_finite() or price <= 0:
                    continue
            except InvalidOperation:
                continue
            if low is not None and (price < low or (strict and price == low)):
                continue
            if high is not None and (price > high or (strict and price == high)):
                continue
            prices.append((price, variant or ""))
        if prices:
            price, variant = min(prices)
            gaming_match = gaming and bool(re.search(r"\b(gaming|choi game)\b", folded(p.description or "")))
            offers.append((not gaming_match, price, p.name, variant))
    if not offers:
        return "Mình chưa tìm thấy mẫu còn hàng đáp ứng các điều kiện bạn hỏi."
    lines = ["Một số mẫu còn hàng phù hợp với câu hỏi của bạn:"]
    for unconfirmed_gaming, price, name, variant in sorted(offers)[:8]:
        label = f"{name} ({variant})" if variant else name
        formatted = f"{price:,.0f}".replace(",", ".")
        note = " · mô tả sản phẩm có đề cập chơi game" if gaming and not unconfirmed_gaming else ""
        lines.append(f"- {label} — {formatted} đồng{note}")
    if gaming and all(row[0] for row in offers):
        lines.append("Danh mục hiện chưa đủ thông tin để xếp hạng hiệu năng chơi game của các mẫu này.")
    return "\n".join(lines)

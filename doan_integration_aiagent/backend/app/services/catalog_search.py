"""Tenant-scoped customer catalog search with deterministic replies."""

import logging
import os
import re
import unicodedata
from collections import defaultdict
from decimal import Decimal
from time import perf_counter

from sqlalchemy import select
from sqlalchemy.orm import load_only, selectinload

from app.models.product import Product, ProductVariant
from app.models.product_template import CatalogProductAttributes, CatalogProductTemplate
from app.services.catalog_product_templates import MOBILE_CATEGORIES, SOURCE_FIELDS
from app.services.catalog_vector_index import rank_vectors
from app.services.grouped_mapping_engine import GroupedMappingEngine

log = logging.getLogger(__name__)

ALIASES = {
    "RAM": ("bo nho ram", "ram"),
    "Dung lượng": ("bo nho trong", "dung luong"),
    "Dung lượng pin": ("dung luong pin", "dung luong", "mah"),
    "Công suất đầu ra": ("cong suat dau ra", "cong suat", "dau ra"),
    "Thời lượng nghe": ("thoi luong nghe", "nghe duoc bao lau", "nghe bao lau"),
    "Size": ("size", "kich co"),
    "Chip": ("chip", "vi xu ly"),
}
UNITS = {"RAM": "gb", "Dung lượng": "gb", "Dung lượng pin": "mah",
         "Công suất đầu ra": "w", "Thời lượng nghe": "gio", "Tần số quét": "hz"}
CATEGORIES = {"Điện thoại": ("dien thoai", "may choi game"), "Tai nghe": ("tai nghe",),
              "Sạc dự phòng": ("sac du phong", "pin du phong")}
USES = {
    "choi game": ("Điện thoại", "Chip", "RAM", "Tần số quét"),
    "chup anh": ("Điện thoại", "Camera", "Pin"),
    "di lam": ("Tai nghe", "Kiểu đeo", "Chống ồn", "Thời lượng nghe"),
    "chong on": ("Tai nghe", "Chống ồn", "Thời lượng nghe"),
}
LIMIT = r"(duoi|toi da|khong qua|tu|it nhat|tren|<=|>=|<|>)\s*(\d+(?:[.,]\d+)*)\s*(trieu|tr\b|k\b|dong|vnd|₫|gb|mah|w\b|gio|hz)"
QUESTION = r"\b(?:bao nhieu|bao lau|the nao|la gi|co|thong so|thong tin|giup)\b|\?"
RECOMMEND = r"\b(?:goi y|tu van|nen mua|phu hop|loai nao|may nao|tai nghe nao|sac du phong nao)\b"
PRIVATE = r"(?:\b(?:dia chi|giao hang|so dien thoai|nguoi nhan|duong|phuong|xa|tinh|quan|huyen|ngo|hem|toa nha)\b|\b0\d{8,10}\b|@)"


def enabled(org):
    tenants = os.getenv("CATALOG_SEARCH_TENANTS", "mach-mobile-demo").split(",")
    override = (org.settings or {}).get("catalog_search")
    return override if isinstance(override, bool) else org.slug in {tenant.strip() for tenant in tenants}


def normalize(value):
    raw = unicodedata.normalize("NFD", str(value or "").lower().replace("đ", "d"))
    return "".join(c for c in raw if not unicodedata.combining(c))


def key(value):
    return " ".join(re.findall(r"[a-z0-9]+", normalize(value)))


def contains(sentence, phrase):
    return bool(phrase) and f" {phrase} " in f" {sentence} "


def number(value):
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", value):
        value = re.sub(r"[.,]", "", value)
    return Decimal(value.replace(",", "."))


def spec_number(value, unit):
    value = normalize(value)
    if re.search(r"\d\s*[-–—]\s*\d", value):
        return None
    numbers = re.findall(r"(\d+(?:[.,]\d+)*)\s*" + unit + r"\b", value)
    # Multi-mode or multi-port measurements require a more specific question.
    return number(numbers[0]) if len(numbers) == 1 else None


def meets(value, op, bound):
    if value is None:
        return False
    if op in ("duoi", "<"):
        return value < bound
    if op in ("tren", ">"):
        return value > bound
    return value <= bound if op in ("toi da", "khong qua", "<=") else value >= bound


def visible_fields(org, product, metadata, templates, engine):
    raw = product.extra_data or {}
    mapped = engine.run(raw) if engine and raw else None
    specs = mapped.detail.get("specs") if mapped else raw.get("specs")
    specs = specs if isinstance(specs, dict) else {}
    category = product.category.name if product.category else raw.get("category")
    allowed = SOURCE_FIELDS.get(org.slug, tuple(specs))
    if org.slug == "mach-mobile-demo":
        allowed = MOBILE_CATEGORIES.get(category, allowed)
    fields = {label: (label, specs.get(label), UNITS.get(label)) for label in allowed}
    template = templates.get(metadata.get("template"))
    if template and not template.get("archived"):
        for field in template["fields"]:
            label, source = field["label"], field.get("source")
            if source in fields:
                fields[label] = fields[source]
            elif not source and field.get("public") is True:
                value = (metadata.get("values") or {}).get(field["id"])
                unit = normalize(field.get("unit"))
                if value and unit and field.get("kind") == "number":
                    value = f"{value} {field['unit']}"
                fields[label] = (label, value, unit if unit in UNITS.values() else None)
    return category, fields


def matched_fields(query, fields):
    # A longer alias (e.g. 'dung luong pin') owns its span.
    matches = {}
    for label, field in fields.items():
        for alias in (key(label), *ALIASES.get(field[0], ())):
            if alias and contains(query, alias):
                matches[alias] = field
    return list(dict.fromkeys(
        (field[0], str(field[1]) if field[1] not in (None, "") else None, field[2])
        for alias, field in matches.items()
        if not any(alias != other and contains(other, alias) for other in matches)
    ))


def constraints(raw):
    found = []
    previous_end = 0
    for match in re.finditer(LIMIT, raw):
        op, value, unit = match.groups()
        context = key(raw[previous_end:match.start()])
        found.append((op, number(value), unit, context))
        previous_end = match.end()
    return found


async def load_visible_fields(db, org, products):
    matches = (await db.scalars(select(CatalogProductAttributes).where(
        CatalogProductAttributes.organization_id == org.id,
        CatalogProductAttributes.external_id.in_([p.external_id for p in products]),
    ).execution_options(populate_existing=True))).all()
    metadata = {entry.external_id: entry.data for entry in matches}
    templates = {str(entry.id): entry.definition for entry in (await db.scalars(
        select(CatalogProductTemplate).where(CatalogProductTemplate.organization_id == org.id)
        .execution_options(populate_existing=True)
    )).all()} if matches else {}
    mappings = (org.product_sync_config or {}).get("mappings")
    engine = GroupedMappingEngine(mappings) if mappings else None
    return {p.id: visible_fields(org, p, metadata.get(p.external_id, {}), templates, engine)
            for p in products}


async def search_catalog(db, org, message, reference=None, *, limit=3):
    """Return a reply and the matching public IDs, or defer to the normal chat."""
    raw = normalize(message)
    query = key(message)
    if not enabled(org) or len(message) > 300 or re.search(PRIVATE, raw):
        return None
    limits = constraints(raw)
    category = next((name for name, aliases in CATEGORIES.items()
                     if any(contains(query, alias) for alias in aliases)), None)
    intent = next((use for use in USES if contains(query, use)), None)
    recommendation = bool(re.search(RECOMMEND, raw) or limits or (category and intent))
    if not recommendation and not re.search(QUESTION, raw):
        return None

    started = perf_counter()
    active = select(Product).where(
        Product.organization_id == org.id, Product.is_active.is_(True),
        Product.source_removed_at.is_(None), Product.deleted_at.is_(None),
    )
    # Identify likely products without loading descriptions, embeddings or spec payloads.
    products = (await db.scalars(active.options(
        load_only(Product.id, Product.name, Product.external_id),
        selectinload(Product.variants).load_only(ProductVariant.sku),
    ))).all()
    if not products:
        return None
    named = []
    for p in products:
        name = key(p.name)
        if org.slug == "mach-mobile-demo":
            name = re.sub(r" (?:4g|5g)$", "", name)
            if contains(query, "iphone " + name.removeprefix("iphone ") + " pro") and " pro" not in name:
                continue
        if contains(query, name):
            named.append((p, name))
    exact = {p.id for p in products if contains(query, key(p.external_id)) or
             any(contains(query, key(v.sku)) for v in p.variants)}
    if exact:
        products = [p for p in products if p.id in exact]
    elif named:
        products = [p for p, name in named if not any(
            name != other and contains(other, name) for _, other in named)]
    elif reference and re.search(r"\b(?:may do|cai do|mau do|san pham do)\b", query):
        products = [p for p in products if p.external_id == reference]
        exact = {p.id for p in products}

    products = (await db.scalars(active.where(Product.id.in_([p.id for p in products])).options(
        load_only(Product.id, Product.name, Product.external_id, Product.brand, Product.description,
                  Product.extra_data, Product.base_price, Product.category_id),
        selectinload(Product.category),
        selectinload(Product.variants).load_only(ProductVariant.sku, ProductVariant.stock,
                                                ProductVariant.price, ProductVariant.attributes),
    ))).all()
    if named and not exact and not limits:
        qualified = [p for p in products if contains(query, key((p.extra_data or {}).get("variant")))]
        if qualified:
            products = qualified

    fields = await load_visible_fields(db, org, products)

    def result(content, items, method):
        log.info("catalog_search tenant=%s method=%s elapsed_ms=%.1f", org.id, method,
                 (perf_counter() - started) * 1000)
        return {"content": content, "product_ids": [p.external_id for p in items], "method": method}

    if (named or exact) and not limits:
        answers = []
        for p in products:
            answers_for_product = matched_fields(query, fields[p.id][1])
            variants = [v for v in p.variants if contains(query, key(v.sku))] or p.variants
            for variant in variants or [None]:
                attributes = {key(label): value for label, value in (variant.attributes or {}).items()} if variant else {}
                values = [(label, attributes.get(key(label), value), unit)
                          for label, value, unit in answers_for_product]
                answers.append((p, variant.sku if variant else p.external_id, values))
        if any(values for _, _, values in answers):
            def describe(values):
                return "; ".join(f"{label}: {value or 'cửa hàng chưa có thông tin'}" for label, value, _ in values)
            if all(values == answers[0][2] for _, _, values in answers):
                return result(f"{products[0].name} — {describe(answers[0][2])}.", products, "catalog_exact")
            lines = [f"• {p.name} ({sku}) — {describe(values) or 'cửa hàng chưa có thông tin'}"
                     for p, sku, values in answers[:8]]
            return result("\n".join(lines), products[:8], "catalog_exact")
    if not recommendation:
        if re.search(r"\b(?:iphone|galaxy|pixel)\s+[a-z]*\d+[a-z]*\b", query) and not (named or exact):
            return result("Mình chưa tìm thấy đúng mẫu đó. Bạn gửi giúp mình tên đầy đủ hoặc mã sản phẩm nhé.", [],
                          "catalog_exact")
        return None

    if intent and not category and org.slug == "mach-mobile-demo":
        category = USES[intent][0]
    if category and org.slug != "mach-mobile-demo" and not any(kind == category for kind, _ in fields.values()):
        category = None
    in_stock = bool(re.search(r"\b(?:con hang|co san|ton kho)\b", query))
    price_units = {"trieu": 1000000, "tr": 1000000, "k": 1000, "vnd": 1, "dong": 1, "₫": 1}

    def qualifying_offer(p):
        kind, available = fields[p.id]
        if category and kind != category:
            return None
        numeric_checks = []
        for op, bound, unit, context in limits:
            if unit in price_units:
                numeric_checks.append((op, bound * price_units[unit], None, None, None))
                continue
            explicit = [f for f in matched_fields(context, available) if f[2] == unit]
            candidates = explicit or list({f[0]: f for f in available.values() if f[2] == unit}.values())
            if len(candidates) != 1:
                return None
            label, value, _ = candidates[0]
            numeric_checks.append((op, bound, unit, label, value))
        for sku, price, stock, values in [
            (v.sku, v.price or p.base_price, v.stock, v.attributes or {}) for v in p.variants
        ] or [(p.external_id, p.base_price, None, {})]:
            if in_stock and (not stock or not str(stock).isdigit() or int(stock) <= 0):
                continue
            price_value = Decimal(str(price)) if (
                price is not None and re.fullmatch(r"\d+(?:\.\d+)?", str(price))
            ) else None
            if all(meets(spec_number(values.get(label, value), unit) if unit else price_value, op, bound)
                   for op, bound, unit, label, value in numeric_checks):
                return sku, price, values
        return None

    offers = {p.id: qualifying_offer(p) for p in products}
    eligible = [p for p in products if offers[p.id] is not None]
    if not eligible:
        return result("Cửa hàng chưa có sản phẩm đáp ứng các điều kiện bạn nêu.", [], "catalog_filter")
    tokens = set(query.split()) - set("co va cua nao cho toi tu van goi y muon voi gia duoi tren".split())
    keyword_scores = [(len(tokens & set(key(" ".join([
        p.name, p.description or "", str(fields[p.id][0] or ""),
        *[f"{label} {value}" for label, value, _ in fields[p.id][1].values() if value],
    ])).split())), p)
                      for p in eligible]
    keyword = [p.id for score, p in sorted(keyword_scores, key=lambda item: (-item[0], item[1].name)) if score]
    # Only pass a controlled product intent to the embedding provider.
    semantic = " ".join(filter(None, [category, intent, *[p.name for p in eligible[:1] if named]]))
    vector = await rank_vectors(db, org, eligible, fields, semantic) if (
        len(eligible) > 1 and semantic and (intent or not limits)
        and (org.settings or {}).get("catalog_hybrid") is not False
    ) else []
    scores = defaultdict(float)
    for ranking in (keyword[:20], vector):
        for rank, product_id in enumerate(ranking, 1):
            scores[product_id] += 1 / (60 + rank)
    best = sorted(eligible, key=lambda p: (-scores[p.id], p.name, p.external_id))[:limit]
    lines = []
    for p in best:
        available = fields[p.id][1]
        requested = matched_fields(query, available)
        if intent:
            requested += [available[label] for label in USES[intent][1:] if label in available]
        sku, offer_price, values = offers[p.id]
        details = "; ".join(dict.fromkeys(
            f"{label}: {values.get(label, value)}" for label, value, _ in requested if values.get(label, value)
        ))
        price = f" — {Decimal(str(offer_price)):,.0f} ₫".replace(",", ".") if (
            offer_price is not None and re.fullmatch(r"\d+(?:\.\d+)?", str(offer_price))
        ) else ""
        lines.append(f"• {p.name} ({sku or p.external_id}){price}" + (f" · {details}" if details else ""))
    return result("Các sản phẩm bạn có thể xem:\n" + "\n".join(lines), best,
                  "catalog_hybrid" if vector else "catalog_lexical")

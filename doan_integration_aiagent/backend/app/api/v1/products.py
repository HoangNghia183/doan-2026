from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from openai import APIStatusError as OpenAIAPIStatusError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text, update
from sqlalchemy.orm import selectinload
from typing import Annotated, List, Optional, Any, Dict
from pydantic import BaseModel, Field, StringConstraints
from uuid import UUID
from datetime import datetime, timezone

from app.db.database import get_db
from app.core.auth import require_auth, require_tenant_admin
from app.core.org_context import get_current_org_id
from app.services.product_sync import ProductSyncService
from app.services.product_lookup_service import search_products_scored
from app.services.demo_shop_write import DEMO_SHOPS, get_shop_organization, shop_connection, shop_request
from app.services.log_service import LogService
from app.services.product_sync_queue import enqueue_product_sync_job
from app.models import Organization, Product, User
from app.services.catalog_product_templates import (
    MOBILE_CATEGORIES, MOBILE_IMAGES, SOURCE_FIELDS, ProductAttributes, TemplateDefinition, get_attributes, list_templates,
    put_template, validate_attributes, write_attributes,
)

router = APIRouter()


class SourceProductWrite(BaseModel):
    version: Annotated[str, StringConstraints(pattern=r"^(new|[0-9a-f]{64})$")]
    request_id: UUID
    product: dict[str, Any] | None = None
    attributes: ProductAttributes | None = None


@router.get("/manage/capabilities")
async def source_product_capabilities(
    db: AsyncSession = Depends(get_db), org_id: UUID = Depends(get_current_org_id),
    user: User = Depends(require_tenant_admin),
):
    org = await db.get(Organization, org_id)
    enabled = bool(org and shop_connection(org.slug))
    reason = None
    if not enabled:
        reason = (
            "Shop cần cấu hình kết nối ghi để tạo, sửa hoặc ngừng bán sản phẩm tại đây."
            if org and org.slug in DEMO_SHOPS
            else "Danh mục của tenant này đang ở chế độ chỉ đọc. Tạo và sửa sản phẩm trong trang quản trị shop."
        )
    return {"enabled": enabled, "reason": reason}


SourceSKU = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9-]{3,40}$")]


@router.get("/manage/templates")
async def catalog_templates(
    db: AsyncSession = Depends(get_db), org_id: UUID = Depends(get_current_org_id),
    user: User = Depends(require_tenant_admin),
):
    org = await get_shop_organization(db, org_id)
    return {"templates": await list_templates(db, org_id), "source_fields": SOURCE_FIELDS.get(org.slug, ()),
            "categories": MOBILE_CATEGORIES if org.slug == "mach-mobile-demo" else {},
            "images": MOBILE_IMAGES if org.slug == "mach-mobile-demo" else {}}


@router.put("/manage/templates")
async def save_catalog_template(
    body: TemplateDefinition, db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id), user: User = Depends(require_tenant_admin),
):
    org = await get_shop_organization(db, org_id)
    saved = await put_template(db, org, body)
    await db.commit()
    return saved


CatalogExternalID = Annotated[str, Query(min_length=1, max_length=255)]


async def lock_catalog_attributes(db, org_id, external_id):
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:record, 0))"),
                     {"record": f"catalog-attributes:{org_id}:{external_id}"})


async def find_catalog_product(db, org_id, external_id):
    found = await db.scalar(select(Product.id).where(
        Product.organization_id == org_id, Product.external_id == external_id,
        Product.deleted_at.is_(None), Product.source_removed_at.is_(None),
    ).limit(1))
    if not found:
        raise HTTPException(404, "Không tìm thấy sản phẩm trong danh mục của tenant.")


@router.get("/manage/attributes")
async def catalog_attributes(
    external_id: CatalogExternalID, db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id), user: User = Depends(require_tenant_admin),
):
    await find_catalog_product(db, org_id, external_id)
    return await get_attributes(db, org_id, external_id)


@router.put("/manage/attributes")
async def save_catalog_attributes(
    external_id: CatalogExternalID, body: ProductAttributes, db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id), user: User = Depends(require_tenant_admin),
):
    await find_catalog_product(db, org_id, external_id)
    await lock_catalog_attributes(db, org_id, external_id)
    current = await validate_attributes(db, org_id, external_id, body)
    saved = await write_attributes(db, org_id, external_id, body, current)
    await db.commit()
    return saved


@router.get("/manage/sku/{sku}")
async def source_product(
    sku: SourceSKU, db: AsyncSession = Depends(get_db), org_id: UUID = Depends(get_current_org_id),
    user: User = Depends(require_tenant_admin),
):
    org = await get_shop_organization(db, org_id)
    product = await shop_request(org.slug, f"/products/{sku}", "GET")
    return {**product, "catalog_attributes": await get_attributes(db, org_id, sku)}


@router.post("/manage/sku/{sku}")
async def write_source_product(
    sku: SourceSKU, data: SourceProductWrite, db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id), user: User = Depends(require_tenant_admin),
):
    org = await get_shop_organization(db, org_id)
    method = "PUT" if data.product is not None else "DELETE"
    attributes = None
    if data.attributes is not None and data.product is not None:
        specs = data.product.get("specs", {})
        if not isinstance(specs, dict) or any(not isinstance(value, str) for value in specs.values()):
            raise HTTPException(422, "Thông số gửi đến shop phải là văn bản.")
        await lock_catalog_attributes(db, org_id, sku)
        attributes = await validate_attributes(db, org_id, sku, data.attributes, specs)
    product = await shop_request(
        org.slug, f"/products/{sku}", method, body=data.product,
        headers={"If-Match": data.version, "Idempotency-Key": str(data.request_id)},
    )
    if attributes is not None:
        attributes = await write_attributes(db, org_id, sku, data.attributes, attributes)
    await LogService(db, org_id).info("product-sync", "Shop đã xác nhận thao tác SKU", {
        "sku": sku, "user_id": str(user.id), "request_id": str(data.request_id), "method": method,
    })
    await db.commit()
    # A deactivated SKU must stop being recommended even if a later pull fails.
    if not product.get("active"):
        await db.execute(update(Product).where(
            Product.organization_id == org_id, Product.external_id == sku,
        ).values(is_active=False))
        await db.commit()
    try:
        job_id = await enqueue_product_sync_job(str(org_id), dry_run=False, triggered_by="manual")
    except Exception:
        return {"product": product, "catalog_attributes": attributes, "sync_required": True}
    return {"product": product, "catalog_attributes": attributes, "sync_required": False, "job_id": job_id}


class ProductResponse(BaseModel):
    """Product response"""
    id: str
    external_id: str
    name: str
    description: str | None
    images: List[str]
    is_active: bool
    synced_at: str | None
    
    class Config:
        from_attributes = True


class ProductSearchRequest(BaseModel):
    """Product search request"""
    query: str
    top_k: int = 5
    similarity_threshold: float = 0.45


class ProductSearchResult(BaseModel):
    """Product search result"""
    id: str
    external_id: str
    name: str
    description: str | None
    images: List[str]
    is_active: bool
    synced_at: str | None
    similarity: float


class SyncStatusResponse(BaseModel):
    """Sync status response"""
    status: str
    created: int
    updated: int
    errors: int
    deactivated: int


ProductName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
ProductImage = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class ProductCreateRequest(BaseModel):
    external_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    name: ProductName
    description: str | None = None
    images: List[ProductImage] = Field(default_factory=list)
    is_active: bool = True


class ProductUpdateRequest(BaseModel):
    """Partial update request for a product (PATCH)"""
    is_active: Optional[bool] = None
    name: ProductName | None = None
    description: Optional[str] = None
    images: List[ProductImage] | None = None


def product_response(product: Product) -> ProductResponse:
    return ProductResponse(
        id=str(product.id), external_id=product.external_id, name=product.name,
        description=product.description, images=product.images or [], is_active=product.is_active,
        synced_at=product.synced_at.isoformat() if product.synced_at else None,
    )


async def get_catalog_product(db: AsyncSession, org_id: UUID, product_id: UUID, *, lock: bool = False) -> Product:
    query = select(Product).where(
        Product.id == product_id, Product.organization_id == org_id,
        Product.source_removed_at.is_(None), Product.deleted_at.is_(None),
    )
    product = await db.scalar(query.with_for_update() if lock else query)
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")
    return product


async def require_local_catalog(db: AsyncSession, org_id: UUID) -> None:
    org = await db.get(Organization, org_id)
    if org and org.slug in DEMO_SHOPS:
        raise HTTPException(409, "Sản phẩm của tenant này được quản lý tại shop. Dùng Quản lý SKU tại shop.")


@router.post("/", response_model=ProductResponse, status_code=201)
async def create_product(
    data: ProductCreateRequest,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
):
    await require_local_catalog(db, org_id)
    # Serialize manual creates for the tenant without changing legacy external IDs.
    organization = await db.scalar(select(Organization.id).where(Organization.id == org_id).with_for_update())
    if organization is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy tenant")
    existing = await db.scalar(select(Product.id).where(
        Product.organization_id == org_id, Product.external_id == data.external_id,
    ).limit(1))
    if existing:
        raise HTTPException(status_code=409, detail="Mã sản phẩm đã được sử dụng trong tenant này")
    product = Product(organization_id=org_id, **data.model_dump(), thumbnail_url=next(iter(data.images), None))
    db.add(product)
    await db.commit()
    return product_response(product)


@router.get("/", response_model=List[ProductResponse])
async def list_products(
    request: Request,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """List products"""
    result = await db.execute(
        select(Product)
        .where(Product.organization_id == org_id, Product.source_removed_at.is_(None), Product.deleted_at.is_(None))
        .order_by(Product.created_at.desc(), Product.id)
        .offset(skip)
        .limit(limit)
    )
    products = result.scalars().all()
    
    return [product_response(product) for product in products]


_EMBEDDING_404_HINT = (
    "API embedding trả về 404. Kiểm tra Cài đặt > API Keys: base URL phải là dạng "
    "https://api.openai.com/v1 (có /v1), model phải là model embedding (ví dụ text-embedding-3-small), "
    "không dùng model chat. Với gateway tương thích OpenAI, đảm bảo endpoint /v1/embeddings tồn tại."
)


@router.post("/search", response_model=List[ProductSearchResult])
async def search_products(
    search_request: ProductSearchRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Search products using RAG engine"""
    try:
        lookup = await search_products_scored(
            db=db,
            organization_id=org_id,
            query=search_request.query,
            top_k=search_request.top_k,
            similarity_threshold=search_request.similarity_threshold,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except OpenAIAPIStatusError as e:
        if e.status_code == 404:
            raise HTTPException(status_code=502, detail=_EMBEDDING_404_HINT)
        raise HTTPException(
            status_code=502,
            detail=f"Lỗi dịch vụ embedding (HTTP {e.status_code}): {getattr(e, 'message', str(e))}",
        )
    except Exception as e:
        msg = str(e)
        if "Error code: 404" in msg or " status code 404" in msg.lower():
            raise HTTPException(status_code=502, detail=_EMBEDDING_404_HINT)
        raise

    return [
        ProductSearchResult(
            id=p["id"],
            external_id=p.get("external_id") or "",
            name=p["name"],
            description=p["description"],
            images=p["images"],
            is_active=bool(p.get("is_active", False)),
            synced_at=p.get("synced_at"),
            similarity=p["score"],
        )
        for p in lookup.get("products", [])
    ]


@router.post("/sync", response_model=SyncStatusResponse)
async def sync_products(
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
):
    """
    Trigger product sync
    
    Refresh the full external catalog on manual sync.
    """
    try:
        stats = await ProductSyncService.sync_organization_products(
            db=db,
            organization_id=org_id,
            use_delta=False,
        )
        
        return SyncStatusResponse(
            status="completed",
            created=stats["created"],
            updated=stats["updated"],
            errors=stats["errors"],
            deactivated=stats["deactivated"],
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sync failed: {str(e)}")


@router.delete("/bulk")
async def bulk_delete_products(
    product_ids: List[str],
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
):
    """Delete multiple products at once"""
    await require_local_catalog(db, org_id)
    errors = []
    ids = set()
    for product_id in product_ids:
        try:
            ids.add(UUID(product_id))
        except ValueError:
            errors.append(f"Mã sản phẩm không hợp lệ: {product_id}")

    result = await db.scalars(update(Product).where(
        Product.id.in_(ids), Product.organization_id == org_id,
        Product.source_removed_at.is_(None), Product.deleted_at.is_(None),
    ).values(is_active=False, deleted_at=datetime.now(timezone.utc)).returning(Product.id))
    removed = set(result)
    errors.extend(f"Không tìm thấy sản phẩm {product_id}" for product_id in ids - removed)
    await db.commit()

    deleted_count = len(removed)
    return {
        "deleted_count": deleted_count,
        "errors": errors,
        "message": f"Đã xóa {deleted_count} sản phẩm"
    }


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: UUID,
    update_data: ProductUpdateRequest,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
):
    """Partial update a product — activate/deactivate, rename, etc."""
    await require_local_catalog(db, org_id)
    product = await get_catalog_product(db, org_id, product_id, lock=True)

    if update_data.is_active is not None:
        product.is_active = update_data.is_active
    if update_data.name is not None:
        product.name = update_data.name
    if "description" in update_data.model_fields_set:
        product.description = update_data.description
    if update_data.images is not None and update_data.images != (product.images or []):
        product.images = update_data.images
        product.thumbnail_url = next(iter(update_data.images), None)

    await db.commit()
    await db.refresh(product)

    return product_response(product)


@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: UUID,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
) -> Response:
    await require_local_catalog(db, org_id)
    product = await get_catalog_product(db, org_id, product_id, lock=True)
    product.deleted_at = datetime.now(timezone.utc)
    product.is_active = False
    await db.commit()
    return Response(status_code=204)


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: UUID,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Get product by ID"""
    return product_response(await get_catalog_product(db, org_id, product_id))


@router.get("/{product_id}/with-fields")
async def get_product_with_fields(
    product_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Get product with canonical field values (replaces legacy EAV field_values)."""
    result = await db.execute(
        select(Product)
        .options(
            selectinload(Product.category),
            selectinload(Product.variants),
        )
        .where(
            Product.id == UUID(product_id),
            Product.organization_id == org_id,
            Product.source_removed_at.is_(None), Product.deleted_at.is_(None),
        )
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")

    # Build field_values from canonical columns + extra_data
    field_values: list[dict] = []
    extra = product.extra_data or {}

    # Core fields
    if product.brand:
        field_values.append({"field_definition_id": "brand", "field_label": "Thương hiệu", "value": product.brand})
    if product.base_price is not None:
        field_values.append({"field_definition_id": "base_price", "field_label": "Giá gốc", "value": str(product.base_price)})
    if product.average_rating is not None:
        field_values.append({"field_definition_id": "average_rating", "field_label": "Đánh giá TB", "value": str(product.average_rating)})
    if product.category:
        field_values.append({"field_definition_id": "category", "field_label": "Danh mục", "value": product.category.name})

    # Extra data fields
    display_keys = {
        "tags": "Tags",
        "warranty": "Bảo hành",
        "shipping": "Vận chuyển",
        "return_policy": "Đổi trả",
        "weight": "Cân nặng",
        "dimensions": "Kích thước",
        "stock": "Tồn kho",
        "discount": "Giảm giá",
        "sale_price": "Giá khuyến mại",
    }
    for key, label in display_keys.items():
        val = extra.get(key)
        if val is not None and val != "":
            field_values.append({"field_definition_id": key, "field_label": label, "value": val})

    return {
        "id": str(product.id),
        "external_id": product.external_id,
        "name": product.name,
        "description": product.description,
        "images": product.images or [],
        "is_active": product.is_active,
        "synced_at": product.synced_at.isoformat() if product.synced_at else None,
        "field_values": field_values,
    }


@router.get("/{product_id}/ai-context")
async def get_product_ai_context(
    product_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
):
    """Get the AI-consumable text representation of a product (full 7-group canonical)."""
    from app.models import Organization
    from app.services.grouped_mapping_engine import GroupedMappingEngine

    result = await db.execute(
        select(Product)
        .options(
            selectinload(Product.category),
            selectinload(Product.variants),
        )
        .where(
            Product.id == UUID(product_id),
            Product.organization_id == org_id,
            Product.source_removed_at.is_(None), Product.deleted_at.is_(None),
        )
    )
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm")

    # Load org config for canonical mappings
    org_result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = org_result.scalar_one_or_none()
    config = (org.product_sync_config or {}) if org else {}
    has_mappings = bool(config.get("mappings"))

    parts: list[str] = []

    if has_mappings and product.extra_data:
        engine = GroupedMappingEngine.from_org_config(config)
        mapped = engine.run(product.extra_data)

        # Group 1: Search
        parts.append(f"Tên: {mapped.search.get('name') or product.name}")
        desc = mapped.search.get("description") or product.description
        if desc:
            parts.append(f"Mô tả: {desc}")
        brand = mapped.search.get("brand") or product.brand
        if brand:
            parts.append(f"Thương hiệu: {brand}")
        tags = mapped.search.get("tags")
        if isinstance(tags, list) and tags:
            parts.append(f"Tags: {', '.join(str(t) for t in tags)}")

        # Group 2: Category
        cat_path = mapped.category.get("category_path") or mapped.category.get("category_name")
        if cat_path:
            parts.append(f"Danh mục: {cat_path}")
        elif product.category:
            parts.append(f"Danh mục: {product.category.name}")

        # Group 4: Pricing
        price = mapped.pricing.get("base_price") or product.base_price
        if price is not None:
            parts.append(f"Giá gốc: {price}")
        sale_price = mapped.pricing.get("sale_price")
        if sale_price is not None:
            parts.append(f"Giá khuyến mại: {sale_price}")
        discount = mapped.pricing.get("discount")
        if discount is not None:
            parts.append(f"Giảm giá: {discount}%")
        stock = mapped.pricing.get("stock")
        if stock is not None:
            parts.append(f"Tồn kho: {stock}")
        availability = mapped.pricing.get("availability")
        if availability:
            parts.append(f"Tình trạng: {availability}")
        min_order = mapped.pricing.get("min_order_qty")
        if min_order is not None:
            parts.append(f"SL đặt tối thiểu: {min_order}")

        # Group 5: Detail
        for dkey, dlabel in (("warranty", "Bảo hành"), ("shipping", "Vận chuyển"), ("return_policy", "Đổi trả")):
            val = mapped.detail.get(dkey)
            if val:
                parts.append(f"{dlabel}: {val}")
        specs = mapped.detail.get("specs")
        if specs:
            if isinstance(specs, dict):
                parts.append(f"Thông số: {', '.join(f'{k}: {v}' for k, v in specs.items())}")
            else:
                parts.append(f"Thông số: {specs}")
        weight = mapped.detail.get("weight")
        if weight is not None:
            parts.append(f"Cân nặng: {weight}")
        dims = mapped.detail.get("dimensions")
        if dims:
            if isinstance(dims, dict):
                parts.append(f"Kích thước: {' x '.join(str(v) for v in dims.values())}")
            else:
                parts.append(f"Kích thước: {dims}")

        # Group 6: Reviews
        rating = mapped.reviews.get("average_rating") or product.average_rating
        if rating is not None:
            parts.append(f"Đánh giá: {rating}/5")
        review_items = mapped.reviews.get("items")
        if isinstance(review_items, list) and review_items:
            for r in review_items[:5]:
                r_comment = r.get("comment", "")
                r_rating = r.get("rating", "")
                if r_comment:
                    prefix = f"{r_rating}★ " if r_rating else ""
                    parts.append(f"  Nhận xét: {prefix}{r_comment[:100]}")
                    
        # Custom Fields
        if mapped.custom_fields:
            for cf in mapped.custom_fields:
                val = cf.get("value")
                if isinstance(val, list):
                    val = ", ".join(str(v) for v in val if v is not None)
                parts.append(f"{cf['caption']} ({cf['field']}): {val}")

        # Group 3: Variants (from DB or mapped)
        variants = product.variants or []
        if variants:
            variant_texts = []
            for v in variants[:10]:
                vt = []
                if v.sku:
                    vt.append(f"SKU={v.sku}")
                if v.price:
                    vt.append(f"giá={v.price}")
                if v.stock:
                    vt.append(f"kho={v.stock}")
                for ak, av in (v.attributes or {}).items():
                    vt.append(f"{ak}={av}")
                if vt:
                    variant_texts.append(", ".join(vt))
            if variant_texts:
                parts.append(f"Biến thể ({len(variants)}): " + " | ".join(variant_texts))
        elif mapped.variants:
            variant_texts = []
            for v in mapped.variants[:10]:
                vt = []
                if v.get("sku"):
                    vt.append(f"SKU={v['sku']}")
                if v.get("price"):
                    vt.append(f"giá={v['price']}")
                if v.get("stock"):
                    vt.append(f"kho={v['stock']}")
                for ak, av in (v.get("attributes") or {}).items():
                    vt.append(f"{ak}={av}")
                if vt:
                    variant_texts.append(", ".join(vt))
            if variant_texts:
                parts.append(f"Biến thể ({len(mapped.variants)}): " + " | ".join(variant_texts))

    else:
        # Fallback: basic context from core columns + extra_data
        parts.append(f"Tên: {product.name}")
        if product.description:
            parts.append(f"Mô tả: {product.description}")
        if product.brand:
            parts.append(f"Thương hiệu: {product.brand}")
        if product.category:
            parts.append(f"Danh mục: {product.category.name}")
        if product.base_price is not None:
            parts.append(f"Giá: {product.base_price}")
        if product.average_rating is not None:
            parts.append(f"Đánh giá: {product.average_rating}/5")
        extra = product.extra_data or {}
        for key in ("tags", "warranty", "shipping", "stock", "sale_price", "discount"):
            val = extra.get(key)
            if val is not None and val != "":
                parts.append(f"{key}: {val}")
        if product.variants:
            variant_texts = []
            for v in product.variants[:10]:
                vt = []
                if v.sku:
                    vt.append(f"SKU={v.sku}")
                if v.price:
                    vt.append(f"giá={v.price}")
                if v.stock:
                    vt.append(f"kho={v.stock}")
                for ak, av in (v.attributes or {}).items():
                    vt.append(f"{ak}={av}")
                if vt:
                    variant_texts.append(", ".join(vt))
            if variant_texts:
                parts.append(f"Biến thể ({len(product.variants)}): " + " | ".join(variant_texts))

    ai_text = "\n".join(parts)

    return {
        "product_id": str(product.id),
        "ai_context": ai_text,
    }

"""Build and activate catalog embeddings independently of the legacy RAG index."""

import asyncio
import hashlib
import json
import logging
from uuid import UUID

from sqlalchemy import delete, func, select, text, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import load_only, selectinload

from app.db.database import AsyncSessionLocal
from app.models import CatalogVector, Organization, Product
from app.services.api_key_service import ApiKeyService
from app.services.embedding import EmbeddingService

log = logging.getLogger(__name__)
RECIPE = "catalog-public-v1"
ACTIVE = "catalog_vector_index"


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def document(product, field_data):
    category, fields = field_data
    entries = {(label, str(value)) for label, (_, value, _) in fields.items()
               if value is not None and value != ""}
    lines = [product.name, product.brand or "", category or "", (product.description or "")[:500]]
    lines.extend(f"{label}: {value}" for label, value in sorted(entries))
    return "\n".join(line for line in lines if line)


def version_of(service):
    return digest(json.dumps([
        RECIPE, service.provider, (service.base_url or "").rstrip("/"),
        service.resolved_model, service.dimensions,
    ], separators=(",", ":")))


async def index_service(db, org, key_id=None):
    if key_id is None:
        keys = await ApiKeyService.get_embedding_keys_by_priority(db, org.id)
        key = keys[0] if keys else None
    else:
        key = await ApiKeyService.get_api_key(db, UUID(key_id), decrypt=True)
    if key is None or key.organization_id != org.id or key.model_type != 2 or not key.is_active:
        raise ValueError("No active embedding key for catalog index")
    service = EmbeddingService(
        provider=key.provider.value if hasattr(key.provider, "value") else str(key.provider),
        api_key=key.key_plain, base_url=key.base_url, model_name=key.model_name,
    )
    return str(key.id), service


def active_index(org):
    config = (org.settings or {}).get(ACTIVE)
    if isinstance(config, dict) and config.get("key_id") and config.get("version"):
        return config
    return None


async def rank_vectors(db, org, products, fields, query):
    active = active_index(org)
    if not active:
        return []
    try:
        _, service = await index_service(db, org, active["key_id"])
        if version_of(service) != active["version"]:
            return []
        inputs = [digest(document(p, fields[p.id])) for p in products]
        vector = await asyncio.wait_for(service.generate_embedding(query), 1.2)
        if len(vector) != service.dimensions:
            return []
        async with db.begin_nested():
            rows = (await db.execute(text("""
                SELECT v.product_id, CASE WHEN vector_dims(v.embedding) = :dimensions
                    THEN v.embedding <=> CAST(:vector AS vector) END AS distance
                FROM catalog_vectors v
                JOIN unnest(CAST(:ids AS uuid[]), CAST(:hashes AS text[])) AS current_docs(id, hash)
                  ON v.product_id = current_docs.id AND v.input_hash = current_docs.hash
                WHERE v.organization_id = :tenant AND v.version = :version AND v.dimensions = :dimensions
                ORDER BY distance NULLS LAST, v.product_id LIMIT 20
            """), {
                "ids": [p.id for p in products], "hashes": inputs, "dimensions": len(vector),
                "vector": str(vector), "tenant": org.id, "version": active["version"],
            })).all()
        return [row.product_id for row in rows if row.distance is not None and row.distance < 0.65]
    except Exception as exc:
        log.info("catalog_vector_fallback tenant=%s error=%s", org.id, type(exc).__name__)
        return []


async def documents(db, org):
    from app.services.catalog_search import load_visible_fields

    products = (await db.scalars(select(Product).where(
        Product.organization_id == org.id, Product.is_active.is_(True),
        Product.source_removed_at.is_(None), Product.deleted_at.is_(None),
    ).options(load_only(Product.id, Product.external_id, Product.name, Product.brand,
                        Product.description, Product.extra_data, Product.category_id),
              selectinload(Product.category)).order_by(Product.id)
      .execution_options(populate_existing=True))).all()
    fields = await load_visible_fields(db, org, products)
    return {p.id: document(p, fields[p.id]) for p in products}


async def rebuild(db, org_id: UUID, *, key_id=None, activate=False, batch_limit=128):
    # Serializes this tenant's rebuilds across API workers and the maintenance CLI.
    locked = await db.scalar(text("SELECT pg_try_advisory_xact_lock(hashtextextended(:name, 0))"),
                             {"name": f"catalog-vectors:{org_id}"})
    if not locked:
        return {"busy": True}
    org = await db.get(Organization, org_id, populate_existing=True)
    previous = active_index(org)
    target_key, service = await index_service(db, org, key_id or (previous or {}).get("key_id"))
    version = version_of(service)
    snapshot = await documents(db, org)
    hashes = {pid: digest(value) for pid, value in snapshot.items()}
    existing = dict((await db.execute(select(CatalogVector.product_id, CatalogVector.input_hash).where(
        CatalogVector.organization_id == org_id, CatalogVector.version == version,
        CatalogVector.dimensions == service.dimensions,
    ))).all())
    pending = [pid for pid, value in hashes.items() if existing.get(pid) != value][:batch_limit]
    prepared = {}
    for offset in range(0, len(pending), 16):
        ids = pending[offset:offset + 16]
        vectors = await asyncio.wait_for(service.generate_embeddings_batch([snapshot[pid] for pid in ids]), 30)
        if len(vectors) != len(ids) or any(len(vec) != service.dimensions for vec in vectors):
            raise ValueError("Embedding provider returned unexpected batch shape")
        prepared.update(zip(ids, vectors))

    org = await db.get(Organization, org_id, populate_existing=True, with_for_update=True)
    current = {pid: digest(value) for pid, value in (await documents(db, org)).items()}
    # Purge obsolete content even from staged and rollback versions. Older model versions of
    # the current document are retained and can be reactivated without rewriting.
    stored = (await db.execute(select(CatalogVector.version, CatalogVector.product_id,
                                      CatalogVector.input_hash).where(CatalogVector.organization_id == org_id))).all()
    stale = [(row.version, row.product_id) for row in stored if current.get(row.product_id) != row.input_hash]
    for offset in range(0, len(stale), 500):
        await db.execute(delete(CatalogVector).where(
            CatalogVector.organization_id == org_id,
            tuple_(CatalogVector.version, CatalogVector.product_id).in_(stale[offset:offset + 500]),
        ))
    for pid, vector in prepared.items():
        if current.get(pid) != hashes[pid]:
            continue
        statement = insert(CatalogVector).values(
            organization_id=org_id, version=version, product_id=pid, input_hash=hashes[pid],
            dimensions=service.dimensions, embedding=vector,
        )
        await db.execute(statement.on_conflict_do_update(
            index_elements=["organization_id", "version", "product_id"],
            set_={"input_hash": hashes[pid], "dimensions": service.dimensions,
                  "embedding": vector, "updated_at": func.now()},
        ))
        existing[pid] = hashes[pid]
    ready = sum(existing.get(pid) == value for pid, value in current.items())
    switched = False
    if (activate or (previous is None and key_id is None)) and ready == len(current):
        _, current_service = await index_service(db, org, target_key)
        if version_of(current_service) == version:
            org.settings = {**(org.settings or {}), ACTIVE: {"key_id": target_key, "version": version}}
            switched = True
    return {"version": version, "ready": ready, "total": len(current), "activated": switched}


async def refresh_catalog_indexes():
    from app.services.catalog_search import enabled

    async with AsyncSessionLocal() as db:
        tenants = [org.id for org in await db.scalars(select(Organization)) if enabled(org)
                   and (org.settings or {}).get("catalog_hybrid") is not False]
    for org_id in tenants:
        try:
            async with AsyncSessionLocal.begin() as db:
                await rebuild(db, org_id)
        except Exception as exc:
            log.warning("catalog_vector_refresh tenant=%s error=%s", org_id, type(exc).__name__)

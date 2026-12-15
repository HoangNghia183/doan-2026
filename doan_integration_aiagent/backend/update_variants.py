import asyncio
import uuid
from app.db.database import AsyncSessionLocal
from sqlalchemy import select
from app.models.product import Product, ProductVariant
from app.models.organization import Organization
from app.services.grouped_mapping_engine import GroupedMappingEngine
from app.services.product_sync import ProductSyncService

async def main():
    async with AsyncSessionLocal() as db:
        # Get orgs that have field mappings
        orgs_res = await db.execute(select(Organization))
        orgs = orgs_res.scalars().all()
        
        for org in orgs:
            config = org.product_sync_config or {}
            if not config.get("mappings"):
                continue
                
            print(f"Processing org: {org.id}")
            engine = GroupedMappingEngine.from_org_config(config)
            
            prod_res = await db.execute(select(Product).where(Product.organization_id == org.id))
            products = prod_res.scalars().all()
            
            for p in products:
                if not p.extra_data:
                    continue
                mapped = engine.run(p.extra_data)
                if mapped.variants:
                    await ProductSyncService._sync_variants_from_mapped(db, p.id, mapped.variants)
                else:
                    variants_data = p.extra_data.get("variants") or []
                    await ProductSyncService._sync_variants(db, p.id, variants_data)
            
            await db.commit()
            print(f"Updated {len(products)} products for org {org.id}")

if __name__ == "__main__":
    asyncio.run(main())

import asyncio
import json
from app.db.database import AsyncSessionLocal
from app.models.product import Product
from sqlalchemy import select

async def main():
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(Product))
        products = res.scalars().all()
        has_emb = sum(1 for p in products if p.embedding is not None)
        print(json.dumps({'total': len(products), 'has_emb': has_emb}))

if __name__ == "__main__":
    asyncio.run(main())

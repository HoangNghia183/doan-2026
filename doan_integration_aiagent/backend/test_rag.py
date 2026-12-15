import asyncio
import json
from app.db.database import AsyncSessionLocal
from sqlalchemy import text
from app.services.embedding import get_embedding_service

async def main():
    async with AsyncSessionLocal() as db:
        svc = await get_embedding_service(db, "00000000-0000-0000-0000-000000000001")
        q_emb = await svc.generate_embedding("tôi muốn mua bàn ghế gỗ...")
        sql = text("SELECT name, 1 - (embedding <=> :q) as sim FROM products ORDER BY embedding <=> :q LIMIT 5")
        res = await db.execute(sql, {"q": str(q_emb)})
        results = [{"name": r.name, "sim": r.sim} for r in res.fetchall()]
        print(json.dumps(results, indent=2))

if __name__ == "__main__":
    asyncio.run(main())

import asyncio
from app.db.database import AsyncSessionLocal
from app.models.global_config import GlobalConfig
from sqlalchemy import update

async def main():
    async with AsyncSessionLocal() as db:
        await db.execute(
            update(GlobalConfig)
            .where(GlobalConfig.key == "prompt_similarity_threshold")
            .values(value="0.45")
        )
        await db.commit()
        print("Updated prompt_similarity_threshold to 0.45")

if __name__ == "__main__":
    asyncio.run(main())

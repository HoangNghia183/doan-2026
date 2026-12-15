"""
Migration script to change prompt_templates embedding column to dynamic vector dimensions.
Run this once to alter the DB column.
"""
import asyncio
from sqlalchemy import text
from app.db.database import async_engine

async def migrate():
    async with async_engine.begin() as conn:
        # Alter embedding column to vector without dimension constraint
        await conn.execute(text("""
            ALTER TABLE prompt_templates 
            ALTER COLUMN embedding TYPE vector;
        """))
        print("✅ Successfully altered prompt_templates.embedding to vector (dynamic dimensions)")

if __name__ == "__main__":
    asyncio.run(migrate())

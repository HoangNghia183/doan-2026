"""Reset database - Drop all tables and recreate using raw SQL CASCADE"""
import asyncio
from sqlalchemy import text

# Import all models first so Base.metadata has the table definitions
from app.models import (
    Organization, User, Product, ProductVariant, Customer, Order,
    Conversation, Message, PromptTemplate, ApiKey, ApiUsage,
    KBDocument, CannedResponse, BusinessHours, AutoReply, Contact
)
from app.db.database import engine, Base

async def reset_database():
    """Drop all tables and recreate them"""
    print("🗑️  Dropping ALL tables with CASCADE...")
    
    async with engine.begin() as conn:
        # Drop all tables using CASCADE to handle foreign keys
        await conn.execute(text("DROP SCHEMA public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))
        await conn.execute(text("GRANT ALL ON SCHEMA public TO public"))
        
        # Re-create pgvector extension (needed for Vector type)
        print("🔌 Creating pgvector extension...")
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    
    print("✅ All tables dropped")
    
    print("🔨 Creating all tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ All tables created")
    
    print("\n✨ Database reset complete! Now run: python seed_data.py")

if __name__ == "__main__":
    asyncio.run(reset_database())

#!/usr/bin/env python3
"""Setup database and seed initial data"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.db.database import engine, Base
from seed_data import seed_data


async def init_db():
    """Initialize database tables"""
    print("📦 Creating database tables...")
    async with engine.begin() as conn:
        # Import all models
        import app.models
        
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Database tables created!")


async def main():
    """Main setup function"""
    try:
        print("🚀 Starting database setup...")
        
        # Create tables
        await init_db()
        
        # Seed data
        await seed_data()
        
        print("\n✅ Database setup completed successfully!")
        print("\n📝 Default credentials:")
        print(f"   Email: {os.getenv('ADMIN_EMAIL', 'admin@example.com')}")
        print(f"   Password: {os.getenv('ADMIN_PASSWORD', 'admin123')}")
        print("\n⚠️  Please change these credentials in production!")
        
    except Exception as e:
        print(f"\n❌ Error during setup: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

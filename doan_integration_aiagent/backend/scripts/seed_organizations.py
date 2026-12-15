"""
Seed Organizations Script
Creates sample organizations for testing multi-tenant functionality
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from app.db.database import get_async_session
from app.models import Organization, User
from app.models.user import UserRole
from app.core.security import get_password_hash


async def seed_organizations():
    """Create sample organizations and admin user"""
    
    async for db in get_async_session():
        try:
            # Check if admin user exists
            result = await db.execute(
                select(User).where(User.role == UserRole.ADMIN)
            )
            admin = result.scalar_one_or_none()
            
            if not admin:
                print("❌ No admin user found. Please register first user via /register endpoint")
                return
            
            print(f"✅ Found admin user: {admin.email}")
            
            # Sample organizations to create
            sample_orgs = [
                {
                    "name": "Shop Thời Trang ABC",
                    "slug": "shop-thoi-trang-abc",
                },
                {
                    "name": "Shop Điện Tử XYZ",
                    "slug": "shop-dien-tu-xyz",
                },
                {
                    "name": "Shop Mỹ Phẩm Beauty",
                    "slug": "shop-my-pham-beauty",
                },
            ]
            
            created_count = 0
            for org_data in sample_orgs:
                # Check if org already exists
                result = await db.execute(
                    select(Organization).where(Organization.slug == org_data["slug"])
                )
                existing = result.scalar_one_or_none()
                
                if existing:
                    print(f"⏭️  Organization '{org_data['name']}' already exists")
                    continue
                
                # Create organization
                org = Organization(
                    name=org_data["name"],
                    slug=org_data["slug"],
                    settings={
                        "widget": {
                            "welcome_message": f"Chào mừng đến với {org_data['name']}!",
                            "placeholder_text": "Nhập tin nhắn...",
                            "custom_commands": []
                        }
                    }
                )
                db.add(org)
                created_count += 1
                print(f"✅ Created organization: {org_data['name']} (slug: {org_data['slug']})")
            
            if created_count > 0:
                await db.commit()
                print(f"\n🎉 Successfully created {created_count} organizations!")
            else:
                print("\n✅ All organizations already exist")
            
            # List all organizations
            result = await db.execute(select(Organization))
            all_orgs = result.scalars().all()
            
            print(f"\n📋 Total organizations: {len(all_orgs)}")
            for org in all_orgs:
                print(f"   - {org.name} (slug: {org.slug})")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            await db.rollback()
            raise
        finally:
            await db.close()


if __name__ == "__main__":
    print("🌱 Seeding organizations...\n")
    asyncio.run(seed_organizations())

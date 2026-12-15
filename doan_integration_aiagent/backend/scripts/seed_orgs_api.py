# Seed Organizations via API
# Run this with: python seed_orgs_api.py

import requests
import json

API_BASE = "http://localhost:8000/api/v1"

# Sample organizations
ORGANIZATIONS = [
    {
        "name": "Shop Thời Trang ABC",
        "slug": "shop-thoi-trang-abc"
    },
    {
        "name": "Shop Điện Tử XYZ", 
        "slug": "shop-dien-tu-xyz"
    },
    {
        "name": "Shop Mỹ Phẩm Beauty",
        "slug": "shop-my-pham-beauty"
    }
]

def main():
    print("🌱 Seeding organizations via API...\n")
    
    # First, you need to login as admin to get token
    print("⚠️  You need to:")
    print("1. Register first user at http://localhost:5173/register")
    print("2. Login and get your token")
    print("3. Update TOKEN variable in this script")
    print("\nOr use the following curl commands:\n")
    
    for org in ORGANIZATIONS:
        curl_cmd = f"""curl -X POST "http://localhost:8000/api/v1/organizations" \\
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \\
  -H "Content-Type: application/json" \\
  -d '{json.dumps(org)}'"""
        print(f"\n# Create {org['name']}")
        print(curl_cmd)
    
    print("\n\n📝 Or use this Python code after getting token:\n")
    print("""
TOKEN = "your_token_here"  # Get from login

headers = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

for org in ORGANIZATIONS:
    response = requests.post(
        f"{API_BASE}/organizations",
        headers=headers,
        json=org
    )
    if response.status_code == 201:
        print(f"✅ Created: {org['name']}")
    else:
        print(f"❌ Failed: {org['name']} - {response.text}")
""")

if __name__ == "__main__":
    main()

"""Backup EAV tables (product_field_definitions + product_field_values) to JSON before removal."""
import asyncio
import json
from datetime import datetime, date
from uuid import UUID

from sqlalchemy import select, text
from app.db.database import AsyncSessionLocal


def _json_default(obj):
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, UUID):
        return str(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


async def backup():
    async with AsyncSessionLocal() as db:
        # Backup field definitions
        result = await db.execute(text("SELECT * FROM product_field_definitions ORDER BY organization_id, display_order"))
        definitions = [dict(row._mapping) for row in result.fetchall()]
        print(f"  ✅ Found {len(definitions)} field definitions")

        # Backup field values
        result = await db.execute(text("SELECT * FROM product_field_values ORDER BY product_id, field_definition_id"))
        values = [dict(row._mapping) for row in result.fetchall()]
        print(f"  ✅ Found {len(values)} field values")

    backup_data = {
        "backup_at": datetime.utcnow().isoformat(),
        "product_field_definitions": definitions,
        "product_field_values": values,
    }

    filename = f"backup_eav_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(backup_data, f, ensure_ascii=False, indent=2, default=_json_default)

    print(f"\n📦 Backup saved to: {filename}")
    print(f"   Definitions: {len(definitions)}")
    print(f"   Values: {len(values)}")


if __name__ == "__main__":
    asyncio.run(backup())

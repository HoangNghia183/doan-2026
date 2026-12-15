"""Build a catalog vector version and optionally make it active."""

import argparse
import asyncio
import json
from uuid import UUID

from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.models import Organization
from app.services.catalog_vector_index import rebuild


async def main(args):
    async with AsyncSessionLocal.begin() as db:
        tenant = await db.scalar(select(Organization.id).where(Organization.slug == args.tenant))
        if tenant is None:
            raise SystemExit("Unknown tenant")
        result = await rebuild(db, tenant, key_id=str(args.key_id) if args.key_id else None,
                               activate=args.activate, batch_limit=args.batch_limit)
    print(json.dumps(result))
    if result.get("busy") or (args.activate and not result.get("activated")):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tenant")
    parser.add_argument("--key-id", type=UUID, help="Use another active embedding key of this tenant")
    parser.add_argument("--activate", action="store_true", help="Activate when all current documents are ready")
    parser.add_argument("--batch-limit", type=int, choices=range(1, 1025), metavar="1..1024", default=128)
    asyncio.run(main(parser.parse_args()))

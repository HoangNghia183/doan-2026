"""Compare exact cosine and HNSW using temporary tables, never production DDL."""

import argparse
import asyncio
import json
from statistics import mean
from time import perf_counter

from sqlalchemy import select, text

from app.db.database import AsyncSessionLocal
from app.models import Organization
from app.services.catalog_vector_index import active_index
from scripts.benchmark_catalog_search import percentile

QUERY = """
    SELECT id FROM catalog_hnsw_bench WHERE {filters}
    ORDER BY embedding <=> CAST(:vector AS vector) LIMIT 5
"""
PROFILES = {
    "tenant": "tenant_bucket = 0",
    "tenant_category_price": "tenant_bucket = 0 AND category = 'Điện thoại' AND price < 10000000",
}


async def compare(db, label, args):
    await db.execute(text("ANALYZE catalog_hnsw_bench"))
    row_count = await db.scalar(text("SELECT count(*) FROM catalog_hnsw_bench"))
    vectors = (await db.scalars(text(
        "SELECT embedding::text FROM catalog_hnsw_bench WHERE tenant_bucket = 0 ORDER BY id LIMIT 12"
    ))).all()
    started = perf_counter()
    await db.execute(text("""
        CREATE INDEX catalog_hnsw_temp ON catalog_hnsw_bench
        USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)
    """))
    build_ms = round((perf_counter() - started) * 1000, 2)
    size = await db.scalar(text("SELECT pg_relation_size('catalog_hnsw_temp'::regclass)"))
    print(json.dumps({"dataset": label, "rows": row_count, "index_bytes": size, "build_ms": build_ms}), flush=True)
    for profile, filters in PROFILES.items():
        query = QUERY.format(filters=filters)
        rows = await db.scalar(text(f"SELECT count(*) FROM catalog_hnsw_bench WHERE {filters}"))
        samples = {"exact": [], "hnsw": []}
        results = {"exact": {}, "hnsw": {}}
        plans = {}
        for mode, settings in (
            ("default", "SET LOCAL enable_seqscan = on"),
            ("exact", "SET LOCAL enable_seqscan = on"),
            ("hnsw", "SET LOCAL enable_seqscan = off"),
        ):
            await db.execute(text(settings))
            await db.execute(text(f"SET LOCAL enable_indexscan = {'off' if mode == 'exact' else 'on'}"))
            await db.execute(text("SELECT set_config('hnsw.ef_search', :value, true)"),
                             {"value": str(args.ef_search)})
            await db.execute(text("SELECT set_config('hnsw.iterative_scan', :value, true)"),
                             {"value": "strict_order" if args.iterative else "off"})
            params = {"vector": vectors[0]}
            plan = (await db.execute(text("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query), params)).scalar()
            plans[mode] = plan[0] if isinstance(plan, list) else json.loads(plan)[0]
            if mode == "default":
                continue
            for i in range(args.rounds):
                n = i % len(vectors)
                t0 = perf_counter()
                found = (await db.scalars(text(query), {"vector": vectors[n]})).all()
                samples[mode].append((perf_counter() - t0) * 1000)
                results[mode][n] = found
        overlap = [len(set(ids) & set(results["hnsw"][n])) / len(ids)
                   for n, ids in results["exact"].items() if ids]
        print(json.dumps({"dataset": label, "profile": profile, "eligible": rows, "rounds": args.rounds,
                          "recall_to_exact_at_5": round(mean(overlap), 4),
                          "hnsw_min_results": min(map(len, results["hnsw"].values())),
                          "p50_ms": {k: percentile(v, .5) for k, v in samples.items()},
                          "p95_ms": {k: percentile(v, .95) for k, v in samples.items()},
                          "plans": {k: {"node": v["Plan"]["Node Type"],
                                        "uses_hnsw": "catalog_hnsw_temp" in json.dumps(v["Plan"]),
                                        "execution_ms": v["Execution Time"]}
                                    for k, v in plans.items()}}), flush=True)
    await db.execute(text("DROP INDEX catalog_hnsw_temp"))


async def main(args):
    async with AsyncSessionLocal() as db:
        org = await db.scalar(select(Organization).where(Organization.slug == "mach-mobile-demo"))
        active = active_index(org)
        if not active:
            raise SystemExit("Build and activate the demo catalog first")
        version = await db.scalar(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'"))
        print(json.dumps({"pgvector": version, "ef_search": args.ef_search, "iterative": args.iterative}), flush=True)
        await db.execute(text("""
            CREATE TEMP TABLE catalog_hnsw_bench (
                id bigint, tenant_bucket integer, category text, price numeric, embedding vector(768)
            ) ON COMMIT DROP
        """))
        await db.execute(text("""
            INSERT INTO catalog_hnsw_bench
            SELECT row_number() OVER (ORDER BY p.external_id), 0, pc.name, p.base_price, cv.embedding
            FROM catalog_vectors cv JOIN products p ON p.id = cv.product_id
            LEFT JOIN product_categories pc ON pc.id = p.category_id
            WHERE cv.organization_id = :tenant AND cv.version = :version AND cv.dimensions = 768
              AND p.is_active AND p.source_removed_at IS NULL AND p.deleted_at IS NULL
        """), {"tenant": org.id, "version": active["version"]})
        await compare(db, "demo", args)
        await db.execute(text("SET LOCAL enable_seqscan = on"))
        await db.execute(text("SELECT setseed(0.42)"))
        await db.execute(text("""
            WITH noise AS MATERIALIZED (
                SELECT i, array_agg((random() - 0.5) * 0.012 ORDER BY j)::vector AS vector
                FROM generate_series(1, 257) i CROSS JOIN generate_series(1, 768) j GROUP BY i
            ), seed AS MATERIALIZED (SELECT * FROM catalog_hnsw_bench),
            generated AS (SELECT g FROM generate_series(1, :additional) g)
            INSERT INTO catalog_hnsw_bench
            SELECT 100 + g, g % 10, seed.category,
                   round(seed.price * (0.82 + (g % 39) / 100.0)),
                   seed.embedding + noise.vector
            FROM generated JOIN seed ON seed.id = 1 + g % (SELECT count(*) FROM seed)
            JOIN noise ON noise.i = 1 + g % 257
        """), {"additional": args.additional})
        await compare(db, "demo_plus_synthetic", args)
        await db.rollback()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--additional", type=int, default=6000)
    parser.add_argument("--rounds", type=int, default=48)
    parser.add_argument("--ef-search", type=int, default=40, choices=range(1, 1001), metavar="1..1000")
    parser.add_argument("--iterative", action="store_true", help="Use pgvector 0.8+ strict iterative scan")
    args = parser.parse_args()
    if args.additional < 1 or args.rounds < 12:
        parser.error("Use at least one synthetic row and 12 rounds per profile")
    asyncio.run(main(args))

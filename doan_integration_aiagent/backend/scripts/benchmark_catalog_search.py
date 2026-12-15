"""Replay fixed, labelled catalog searches against the old and new retrieval paths."""

import argparse
import asyncio
import json
from itertools import cycle, islice
from collections import Counter
from math import ceil
from statistics import mean
from time import perf_counter

from sqlalchemy import select

from app.db.database import AsyncSessionLocal
from app.models import Organization
from app.services.catalog_search import search_catalog
from app.services.product_lookup_service import search_products_scored

# Demo catalog labels, independent of the search implementation. Open-case relevance
# is binary and based on the stated requirements and published specifications.
EXACT = [
    ("RAM iPhone 16 là bao nhiêu?", {"MM-IP16"}),
    ("Galaxy A36 có bao nhiêu RAM và bộ nhớ trong?", {"MM-A36"}),
    ("Sony WH-CH520 nghe được bao lâu?", {"MM-CH520"}),
    ("RAM MM-IP16P là bao nhiêu?", {"MM-IP16P"}),
    ("Camera Google Pixel 9 có thông số gì?", {"MM-P9"}),
    ("Màu Galaxy S25 Ultra là gì?", {"MM-S25U"}),
]
OPEN = [
    ("Máy nào chơi game tốt dưới 10 triệu?", {"MM-A36", "MM-A56", "MM-A56-256"}),
    ("Điện thoại RAM từ 8 GB, giá dưới 10 triệu", {"MM-A36", "MM-A56", "MM-A56-256"}),
    ("Điện thoại RAM từ 8 GB và dung lượng từ 256 GB, giá dưới 10 triệu", {"MM-A56-256"}),
    ("Sạc dự phòng từ 20.000 mAh, đầu ra ít nhất 65 W", {"MM-BEL20", "MM-A1695"}),
    ("Sạc dự phòng từ 25.000 mAh, công suất từ 100 W", {"MM-A1695"}),
    ("Tai nghe nào phù hợp để đi làm?", {"MM-HW-SE4", "MM-RB6", "MM-CH520"}),
    ("Gợi ý tai nghe chống ồn dưới 2 triệu", {"MM-HW-SE4", "MM-RB6"}),
    ("Tai nghe dưới 1 triệu", {"MM-RB6"}),
    ("Gợi ý điện thoại chụp ảnh dưới 16 triệu", {"MM-P9", "MM-P9A", "MM-A56", "MM-A56-256", "MM-A36"}),
]


def percentile(values, fraction):
    return round(sorted(values)[ceil(len(values) * fraction) - 1], 2)


def quality(ids, expected):
    hits = [product_id in expected for product_id in list(dict.fromkeys(ids))[:5]]
    return sum(hits) / len(expected), next((1 / rank for rank, hit in enumerate(hits, 1) if hit), 0)


async def main(args):
    async with AsyncSessionLocal() as db:
        org_id = await db.scalar(select(Organization.id).where(Organization.slug == "mach-mobile-demo"))
    if org_id is None:
        raise SystemExit("Demo tenant not found")

    async def legacy(question):
        async with AsyncSessionLocal() as db:
            result = await search_products_scored(db, org_id, question, top_k=5, similarity_threshold=0.45)
            return [p["external_id"] for p in result["products"]], "legacy"

    async def current(question):
        async with AsyncSessionLocal() as db:
            org = await db.get(Organization, org_id)
            result = await search_catalog(db, org, question, limit=5)
            return (result["product_ids"], result["method"]) if result else ([], "deferred")

    for group, cases in (("exact", EXACT), ("open", OPEN)):
        samples = {"legacy": [], "current": []}
        outcomes = {"legacy": {}, "current": {}}
        methods = {"legacy": Counter(), "current": Counter()}
        for run in (legacy, current):
            await run(cases[0][0])
        # Alternate which arm runs first to reduce warm-up and load bias.
        for i, (question, expected) in enumerate(islice(cycle(cases), args.samples)):
            for run in ((legacy, current) if i % 2 == 0 else (current, legacy)):
                started = perf_counter()
                ids, method = await run(question)
                samples[run.__name__].append((perf_counter() - started) * 1000)
                methods[run.__name__][method] += 1
                outcomes[run.__name__].setdefault(question, (ids, method, quality(ids, expected)))
        print(json.dumps({"group": group, "cases": len(cases), "samples_per_arm": args.samples,
                          "paths": {arm: {"p50_ms": percentile(samples[arm], .5),
                                          "p95_ms": percentile(samples[arm], .95),
                                          "recall_at_5": round(mean(r[2][0] for r in results.values()), 4),
                                          "mrr_at_5": round(mean(r[2][1] for r in results.values()), 4),
                                          "methods": methods[arm]}
                                    for arm, results in outcomes.items()}}, ensure_ascii=False), flush=True)
        for question, expected in cases:
            print(json.dumps({"question": question, "expected": sorted(expected),
                              **{arm: [results[question][0], results[question][1]]
                                 for arm, results in outcomes.items()}}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=100)
    args = parser.parse_args()
    if args.samples < max(len(EXACT), len(OPEN)):
        parser.error("Use enough samples to cover each labelled case")
    asyncio.run(main(args))

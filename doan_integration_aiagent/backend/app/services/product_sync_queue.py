"""Redis-backed queue for resilient product sync (resume via checkpoint in ProductSyncService).

Features:
  - BLPOP worker loop (one job at a time per process)
  - Automatic retry with exponential backoff (up to MAX_JOB_RETRIES)
  - Dead-letter queue for permanently failed jobs
  - Helper functions for queue observability and DLQ management
"""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any, Dict, List, Optional

from app.core.redis import get_redis

logger = logging.getLogger(__name__)

PRODUCT_SYNC_QUEUE_KEY = "product_sync:queue"
PRODUCT_SYNC_DLQ_KEY = "product_sync:dlq"
PRODUCT_SYNC_ACTIVE_KEY = "product_sync:active_job"

MAX_JOB_RETRIES = 3
BASE_RETRY_DELAY_SEC = 5.0


async def enqueue_product_sync_job(
    organization_id: str,
    *,
    dry_run: bool = False,
    triggered_by: str = "manual",
    retry_count: int = 0,
    job_id: Optional[str] = None,
) -> str:
    job_id = job_id or str(uuid.uuid4())
    payload = json.dumps(
        {
            "job_id": job_id,
            "org_id": organization_id,
            "dry_run": dry_run,
            "triggered_by": triggered_by,
            "retry_count": retry_count,
        }
    )
    redis = await get_redis()
    await redis.rpush(PRODUCT_SYNC_QUEUE_KEY, payload)
    logger.info("Enqueued product sync job %s for org %s (retry=%d)", job_id, organization_id, retry_count)
    return job_id


async def product_sync_worker_loop() -> None:
    """BLPOP worker: one job at a time per process.

    On failure:
      - retry_count < MAX_JOB_RETRIES → re-enqueue with exponential backoff
      - retry_count >= MAX_JOB_RETRIES → move to dead-letter queue
    """
    from uuid import UUID

    from app.db.database import AsyncSessionLocal
    from app.models.system_log import LogLevel
    from app.services.notification_service import sync_notification_manager
    from app.services.product_sync import ProductSyncService
    from app.services.sync_scheduler import _persist_sync_result

    while True:
        try:
            redis = await get_redis()
            popped = await redis.blpop(PRODUCT_SYNC_QUEUE_KEY, timeout=10)
            if not popped:
                continue
            _, raw = popped
            data: Dict[str, Any] = json.loads(raw)
            org_id_str = data["org_id"]
            org_uuid = UUID(org_id_str)
            job_id = data.get("job_id")
            dry_run = bool(data.get("dry_run"))
            triggered_by = str(data.get("triggered_by", "queue"))
            retry_count = int(data.get("retry_count", 0))

            # Mark active job for observability
            await redis.set(
                PRODUCT_SYNC_ACTIVE_KEY,
                json.dumps({"job_id": job_id, "org_id": org_id_str, "retry": retry_count}),
                ex=3600,
            )

            try:
                async with AsyncSessionLocal() as db:
                    stats = await ProductSyncService.sync_organization_products(
                        db=db,
                        organization_id=org_uuid,
                        dry_run=dry_run,
                        use_delta=triggered_by != "manual",
                        job_id=job_id,
                        triggered_by=triggered_by,
                    )
                    level = LogLevel.ERROR if stats.get("errors", 0) > 0 else LogLevel.SUCCESS
                    if level == LogLevel.SUCCESS:
                        await _persist_sync_result(
                            db,
                            org_uuid,
                            stats,
                            level,
                            triggered_by=triggered_by,
                            consecutive_failures=0,
                        )
                    else:
                        await _persist_sync_result(
                            db,
                            org_uuid,
                            stats,
                            level,
                            triggered_by=triggered_by,
                            error_detail=f"{stats.get('errors', 0)} lỗi khi xử lý sản phẩm",
                            increment_failures=True,
                        )
                    await sync_notification_manager.notify_sync_completed(
                        org_id=str(org_uuid),
                        stats=stats,
                        triggered_by=triggered_by,
                    )
            except Exception as job_exc:
                logger.exception(
                    "Product sync job %s failed (retry %d/%d): %s",
                    job_id, retry_count, MAX_JOB_RETRIES, job_exc,
                )
                if retry_count < MAX_JOB_RETRIES:
                    delay = BASE_RETRY_DELAY_SEC * (2 ** retry_count)
                    logger.info(
                        "Re-enqueueing job %s after %.1fs backoff (retry %d→%d)",
                        job_id, delay, retry_count, retry_count + 1,
                    )
                    await asyncio.sleep(delay)
                    await enqueue_product_sync_job(
                        org_id_str,
                        dry_run=dry_run,
                        triggered_by=triggered_by,
                        retry_count=retry_count + 1,
                        job_id=job_id,
                    )
                else:
                    logger.error(
                        "Job %s moved to dead-letter queue after %d retries",
                        job_id, MAX_JOB_RETRIES,
                    )
                    dlq_entry = {
                        **data,
                        "retry_count": retry_count,
                        "error": str(job_exc)[:500],
                    }
                    await redis.rpush(PRODUCT_SYNC_DLQ_KEY, json.dumps(dlq_entry))
            finally:
                await redis.delete(PRODUCT_SYNC_ACTIVE_KEY)

        except asyncio.CancelledError:
            break
        except Exception:
            logger.exception("product_sync_worker_loop iteration failed")


# ---------------------------------------------------------------------------
# Queue observability helpers
# ---------------------------------------------------------------------------

async def get_queue_metrics() -> Dict[str, Any]:
    """Return current queue state for admin dashboard."""
    redis = await get_redis()
    queue_len = await redis.llen(PRODUCT_SYNC_QUEUE_KEY)
    dlq_len = await redis.llen(PRODUCT_SYNC_DLQ_KEY)

    active_raw = await redis.get(PRODUCT_SYNC_ACTIVE_KEY)
    active_job = json.loads(active_raw) if active_raw else None

    # Count active checkpoints (proxy for "in-progress" jobs across restarts)
    checkpoint_keys: List[str] = []
    cursor: int = 0
    while True:
        cursor, keys = await redis.scan(cursor=cursor, match="product_sync:cp:*", count=100)
        checkpoint_keys.extend(keys)
        if cursor == 0:
            break

    return {
        "queue_length": queue_len,
        "dlq_length": dlq_len,
        "active_job": active_job,
        "pending_checkpoints": len(checkpoint_keys),
    }


async def get_dlq_jobs() -> List[Dict[str, Any]]:
    """Return all jobs in the dead-letter queue."""
    redis = await get_redis()
    raw_items = await redis.lrange(PRODUCT_SYNC_DLQ_KEY, 0, -1)
    return [json.loads(item) for item in raw_items]


async def retry_dlq_job(job_id: str) -> bool:
    """Move a specific job from DLQ back to the main queue with reset retry count.

    Returns True if the job was found and re-enqueued.
    """
    redis = await get_redis()
    raw_items = await redis.lrange(PRODUCT_SYNC_DLQ_KEY, 0, -1)

    for raw in raw_items:
        data = json.loads(raw)
        if data.get("job_id") == job_id:
            removed = await redis.lrem(PRODUCT_SYNC_DLQ_KEY, 1, raw)
            if removed:
                await enqueue_product_sync_job(
                    data["org_id"],
                    dry_run=bool(data.get("dry_run")),
                    triggered_by="dlq_retry",
                    retry_count=0,
                    job_id=job_id,
                )
                logger.info("DLQ job %s re-enqueued to main queue", job_id)
                return True
    return False


async def purge_dlq() -> int:
    """Delete all jobs in the dead-letter queue. Returns count purged."""
    redis = await get_redis()
    count = await redis.llen(PRODUCT_SYNC_DLQ_KEY)
    if count:
        await redis.delete(PRODUCT_SYNC_DLQ_KEY)
    return count

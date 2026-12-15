"""Unit tests for product_sync_queue: enqueue, retry, DLQ, metrics."""
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers — FakeRedis (minimal in-memory stub)
# ---------------------------------------------------------------------------

class FakeRedis:
    """Minimal async Redis stub for testing queue logic."""

    def __init__(self):
        self._data: dict = {}  # key -> list
        self._strings: dict = {}  # key -> str

    async def rpush(self, key, value):
        self._data.setdefault(key, []).append(value)
        return len(self._data[key])

    async def blpop(self, key, timeout=0):
        lst = self._data.get(key, [])
        if lst:
            return (key, lst.pop(0))
        return None

    async def llen(self, key):
        return len(self._data.get(key, []))

    async def lrange(self, key, start, end):
        lst = self._data.get(key, [])
        if end == -1:
            return lst[start:]
        return lst[start:end + 1]

    async def lrem(self, key, count, value):
        lst = self._data.get(key, [])
        if value in lst:
            lst.remove(value)
            return 1
        return 0

    async def delete(self, key):
        self._data.pop(key, None)
        self._strings.pop(key, None)

    async def get(self, key):
        return self._strings.get(key)

    async def set(self, key, value, ex=None, nx=False):
        if nx and key in self._strings:
            return False
        self._strings[key] = value
        return True

    async def scan(self, cursor=0, match=None, count=100):
        # Simple: return all matching keys in one pass
        keys = [k for k in {**self._strings} if match is None or k.startswith(match.replace("*", ""))]
        return (0, keys)


# ---------------------------------------------------------------------------
# Tests: enqueue
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_enqueue_pushes_to_redis():
    """enqueue_product_sync_job pushes correct payload to Redis list."""
    fake_redis = FakeRedis()

    with patch("app.services.product_sync_queue.get_redis", return_value=fake_redis):
        from app.services.product_sync_queue import (
            PRODUCT_SYNC_QUEUE_KEY,
            enqueue_product_sync_job,
        )

        job_id = await enqueue_product_sync_job("org-123", dry_run=True, triggered_by="test")

    assert len(fake_redis._data.get(PRODUCT_SYNC_QUEUE_KEY, [])) == 1
    payload = json.loads(fake_redis._data[PRODUCT_SYNC_QUEUE_KEY][0])
    assert payload["org_id"] == "org-123"
    assert payload["dry_run"] is True
    assert payload["triggered_by"] == "test"
    assert payload["retry_count"] == 0
    assert payload["job_id"] == job_id


@pytest.mark.asyncio
async def test_enqueue_preserves_retry_count():
    """Re-enqueue with retry_count passes it through."""
    fake_redis = FakeRedis()

    with patch("app.services.product_sync_queue.get_redis", return_value=fake_redis):
        from app.services.product_sync_queue import (
            PRODUCT_SYNC_QUEUE_KEY,
            enqueue_product_sync_job,
        )

        await enqueue_product_sync_job(
            "org-456",
            retry_count=2,
            job_id="existing-job",
        )

    payload = json.loads(fake_redis._data[PRODUCT_SYNC_QUEUE_KEY][0])
    assert payload["retry_count"] == 2
    assert payload["job_id"] == "existing-job"


# ---------------------------------------------------------------------------
# Tests: queue metrics
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_queue_metrics_shape():
    """get_queue_metrics returns expected keys."""
    fake_redis = FakeRedis()
    # Pre-populate some data
    await fake_redis.rpush("product_sync:queue", "job1")
    await fake_redis.rpush("product_sync:queue", "job2")
    await fake_redis.rpush("product_sync:dlq", "dead1")

    with patch("app.services.product_sync_queue.get_redis", return_value=fake_redis):
        from app.services.product_sync_queue import get_queue_metrics

        metrics = await get_queue_metrics()

    assert metrics["queue_length"] == 2
    assert metrics["dlq_length"] == 1
    assert metrics["active_job"] is None
    assert "pending_checkpoints" in metrics


# ---------------------------------------------------------------------------
# Tests: DLQ management
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_dlq_jobs_returns_parsed():
    """get_dlq_jobs returns parsed JSON objects from DLQ."""
    fake_redis = FakeRedis()
    entry = json.dumps({"job_id": "dead-1", "org_id": "org-X", "error": "boom"})
    await fake_redis.rpush("product_sync:dlq", entry)

    with patch("app.services.product_sync_queue.get_redis", return_value=fake_redis):
        from app.services.product_sync_queue import get_dlq_jobs

        jobs = await get_dlq_jobs()

    assert len(jobs) == 1
    assert jobs[0]["job_id"] == "dead-1"
    assert jobs[0]["error"] == "boom"


@pytest.mark.asyncio
async def test_retry_dlq_job_moves_to_main_queue():
    """retry_dlq_job removes from DLQ and re-enqueues to main queue."""
    fake_redis = FakeRedis()
    entry = json.dumps({
        "job_id": "dead-1",
        "org_id": "org-X",
        "dry_run": False,
        "retry_count": 3,
    })
    await fake_redis.rpush("product_sync:dlq", entry)

    with patch("app.services.product_sync_queue.get_redis", return_value=fake_redis):
        from app.services.product_sync_queue import (
            PRODUCT_SYNC_DLQ_KEY,
            PRODUCT_SYNC_QUEUE_KEY,
            retry_dlq_job,
        )

        found = await retry_dlq_job("dead-1")

    assert found is True
    assert len(fake_redis._data.get(PRODUCT_SYNC_DLQ_KEY, [])) == 0
    assert len(fake_redis._data.get(PRODUCT_SYNC_QUEUE_KEY, [])) == 1
    re_enqueued = json.loads(fake_redis._data[PRODUCT_SYNC_QUEUE_KEY][0])
    assert re_enqueued["retry_count"] == 0  # reset


@pytest.mark.asyncio
async def test_retry_dlq_job_not_found():
    """retry_dlq_job returns False when job_id doesn't exist."""
    fake_redis = FakeRedis()

    with patch("app.services.product_sync_queue.get_redis", return_value=fake_redis):
        from app.services.product_sync_queue import retry_dlq_job

        found = await retry_dlq_job("nonexistent")

    assert found is False


@pytest.mark.asyncio
async def test_purge_dlq():
    """purge_dlq clears all DLQ entries and returns count."""
    fake_redis = FakeRedis()
    await fake_redis.rpush("product_sync:dlq", "a")
    await fake_redis.rpush("product_sync:dlq", "b")

    with patch("app.services.product_sync_queue.get_redis", return_value=fake_redis):
        from app.services.product_sync_queue import purge_dlq

        count = await purge_dlq()

    assert count == 2
    assert len(fake_redis._data.get("product_sync:dlq", [])) == 0

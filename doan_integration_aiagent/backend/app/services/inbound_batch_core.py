"""Shared core for inbound message debounce/batching across channels.

Architecture:
  InboundBatchCore (ABC)
    ├── redis_base_key(**ctx) -> str          [abstract per channel]
    ├── flush_batch(texts, mids, events, **ctx) [abstract per channel]
    ├── try_schedule(text, mid, event, **ctx) -> bool  [shared]
    └── _debounced_flush(base, token, **ctx)            [shared]

Sliding-window debounce:
  - Each new message cancels the previous in-process task for the same key.
  - A new asyncio.Task starts the idle window over.
  - Redis token provides cross-worker double protection: only the task that
    set the last token is allowed to pop the batch.

Channel subclasses live in:
  widget_batch_service.py / facebook_batch_service.py
"""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from abc import ABC, abstractmethod
from typing import Any, Dict, List

from app.config import settings
from app.core.redis import get_redis

logger = logging.getLogger(__name__)

# Shared Lua script: pop batch only if token matches, then delete all keys.
_LUA_POP_BATCH = """
if redis.call('GET', KEYS[4]) ~= ARGV[1] then
  return nil
end
local texts = redis.call('LRANGE', KEYS[1], 0, -1)
local mids  = redis.call('LRANGE', KEYS[2], 0, -1)
local evs   = redis.call('LRANGE', KEYS[3], 0, -1)
redis.call('DEL', KEYS[1], KEYS[2], KEYS[3], KEYS[4])
local out = {}
out.texts  = texts
out.mids   = mids
out.events = evs
return cjson.encode(out)
"""


class InboundBatchCore(ABC):
    """Abstract base for channel-specific inbound batch services."""

    # Human-readable channel name used for task naming and registry key prefix.
    CHANNEL: str = "base"

    # Per-process task registry: key = f"{CHANNEL}:{redis_base}" -> Task.
    # Shared dict on the class keeps it process-global across all instances.
    _active_tasks: Dict[str, "asyncio.Task[None]"] = {}

    # ── Abstract interface ──────────────────────────────────────────────────

    @abstractmethod
    def redis_base_key(self, **ctx: Any) -> str:
        """Return the Redis key prefix for this (org, user/page/guest) tuple."""
        ...

    @abstractmethod
    async def flush_batch(
        self,
        texts: List[str],
        mids: List[str],
        events: List[Dict[str, Any]],
        **ctx: Any,
    ) -> None:
        """Process a merged batch of messages for this channel."""
        ...

    # ── Shared implementation ───────────────────────────────────────────────

    async def try_schedule(
        self,
        text: str,
        mid: str = "",
        event: Dict[str, Any] | None = None,
        **ctx: Any,
    ) -> bool:
        """Enqueue a message and (re)schedule the debounced flush task.

        Returns False when debounce is disabled or Redis is unavailable — the
        caller must process the message immediately in that case.
        """
        if settings.INBOUND_MESSAGE_DEBOUNCE_SECONDS <= 0:
            return False
        text = (text or "").strip()
        if not text:
            return False

        try:
            r = await get_redis()
            await r.ping()
        except Exception as exc:
            logger.warning("%s batch: Redis unavailable: %s", self.CHANNEL, exc)
            return False

        base = self.redis_base_key(**ctx)
        token = str(uuid.uuid4())

        try:
            await r.rpush(f"{base}:t", text)
            await r.rpush(f"{base}:m", mid or "")
            await r.rpush(f"{base}:e", json.dumps(event or {}, ensure_ascii=False))
            await r.set(f"{base}:tok", token, ex=300)
        except Exception as exc:
            logger.warning("%s batch enqueue failed: %s", self.CHANNEL, exc)
            return False

        registry_key = f"{self.CHANNEL}:{base}"

        # Cancel previous task for this key (sliding-window reset).
        old_task = InboundBatchCore._active_tasks.get(registry_key)
        if old_task and not old_task.done():
            old_task.cancel()

        task = asyncio.create_task(
            self._debounced_flush(base=base, token=token, **ctx),
            name=f"{self.CHANNEL}-batch-{base[-12:]}",
        )
        InboundBatchCore._active_tasks[registry_key] = task
        task.add_done_callback(
            lambda _: InboundBatchCore._active_tasks.pop(registry_key, None)
        )
        return True

    async def _debounced_flush(self, *, base: str, token: str, **ctx: Any) -> None:
        """Sleep the idle window, then atomically pop the batch if still owner."""
        try:
            await asyncio.sleep(settings.INBOUND_MESSAGE_DEBOUNCE_SECONDS)
        except asyncio.CancelledError:
            return

        try:
            r = await get_redis()
            raw = await r.eval(
                _LUA_POP_BATCH,
                4,
                f"{base}:t",
                f"{base}:m",
                f"{base}:e",
                f"{base}:tok",
                token,
            )
        except Exception as exc:
            logger.exception("%s batch Redis eval failed: %s", self.CHANNEL, exc)
            return

        if raw is None or raw == "":
            return
        if isinstance(raw, (bytes, bytearray)):
            raw = raw.decode("utf-8", errors="replace")

        try:
            data = json.loads(raw)
        except Exception as exc:
            logger.error("%s batch bad JSON from Redis: %s", self.CHANNEL, exc)
            return

        texts: List[str] = data.get("texts") or []
        mids: List[str] = data.get("mids") or []
        ev_raw: List[str] = data.get("events") or []
        if not texts:
            return

        events: List[Dict[str, Any]] = []
        for es in ev_raw:
            try:
                events.append(json.loads(es) if isinstance(es, str) else es)
            except Exception:
                events.append({})

        while len(mids) < len(texts):
            mids.append("")
        while len(events) < len(texts):
            events.append({})

        logger.debug(
            "%s batch flush: %d message(s) merged for %s",
            self.CHANNEL,
            len(texts),
            base,
        )

        try:
            await self.flush_batch(
                texts=texts,
                mids=mids[: len(texts)],
                events=events[: len(texts)],
                **ctx,
            )
        except Exception:
            logger.exception(
                "%s batch flush_batch failed for base=%s", self.CHANNEL, base
            )

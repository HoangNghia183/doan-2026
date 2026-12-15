"""WebSocket Notification Manager — per-user connection pool with Redis pub/sub fan-out"""
import asyncio
import json
import logging
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import WebSocket

logger = logging.getLogger(__name__)

REDIS_CHANNEL_PREFIX = "notif:"


class NotificationManager:
    """
    Keeps track of active WebSocket connections per user.
    Messages published to Redis channel `notif:<user_id>` are forwarded
    to all open WS connections for that user.
    """

    def __init__(self) -> None:
        # user_id (str) → list of active WebSocket connections
        self._connections: Dict[str, List[WebSocket]] = {}
        self._listener_tasks: Dict[str, asyncio.Task] = {}

    # ── Connection lifecycle ──────────────────────────────────────────────────

    async def connect(self, user_id: str, ws: WebSocket) -> None:
        await ws.accept()
        if user_id not in self._connections:
            self._connections[user_id] = []
        self._connections[user_id].append(ws)
        logger.debug("WS connected: user=%s  total=%d", user_id, len(self._connections[user_id]))
        await self._ensure_listener(user_id)

    def disconnect(self, user_id: str, ws: WebSocket) -> None:
        conns = self._connections.get(user_id, [])
        if ws in conns:
            conns.remove(ws)
        if not conns:
            self._connections.pop(user_id, None)
            task = self._listener_tasks.pop(user_id, None)
            if task and not task.done():
                task.cancel()
        logger.debug("WS disconnected: user=%s", user_id)

    # ── Send helpers ──────────────────────────────────────────────────────────

    async def send_to_user(self, user_id: str, payload: dict) -> None:
        """Send a JSON payload directly to all open WS connections for this user."""
        conns = list(self._connections.get(user_id, []))
        dead: List[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(user_id, ws)

    # ── Redis pub/sub listener ────────────────────────────────────────────────

    async def _ensure_listener(self, user_id: str) -> None:
        if user_id in self._listener_tasks and not self._listener_tasks[user_id].done():
            return
        task = asyncio.create_task(self._redis_listener(user_id))
        self._listener_tasks[user_id] = task

    async def _redis_listener(self, user_id: str) -> None:
        """Subscribe to Redis channel and forward messages to open WS connections."""
        try:
            from app.core.redis import get_redis
            redis = await get_redis()
            channel = f"{REDIS_CHANNEL_PREFIX}{user_id}"
            pubsub = redis.pubsub()
            await pubsub.subscribe(channel)
            logger.debug("Redis listener started for channel: %s", channel)
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue
                # Check if anyone is still connected
                if user_id not in self._connections:
                    break
                try:
                    data = json.loads(message["data"])
                except (json.JSONDecodeError, TypeError):
                    data = {"text": str(message["data"])}
                await self.send_to_user(user_id, data)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.warning("Redis listener error for user %s: %s", user_id, exc)


# Singleton shared across the application
notification_manager = NotificationManager()


async def push_to_user(user_id: str, payload: dict) -> None:
    """
    Publish a notification to `user_id`.

    Tries Redis pub/sub first (works across worker processes).
    Falls back to direct WS send if Redis fails.
    """
    try:
        from app.core.redis import get_redis
        redis = await get_redis()
        channel = f"{REDIS_CHANNEL_PREFIX}{user_id}"
        await redis.publish(channel, json.dumps(payload))
    except Exception as exc:
        logger.warning("Redis publish failed (%s), falling back to direct send", exc)
        await notification_manager.send_to_user(user_id, payload)

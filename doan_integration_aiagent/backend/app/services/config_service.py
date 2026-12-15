"""Config Service — Multi-org settings inheritance with Redis cache.

Merge priority: org.settings[key] > GlobalConfig[key] > HARDCODE_DEFAULTS[key]

Usage:
    value = await ConfigService.resolve_setting(org, "default_llm_model", db)
"""
import json
import logging
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.organization import Organization
from app.models.global_config import GlobalConfig
from app.core.redis import get_redis

logger = logging.getLogger(__name__)

# Redis key prefix + TTL
_CACHE_PREFIX = "global_config:"
_CACHE_TTL = 300  # 5 minutes


# Hardcode fallback defaults (last resort)
HARDCODE_DEFAULTS: dict[str, Any] = {
    # Deprecated: API/LLM config is per-org via API Keys. Kept for fallback only.
    "default_llm_provider": "openai",
    "default_llm_model": "gpt-4o-mini",
    "default_embedding_model": "text-embedding-3-small",
    "max_tokens_per_chat": 2000,
    "default_sync_interval": 60,
    # Global-only (shown in GlobalConfig UI)
    "default_business_hours": {"start": "08:00", "end": "17:00", "timezone": "Asia/Ho_Chi_Minh"},
    "default_currency": "VND",
    "default_timezone": "Asia/Ho_Chi_Minh",
    "prompt_similarity_threshold": 0.45,
}

# Keys that are editable in GlobalConfig UI (non-API settings only)
GLOBAL_CONFIG_ALLOWLIST: frozenset[str] = frozenset({
    "default_business_hours",
    "default_currency",
    "default_timezone",
    "prompt_similarity_threshold",
})

# Deprecated: config moved to per-org API Keys. Cannot write via GlobalConfig API.
GLOBAL_CONFIG_DEPRECATED: frozenset[str] = frozenset({
    "default_llm_provider",
    "default_llm_model",
    "default_embedding_model",
    "max_tokens_per_chat",
    "default_sync_interval",
})


class ConfigService:
    """Resolve settings with 3-tier fallback: org → GlobalConfig (Redis cached) → hardcode."""

    # ─────────────────────────────────────────────────────────────
    # Public API
    # ─────────────────────────────────────────────────────────────

    @staticmethod
    async def resolve_setting(
        org: Organization,
        key: str,
        db: AsyncSession,
    ) -> Any:
        """Return the effective value for *key* for the given org.

        Lookup order:
        1. org.settings[key]   — org-level override
        2. GlobalConfig[key]   — system default (Redis cached)
        3. HARDCODE_DEFAULTS   — last-resort in-code fallback
        """
        # 1. Org-level override
        org_settings = org.settings or {}
        if key in org_settings and org_settings[key] is not None:
            return org_settings[key]

        # 2. GlobalConfig (Redis cache first)
        global_value = await ConfigService._get_global(key, db)
        if global_value is not None:
            return global_value

        # 3. Hardcode fallback
        return HARDCODE_DEFAULTS.get(key)

    @staticmethod
    async def get_all_global(db: AsyncSession) -> dict[str, Any]:
        """Return all GlobalConfig keys as a dict {key: value}."""
        result = await db.execute(select(GlobalConfig).order_by(GlobalConfig.key))
        rows = result.scalars().all()
        return {row.key: row.value for row in rows}

    @staticmethod
    async def set_global(
        key: str,
        value: Any,
        description: Optional[str],
        updated_by_id: Optional[Any],
        db: AsyncSession,
    ) -> GlobalConfig:
        """Upsert a GlobalConfig entry and invalidate its cache."""
        result = await db.execute(select(GlobalConfig).where(GlobalConfig.key == key))
        row = result.scalar_one_or_none()

        if row is None:
            row = GlobalConfig(key=key, value=value, description=description, updated_by=updated_by_id)
            db.add(row)
        else:
            row.value = value
            if description is not None:
                row.description = description
            row.updated_by = updated_by_id

        await db.commit()
        await db.refresh(row)

        # Invalidate Redis cache for this key
        await ConfigService._invalidate_cache(key)
        return row

    # ─────────────────────────────────────────────────────────────
    # Internal helpers
    # ─────────────────────────────────────────────────────────────

    @staticmethod
    async def _get_global(key: str, db: AsyncSession) -> Optional[Any]:
        """Fetch a GlobalConfig value — Redis first, then DB."""
        redis_key = _CACHE_PREFIX + key
        try:
            redis = await get_redis()
            cached = await redis.get(redis_key)
            if cached is not None:
                return json.loads(cached)
        except Exception as exc:
            logger.warning("Redis read failed for %s: %s", redis_key, exc)

        # DB fallback
        result = await db.execute(select(GlobalConfig).where(GlobalConfig.key == key))
        row = result.scalar_one_or_none()
        if row is None:
            return None

        # Populate cache
        try:
            redis = await get_redis()
            await redis.set(redis_key, json.dumps(row.value), ex=_CACHE_TTL)
        except Exception as exc:
            logger.warning("Redis write failed for %s: %s", redis_key, exc)

        return row.value

    @staticmethod
    async def _invalidate_cache(key: str) -> None:
        """Delete a GlobalConfig key from Redis cache."""
        redis_key = _CACHE_PREFIX + key
        try:
            redis = await get_redis()
            await redis.delete(redis_key)
        except Exception as exc:
            logger.warning("Redis invalidate failed for %s: %s", redis_key, exc)

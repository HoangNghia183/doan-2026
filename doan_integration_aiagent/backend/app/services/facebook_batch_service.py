"""Facebook Messenger inbound debounce — thin wrapper over InboundBatchCore."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List

from app.services.inbound_batch_core import InboundBatchCore


class _FacebookBatch(InboundBatchCore):
    CHANNEL = "facebook"

    def redis_base_key(
        self, *, organization_id: str, page_id: str, psid: str, **_: Any
    ) -> str:
        return f"fb:bin:{organization_id}:{page_id}:{psid}"

    async def flush_batch(
        self,
        texts: List[str],
        mids: List[str],
        events: List[Dict[str, Any]],
        *,
        organization_id: str,
        page_id: str,
        psid: str,
        **_: Any,
    ) -> None:
        from app.db.database import AsyncSessionLocal
        from app.services.facebook_inbound_service import finalize_facebook_inbound_batch

        async with AsyncSessionLocal() as db:
            await finalize_facebook_inbound_batch(
                db=db,
                organization_id=uuid.UUID(organization_id),
                page_id=page_id,
                psid=psid,
                texts=texts,
                mids=mids,
                events=events,
            )


_svc = _FacebookBatch()


async def try_schedule_facebook_batch(
    organization_id: uuid.UUID,
    page_id: str,
    psid: str,
    text: str,
    mid: str,
    event: Dict[str, Any],
) -> bool:
    """Backward-compatible public API — callers unchanged."""
    return await _svc.try_schedule(
        text=text,
        mid=mid,
        event=event,
        organization_id=str(organization_id),
        page_id=page_id,
        psid=psid,
    )

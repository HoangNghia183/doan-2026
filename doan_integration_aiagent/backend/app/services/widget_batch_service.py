"""Widget inbound message debounce — thin wrapper over InboundBatchCore."""
from __future__ import annotations

from typing import Any, Dict, List
from uuid import UUID

from app.services.inbound_batch_core import InboundBatchCore


class _WidgetBatch(InboundBatchCore):
    CHANNEL = "widget"

    def redis_base_key(self, *, org_id: str, guest_id: str, **_: Any) -> str:
        return f"inb:wdg:{org_id}:{guest_id}"

    async def flush_batch(
        self,
        texts: List[str],
        mids: List[str],
        events: List[Dict[str, Any]],
        *,
        org_id: str,
        guest_id: str,
        **_: Any,
    ) -> None:
        from app.services.widget_inbound_flush import flush_widget_merged_lines

        await flush_widget_merged_lines(UUID(org_id), guest_id, texts)


_svc = _WidgetBatch()


async def try_schedule_widget_batch(org_id: str, guest_id: str, content: str) -> bool:
    """Backward-compatible public API — callers unchanged."""
    return await _svc.try_schedule(text=content, org_id=org_id, guest_id=guest_id)

"""API endpoints for Order Sync Configuration

Mirrors the product_sync_config router pattern:
  GET    /config          — get current config
  PUT    /config          — save/update config
  POST   /test            — test API connection
  POST   /sync            — trigger manual sync
  GET    /stats           — sync statistics (last N days)
  GET    /history         — paginated sync log entries
  GET    /orders          — list synced orders
  GET    /orders/{id}     — single order by external_order_id
  PATCH  /orders/{id}/status — update order status (confirm / cancel)
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Literal, Optional
from secrets import compare_digest
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_auth, require_tenant_admin
from app.core.org_context import get_current_org_id
from app.db.database import get_db
from app.models import Organization, User
from app.models.conversation import Conversation
from app.models.customer import Order
from app.models.system_log import LogLevel, LogType, SystemLog
from app.models.user import UserRole
from app.schemas.order_sync import (
    ExtractedOrderPath,
    OrderRead,
    OrderStatusUpdateRequest,
    OrderSyncHistoryItem,
    OrderSyncHistoryResponse,
    OrderSyncTriggerResponse,
    SaveOrderSyncConfigRequest,
    TestOrderConnectionRequest,
    TestOrderConnectionResponse,
)
from app.services.order_sync import OrderSyncService, _get_nested
from app.api.v1.customers import run_customer_sync
from app.api.v1.order_drafts import router as order_drafts_router
from app.services.demo_shop_write import DEMO_SHOPS, shop_connection, shop_request
from app.services.log_service import LogService
from app.services.product_sync_queue import enqueue_product_sync_job
from app.models.user import TENANT_ADMIN_ROLES
import re

router = APIRouter()
router.include_router(order_drafts_router)


class SourceChange(BaseModel):
    resource: Literal["orders", "products", "customers"]


@router.post("/source-change/{slug}", status_code=204)
async def reconcile_source_change(
    slug: str, data: SourceChange, request: Request, db: AsyncSession = Depends(get_db),
):
    connection = shop_connection(slug)
    supplied = request.headers.get("authorization", "").encode()
    if not connection or not compare_digest(supplied, ("Bearer " + connection[1]).encode()):
        raise HTTPException(401, "Thiếu quyền báo thay đổi nguồn.")
    org = await db.scalar(select(Organization).where(Organization.slug == slug))
    if not org:
        raise HTTPException(404, "Không tìm thấy tenant.")
    if data.resource == "products":
        await enqueue_product_sync_job(str(org.id), dry_run=False, triggered_by="manual")
    elif data.resource == "customers":
        await run_customer_sync(db, org.id)
    else:
        try:
            stats = await OrderSyncService.sync_organization_orders(db, org.id)
        except Exception as exc:
            await db.rollback()
            raise HTTPException(503, "Chưa đồng bộ được danh sách đơn của shop.") from exc
        if stats["errors"]:
            raise HTTPException(503, "Danh sách đơn cần đối soát lại.")
    return Response(status_code=204)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _extract_paths(data: Any, prefix: str = "") -> List[ExtractedOrderPath]:
    """Recursively extract all JSON paths from a sample order object."""
    paths: List[ExtractedOrderPath] = []
    if isinstance(data, dict):
        for key, value in data.items():
            current_path = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                paths.append(ExtractedOrderPath(path=current_path, value=value, value_type="object", sample_value="{...}"))
                paths.extend(_extract_paths(value, current_path))
            elif isinstance(value, list):
                paths.append(ExtractedOrderPath(path=current_path, value=value, value_type="array", sample_value=f"[{len(value)} items]"))
                if value and isinstance(value[0], dict):
                    paths.extend(_extract_paths(value[0], f"{current_path}[0]"))
            else:
                vtype = "string"
                if isinstance(value, bool):
                    vtype = "boolean"
                elif isinstance(value, (int, float)):
                    vtype = "number"
                elif value is None:
                    vtype = "null"
                sample = str(value)[:100] if value is not None else "null"
                paths.append(ExtractedOrderPath(path=current_path, value=value, value_type=vtype, sample_value=sample))
    return paths


async def _log_sync_result(
    db: AsyncSession,
    org_id: UUID,
    stats: Dict[str, int],
    triggered_by: str = "manual",
) -> None:
    """Write an ORDER_SYNC log entry (mirrors product sync logging)."""
    level = LogLevel.ERROR if stats.get("errors", 0) > 0 else LogLevel.SUCCESS
    msg = (
        f"Order sync: {stats.get('created', 0)} created, "
        f"{stats.get('updated', 0)} updated, "
        f"{stats.get('errors', 0)} errors"
    )
    log = SystemLog(
        organization_id=org_id,
        log_type=LogType.ORDER_SYNC,
        level=level,
        message=msg,
        extra_data={**stats, "triggered_by": triggered_by},
    )
    db.add(log)
    await db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# Config endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/config")
async def get_order_sync_config(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
) -> Any:
    """Get the current order sync configuration for this organization."""
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Không tìm thấy tổ chức")
    return org.order_sync_config or {}


@router.put("/config")
async def save_order_sync_config(
    config: SaveOrderSyncConfigRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
) -> Any:
    """Save (or update) the order sync configuration."""
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Không tìm thấy tổ chức")

    existing = dict(org.order_sync_config or {})

    sync_config: Dict[str, Any] = {
        "api_url": config.api_url,
        "auth": {
            "type": config.auth_type,
            "header": config.auth_header,
            "value": config.auth_value,
        },
        "orders_path": config.orders_path,
        "order_id_path": config.order_id_path,
        "customer_identifier_path": config.customer_identifier_path,
        "customer_identifier_type": config.customer_identifier_type,
        "status_path": config.status_path,
        "total_amount_path": config.total_amount_path,
        "items_path": config.items_path,
        "order_date_path": config.order_date_path,
        "field_mappings": [m.model_dump() for m in config.field_mappings],
        "mappings": config.mappings if config.mappings is not None else existing.get("mappings", {}),
        "alert_webhook_url": config.alert_webhook_url,
    }

    if config.schedule is not None:
        sync_config["schedule"] = config.schedule.model_dump()
    elif "schedule" in existing:
        sync_config["schedule"] = existing["schedule"]

    # Carry over last sync metadata
    for carry_key in ("last_sync_at", "last_sync_status", "last_sync_result", "consecutive_failures", "sync_failed"):
        if carry_key in existing:
            sync_config[carry_key] = existing[carry_key]

    org.order_sync_config = sync_config
    await db.commit()

    return {"success": True, "config": sync_config}


# ─────────────────────────────────────────────────────────────────────────────
# Test connection
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/test", response_model=TestOrderConnectionResponse)
async def test_order_connection(
    test_request: TestOrderConnectionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
) -> TestOrderConnectionResponse:
    """Test the external order API connection and return a sample order with extracted paths."""
    try:
        headers: Dict[str, str] = {"Accept": "application/json"}
        if test_request.auth_type == "api_key" and test_request.auth_value:
            headers[test_request.auth_header or "Authorization"] = test_request.auth_value
        elif test_request.auth_type == "bearer" and test_request.auth_value:
            headers["Authorization"] = f"Bearer {test_request.auth_value}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(test_request.api_url, headers=headers)
            response.raise_for_status()
            data = response.json()

        orders = _get_nested(data, test_request.orders_path, data) if test_request.orders_path else data
        if isinstance(orders, dict):
            orders = [orders]
        elif not isinstance(orders, list):
            orders = []

        sample = orders[0] if orders else None
        paths = _extract_paths(sample) if sample else []

        return TestOrderConnectionResponse(
            success=True,
            sample_order=sample,
            extracted_paths=paths,
            total_orders=len(orders),
        )

    except httpx.HTTPStatusError as exc:
        return TestOrderConnectionResponse(success=False, error=f"HTTP {exc.response.status_code}: {exc.response.text[:200]}")
    except httpx.RequestError as exc:
        return TestOrderConnectionResponse(success=False, error=f"Connection error: {exc}")
    except Exception as exc:
        return TestOrderConnectionResponse(success=False, error=f"Error: {exc}")


# ─────────────────────────────────────────────────────────────────────────────
# Manual sync trigger
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/sync", response_model=OrderSyncTriggerResponse)
async def trigger_order_sync(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
    dry_run: bool = Query(False, description="Preview without writing to DB"),
) -> OrderSyncTriggerResponse:
    """Trigger a manual order sync (optionally as dry-run)."""
    try:
        stats = await OrderSyncService.sync_organization_orders(
            db=db, organization_id=org_id, dry_run=dry_run
        )
        if not dry_run:
            await _log_sync_result(db, org_id, stats, triggered_by="manual")

        prefix = "[DRY RUN] " if dry_run else ""
        msg = (
            f"{prefix}Đồng bộ đơn hàng: "
            f"{stats.get('created', 0)} mới, "
            f"{stats.get('updated', 0)} cập nhật, "
            f"{stats.get('errors', 0)} lỗi."
        )
        return OrderSyncTriggerResponse(
            success=True,
            created=stats.get("created", 0),
            updated=stats.get("updated", 0),
            errors=stats.get("errors", 0),
            dry_run=dry_run,
            message=msg,
        )
    except ValueError as exc:
        return OrderSyncTriggerResponse(success=False, message=str(exc))
    except Exception as exc:
        import traceback
        traceback.print_exc()
        return OrderSyncTriggerResponse(success=False, message=f"Lỗi đồng bộ: {repr(exc)}")


# ─────────────────────────────────────────────────────────────────────────────
# Stats & history
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/stats")
async def get_order_sync_stats(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
    days: int = Query(7, ge=1, le=30),
) -> Any:
    """Return sync statistics for the last N days."""
    since = datetime.now(timezone.utc) - timedelta(days=days)

    result = await db.execute(
        select(SystemLog)
        .where(
            SystemLog.organization_id == org_id,
            SystemLog.log_type == LogType.ORDER_SYNC,
            SystemLog.created_at >= since,
        )
        .order_by(SystemLog.created_at)
    )
    logs = result.scalars().all()

    buckets: Dict[str, Dict[str, Any]] = {}
    for log in logs:
        day = log.created_at.strftime("%Y-%m-%d")
        if day not in buckets:
            buckets[day] = {"date": day, "total_syncs": 0, "errors": 0, "created": 0, "updated": 0}
        b = buckets[day]
        b["total_syncs"] += 1
        extra = log.extra_data or {}
        b["created"] += extra.get("created", 0)
        b["updated"] += extra.get("updated", 0)
        if log.level == "error":
            b["errors"] += 1

    total_syncs = len(logs)
    total_errors = sum(1 for l in logs if l.level == "error")

    return {
        "days": days,
        "trend": list(buckets.values()),
        "summary": {
            "total_syncs": total_syncs,
            "total_errors": total_errors,
            "error_rate_pct": round(total_errors / total_syncs * 100, 1) if total_syncs else 0,
        },
    }


@router.get("/history", response_model=OrderSyncHistoryResponse)
async def get_order_sync_history(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_tenant_admin),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None),
) -> OrderSyncHistoryResponse:
    """Return paginated order sync log entries."""
    base_where = [
        SystemLog.organization_id == org_id,
        SystemLog.log_type == LogType.ORDER_SYNC,
    ]
    if status:
        base_where.append(SystemLog.level == status)

    count_result = await db.execute(
        select(func.count()).select_from(SystemLog).where(*base_where)
    )
    total = count_result.scalar_one()

    result = await db.execute(
        select(SystemLog).where(*base_where).order_by(desc(SystemLog.created_at)).offset(offset).limit(limit)
    )
    logs = result.scalars().all()

    items = []
    for log in logs:
        extra = log.extra_data or {}
        items.append(OrderSyncHistoryItem(
            id=log.id,
            level=log.level,
            message=log.message,
            created_at=log.created_at,
            created=extra.get("created", 0),
            updated=extra.get("updated", 0),
            errors=extra.get("errors", 0),
            triggered_by=extra.get("triggered_by", "scheduled"),
        ))

    return OrderSyncHistoryResponse(items=items, total=total)


# ─────────────────────────────────────────────────────────────────────────────
# Order read/write endpoints
# ─────────────────────────────────────────────────────────────────────────────

def order_read(order: Order, current_user: User) -> OrderRead:
    response = OrderRead.model_validate(order)
    reason = (response.extra_data.get("_raw") or {}).get("cancellation_reason")
    if isinstance(reason, str):
        response.cancellation_reason = reason
    if current_user.role == UserRole.STAFF:
        coupon = response.extra_data.get("coupon_code")
        return response.model_copy(update={"extra_data": {"coupon_code": coupon} if isinstance(coupon, str) else {}})
    return response


def assigned_order_customer(org_id: UUID, user_id: UUID):
    return select(Conversation.customer_id).where(
        Conversation.organization_id == org_id, Conversation.assigned_staff_id == user_id,
        Conversation.customer_id.is_not(None),
    )


@router.get("/orders", response_model=List[OrderRead])
async def list_orders(
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None, description="Filter by status"),
    customer_id: Optional[UUID] = Query(None, description="Filter by customer UUID"),
    search: Optional[str] = Query(None, max_length=150, description="Search order code, customer name or email"),
) -> List[OrderRead]:
    """List synced orders for this organization."""
    conditions = [Order.organization_id == org_id]
    if current_user.role == UserRole.STAFF:
        conditions.append(Order.customer_id.in_(assigned_order_customer(org_id, current_user.id)))
    if status:
        conditions.append(Order.status.ilike(f"%{status}%"))
    if customer_id:
        conditions.append(Order.customer_id == customer_id)
    if search and search.strip():
        query = search.strip()
        conditions.append(or_(*(column.icontains(query, autoescape=True) for column in (
            Order.external_order_id, Order.customer_name, Order.customer_email,
        ))))

    result = await db.execute(
        select(Order)
        .where(*conditions)
        .order_by(Order.order_date.desc().nullslast(), Order.created_at.desc(), Order.id.desc())
        .offset(offset)
        .limit(limit)
    )
    orders = result.scalars().all()
    return [order_read(order, current_user) for order in orders]


@router.get("/orders/{external_order_id}", response_model=OrderRead)
async def get_order(
    external_order_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
) -> OrderRead:
    """Get a single order by its external order ID."""
    order = await OrderSyncService.get_order_by_external_id(db, org_id, external_order_id)
    if not order:
        raise HTTPException(status_code=404, detail=f"Order '{external_order_id}' not found")
    if current_user.role == UserRole.STAFF and not await db.scalar(
        assigned_order_customer(org_id, current_user.id).where(Conversation.customer_id == order.customer_id).limit(1)
    ):
        raise HTTPException(404, "Không tìm thấy đơn trong phạm vi phụ trách.")
    return order_read(order, current_user)


@router.patch("/orders/{external_order_id}/status", response_model=OrderRead)
async def update_order_status_endpoint(
    external_order_id: str,
    body: OrderStatusUpdateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    org_id: UUID = Depends(get_current_org_id),
    current_user: User = Depends(require_auth),
) -> OrderRead:
    """Apply status changes at the source for connected demo shops."""
    if current_user.role not in TENANT_ADMIN_ROLES:
        raise HTTPException(403, "Cần quyền quản trị để đổi trạng thái đơn đã phát hành.")
    reason = (body.reason or "").strip() if body.new_status == "cancelled" else None
    if body.new_status == "cancelled" and not reason:
        raise HTTPException(422, "Vui lòng nhập lý do hủy đơn.")
    org = await db.get(Organization, org_id)
    if org and org.slug in DEMO_SHOPS:
        order = await OrderSyncService.get_order_by_external_id(db, org_id, external_order_id)
        if not order or not re.fullmatch(r"(?:MM|NEP)-[A-Z0-9-]+", external_order_id):
            raise HTTPException(404, "Không tìm thấy đơn hàng.")
        raw = (order.extra_data or {}).get("_raw", {})
        version = raw.get("updated_at") or raw.get("created_at")
        if not version:
            raise HTTPException(409, "Cần đồng bộ lại phiên bản đơn trước khi thao tác.")
        await shop_request(org.slug, f"/orders/{external_order_id}", "PATCH", body={
            "status": body.new_status, "version": version, "reason": reason, "actor": str(current_user.id),
        })
        await LogService(db, org_id).info("order-sync", "Shop đã đổi trạng thái đơn", {
            "order": external_order_id, "actor": str(current_user.id), "status": body.new_status,
            "reason": reason,
        })
        await db.commit()
        try:
            stats = await OrderSyncService.sync_organization_orders(db, org_id)
        except Exception as exc:
            await db.rollback()
            raise HTTPException(502, "Shop đã đổi trạng thái. Hãy đồng bộ lại danh sách đơn.") from exc
        updated = await OrderSyncService.get_order_by_external_id(db, org_id, external_order_id)
        if stats["errors"] or not updated or updated.status != body.new_status:
            raise HTTPException(502, "Shop đã đổi trạng thái. Hãy đồng bộ lại danh sách đơn.")
        return order_read(updated, current_user)
    raise HTTPException(409, "Nguồn đơn của tenant này hiện chỉ hỗ trợ đọc.")

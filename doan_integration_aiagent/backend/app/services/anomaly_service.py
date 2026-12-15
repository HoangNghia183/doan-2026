"""Anomaly Detection Service - Phát hiện bất thường trong dữ liệu kinh doanh

Rules:
  1. Doanh thu giảm >20% so với tuần trước cùng kỳ
  2. Tỉ lệ đơn hủy >15% tổng đơn trong ngày
  3. Nhiều sản phẩm hết hàng (>10 sản phẩm stock=0 cùng lúc)
  4. Tỉ lệ conversation chưa được xử lý tăng đột biến (>30% tổng conversation 24h qua)

Thresholds configurable qua GlobalConfig (future: anomaly_revenue_drop_pct, etc.)
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import AsyncSessionLocal
from app.models import Organization
from app.models.conversation import Conversation, ConversationStatus
from app.models.customer import Order
from app.models.product import Product, ProductVariant
from app.models.system_log import LogLevel, LogType, SystemLog
from app.services.order_revenue import sum_order_revenue

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Thresholds (configurable in future via GlobalConfig)
# ─────────────────────────────────────────────────────────────────────────────
REVENUE_DROP_THRESHOLD = 0.20       # 20% drop triggers alert
CANCEL_RATE_THRESHOLD = 0.15        # 15% cancellation rate
OUT_OF_STOCK_THRESHOLD = 10         # 10+ products out of stock
UNANSWERED_CONV_THRESHOLD = 0.30    # 30% unanswered conversations


# ─────────────────────────────────────────────────────────────────────────────
# Data structure
# ─────────────────────────────────────────────────────────────────────────────


@dataclass
class AnomalyAlert:
    rule: str
    severity: str  # "warning" | "critical"
    title: str
    message: str
    data: Dict[str, Any] = field(default_factory=dict)
    detected_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ─────────────────────────────────────────────────────────────────────────────
# Individual anomaly rules
# ─────────────────────────────────────────────────────────────────────────────


async def _check_revenue_drop(org_id: UUID, db: AsyncSession) -> Optional[AnomalyAlert]:
    """Rule 1: Doanh thu ngày hôm nay thấp hơn 20% so với cùng ngày tuần trước."""
    today = date.today()
    last_week_same_day = today - timedelta(days=7)

    async def _revenue_for_day(d: date) -> Decimal:
        start = datetime.combine(d, datetime.min.time())
        end = datetime.combine(d, datetime.max.time())
        result = await db.execute(
            select(Order).where(
                Order.organization_id == org_id,
                Order.order_date >= start,
                Order.order_date <= end,
            )
        )
        orders = result.scalars().all()
        return sum_order_revenue(orders)

    today_rev = await _revenue_for_day(today)
    last_week_rev = await _revenue_for_day(last_week_same_day)

    if last_week_rev <= 0:
        return None  # No baseline to compare

    if today_rev <= 0:
        drop_pct = 1.0
    else:
        drop_pct = float((last_week_rev - today_rev) / last_week_rev)

    if drop_pct >= REVENUE_DROP_THRESHOLD:
        return AnomalyAlert(
            rule="revenue_drop",
            severity="warning" if drop_pct < 0.5 else "critical",
            title="Doanh thu giảm bất thường",
            message=(
                f"Doanh thu hôm nay ({float(today_rev):,.0f}) thấp hơn "
                f"{drop_pct:.0%} so với cùng ngày tuần trước ({float(last_week_rev):,.0f})."
            ),
            data={
                "today_revenue": float(today_rev),
                "last_week_same_day_revenue": float(last_week_rev),
                "drop_pct": round(drop_pct * 100, 1),
                "date": today.isoformat(),
            },
        )
    return None


async def _check_cancel_rate(org_id: UUID, db: AsyncSession) -> Optional[AnomalyAlert]:
    """Rule 2: Tỉ lệ đơn hủy trong ngày hôm nay > 15%."""
    today = date.today()
    start = datetime.combine(today, datetime.min.time())
    end = datetime.combine(today, datetime.max.time())

    total_result = await db.execute(
        select(func.count(Order.id)).where(
            Order.organization_id == org_id,
            Order.order_date >= start,
            Order.order_date <= end,
        )
    )
    total = total_result.scalar() or 0
    if total < 5:
        return None  # Not enough data

    cancel_result = await db.execute(
        select(func.count(Order.id)).where(
            Order.organization_id == org_id,
            Order.order_date >= start,
            Order.order_date <= end,
            Order.status.in_(["cancelled", "canceled", "refunded"]),
        )
    )
    cancelled = cancel_result.scalar() or 0
    rate = cancelled / total

    if rate >= CANCEL_RATE_THRESHOLD:
        return AnomalyAlert(
            rule="high_cancel_rate",
            severity="warning" if rate < 0.30 else "critical",
            title="Tỉ lệ đơn hủy cao bất thường",
            message=(
                f"Hôm nay có {cancelled}/{total} đơn bị hủy ({rate:.0%}), "
                f"vượt ngưỡng cảnh báo {CANCEL_RATE_THRESHOLD:.0%}."
            ),
            data={
                "total_orders": total,
                "cancelled_orders": cancelled,
                "cancel_rate_pct": round(rate * 100, 1),
                "date": today.isoformat(),
            },
        )
    return None


async def _check_out_of_stock(org_id: UUID, db: AsyncSession) -> Optional[AnomalyAlert]:
    """Rule 3: Số sản phẩm hết hàng (qua variants) vượt ngưỡng."""
    # Count distinct products that have at least one variant with stock=0/"Out of Stock"
    result = await db.execute(
        select(func.count(func.distinct(Product.id))).where(
            Product.organization_id == org_id,
            Product.is_active == True,
            Product.id == ProductVariant.product_id,
            ProductVariant.stock.in_(["0", "Out of Stock", "out of stock", "Hết hàng"]),
        )
    )
    count = result.scalar() or 0

    if count >= OUT_OF_STOCK_THRESHOLD:
        severity = "critical" if count >= OUT_OF_STOCK_THRESHOLD * 3 else "warning"
        return AnomalyAlert(
            rule="out_of_stock",
            severity=severity,
            title="Nhiều sản phẩm hết hàng",
            message=(
                f"Hiện có {count} sản phẩm đang hết hàng (stock = 0), "
                f"vượt ngưỡng cảnh báo {OUT_OF_STOCK_THRESHOLD} sản phẩm."
            ),
            data={"out_of_stock_count": count, "threshold": OUT_OF_STOCK_THRESHOLD},
        )
    return None


async def _check_unanswered_conversations(org_id: UUID, db: AsyncSession) -> Optional[AnomalyAlert]:
    """Rule 4: Tỉ lệ conversation chưa được xử lý tăng cao trong 24h."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

    total_result = await db.execute(
        select(func.count(Conversation.id)).where(
            Conversation.organization_id == org_id,
            Conversation.created_at >= cutoff,
        )
    )
    total = total_result.scalar() or 0
    if total < 5:
        return None

    # AI_HANDLING = chưa có nhân viên nào xử lý
    pending_result = await db.execute(
        select(func.count(Conversation.id)).where(
            Conversation.organization_id == org_id,
            Conversation.created_at >= cutoff,
            Conversation.status == ConversationStatus.AI_HANDLING,
        )
    )
    pending = pending_result.scalar() or 0
    rate = pending / total

    if rate >= UNANSWERED_CONV_THRESHOLD:
        return AnomalyAlert(
            rule="high_unanswered_conversations",
            severity="warning" if rate < 0.50 else "critical",
            title="Nhiều cuộc hội thoại chưa được xử lý",
            message=(
                f"Trong 24h qua, {pending}/{total} cuộc hội thoại ({rate:.0%}) "
                f"vẫn đang chờ xử lý, vượt ngưỡng {UNANSWERED_CONV_THRESHOLD:.0%}."
            ),
            data={
                "total_conversations_24h": total,
                "pending_conversations": pending,
                "unanswered_rate_pct": round(rate * 100, 1),
            },
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Main check runner
# ─────────────────────────────────────────────────────────────────────────────


async def run_anomaly_checks(org_id: UUID, db: AsyncSession) -> List[AnomalyAlert]:
    """Run all anomaly checks for one organization. Returns list of active alerts."""
    alerts: List[AnomalyAlert] = []

    checks = [
        _check_revenue_drop,
        _check_cancel_rate,
        _check_out_of_stock,
        _check_unanswered_conversations,
    ]

    for check_fn in checks:
        try:
            alert = await check_fn(org_id, db)
            if alert:
                alerts.append(alert)
        except Exception as exc:
            logger.warning("Anomaly check %s failed for org %s: %s", check_fn.__name__, org_id, exc)

    return alerts


async def _persist_alerts(org_id: UUID, alerts: List[AnomalyAlert], db: AsyncSession) -> None:
    """Save anomaly alerts to SystemLog and push via WebSocket."""
    if not alerts:
        return

    for alert in alerts:
        log = SystemLog(
            organization_id=org_id,
            log_type=LogType.ANOMALY.value,
            level=LogLevel.WARNING.value if alert.severity == "warning" else LogLevel.ERROR.value,
            message=alert.message,
            extra_data={
                "rule": alert.rule,
                "severity": alert.severity,
                "title": alert.title,
                "data": alert.data,
                "detected_at": alert.detected_at,
            },
        )
        db.add(log)

    await db.commit()

    # Push via WebSocket to all connected admins in org
    try:
        from app.services.notification_service import connection_manager
        payload = {
            "type": "anomaly_alert",
            "org_id": str(org_id),
            "alerts": [
                {
                    "rule": a.rule,
                    "severity": a.severity,
                    "title": a.title,
                    "message": a.message,
                    "detected_at": a.detected_at,
                }
                for a in alerts
            ],
        }
        await connection_manager.broadcast_to_organization(str(org_id), payload)
    except Exception as exc:
        logger.warning("Failed to push anomaly alerts via WS for org %s: %s", org_id, exc)


# ─────────────────────────────────────────────────────────────────────────────
# Scheduler job
# ─────────────────────────────────────────────────────────────────────────────


async def run_anomaly_checks_all_orgs() -> None:
    """APScheduler job: run anomaly detection for all orgs every 6 hours."""
    logger.info("Starting anomaly detection for all organizations")
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Organization))
        orgs = list(result.scalars().all())

    for org in orgs:
        try:
            async with AsyncSessionLocal() as db:
                alerts = await run_anomaly_checks(org.id, db)
                if alerts:
                    await _persist_alerts(org.id, alerts, db)
                    logger.info("Anomaly: %d alerts for org %s", len(alerts), org.id)
        except Exception as exc:
            logger.error("Anomaly check failed for org %s: %s", org.id, exc)


# ─────────────────────────────────────────────────────────────────────────────
# API helper
# ─────────────────────────────────────────────────────────────────────────────


async def get_recent_alerts(
    organization_id: UUID,
    db: AsyncSession,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    """Return recent anomaly alert logs for an organization."""
    result = await db.execute(
        select(SystemLog)
        .where(
            SystemLog.organization_id == organization_id,
            SystemLog.log_type == LogType.ANOMALY.value,
        )
        .order_by(SystemLog.created_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()
    return [
        {
            "id": str(log.id),
            "level": log.level,
            "message": log.message,
            "rule": (log.extra_data or {}).get("rule"),
            "severity": (log.extra_data or {}).get("severity"),
            "title": (log.extra_data or {}).get("title"),
            "data": (log.extra_data or {}).get("data", {}),
            "detected_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]
